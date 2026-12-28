"""Execute workflow graphs (nodes/edges) for automation runs.

The executor walks the real graph from its trigger node(s), follows edges
according to condition branches, applies retries, and performs real workspace
actions. External side effects (email) are never performed directly: they are
recorded as finance ``ApprovalRequest`` rows and executed only after a human
approves them.
"""

from __future__ import annotations

import ast
import json
import logging
import re
import time
from collections import deque
from datetime import UTC, datetime
from typing import Any
from urllib import error as urllib_error, request as urllib_request
from uuid import UUID, uuid4

logger = logging.getLogger("apps.workflows.executor")

_TEMPLATE_RE = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")
_SAFE_FUNCS = {"len", "str", "int", "float", "bool", "abs", "min", "max", "round"}
_SAFE_METHODS = {"lower", "upper", "strip", "startswith", "endswith", "get", "count"}


class NodeExecutionError(Exception):
    def __init__(self, message: str, result: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.result = result or {}


def _node_subtype(node: dict[str, Any]) -> str:
    data = node.get("data") if isinstance(node.get("data"), dict) else {}
    subtype = str(data.get("subtype") or data.get("type") or node.get("type") or "").strip()
    return subtype


def _node_kind(node: dict[str, Any]) -> str:
    data = node.get("data") if isinstance(node.get("data"), dict) else {}
    return str(data.get("kind") or "").strip().lower()


def _node_label(node: dict[str, Any]) -> str:
    data = node.get("data") if isinstance(node.get("data"), dict) else {}
    return str(data.get("label") or node.get("id") or "node")


def _node_config(node: dict[str, Any]) -> dict[str, Any]:
    data = node.get("data") if isinstance(node.get("data"), dict) else {}
    config = data.get("config") if isinstance(data.get("config"), dict) else {}
    return config


# ── Template resolution / condition evaluation ────────────────────


def _lookup(context: dict[str, Any], path: str) -> Any:
    current: Any = context
    for part in str(path).strip().split("."):
        part = part.strip()
        if not part:
            continue
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, (list, tuple)):
            try:
                current = current[int(part)]
            except (ValueError, IndexError):
                return None
        else:
            return None
    return current


def _stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, default=str)
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def resolve_template(value: Any, context: dict[str, Any]) -> Any:
    if isinstance(value, str):
        stripped = value.strip()
        match = _TEMPLATE_RE.fullmatch(stripped)
        if match:
            return _lookup(context, match.group(1))
        return _TEMPLATE_RE.sub(lambda item: _stringify(_lookup(context, item.group(1))), value)
    if isinstance(value, dict):
        return {key: resolve_template(item, context) for key, item in value.items()}
    if isinstance(value, list):
        return [resolve_template(item, context) for item in value]
    return value


def _eval_node(node: ast.AST, context: dict[str, Any]) -> Any:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body, context)
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        lowered = node.id.lower()
        if lowered == "true":
            return True
        if lowered == "false":
            return False
        if lowered == "none" or lowered == "null":
            return None
        return context.get(node.id)
    if isinstance(node, ast.List):
        return [_eval_node(item, context) for item in node.elts]
    if isinstance(node, ast.Tuple):
        return tuple(_eval_node(item, context) for item in node.elts)
    if isinstance(node, ast.Dict):
        return {
            _eval_node(key, context): _eval_node(value, context)
            for key, value in zip(node.keys, node.values, strict=True)
            if key is not None
        }
    if isinstance(node, ast.UnaryOp):
        operand = _eval_node(node.operand, context)
        if isinstance(node.op, ast.Not):
            return not bool(operand)
        if isinstance(node.op, ast.USub):
            return -operand
        if isinstance(node.op, ast.UAdd):
            return +operand
    if isinstance(node, ast.BoolOp):
        values = node.values
        if isinstance(node.op, ast.And):
            result: Any = True
            for value in values:
                result = _eval_node(value, context)
                if not result:
                    return result
            return result
        result = False
        for value in values:
            result = _eval_node(value, context)
            if result:
                return result
        return result
    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left, context)
        right = _eval_node(node.right, context)
        try:
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.FloorDiv):
                return left // right
            if isinstance(node.op, ast.Mod):
                return left % right
        except (TypeError, ZeroDivisionError):
            return None
    if isinstance(node, ast.Compare):
        left = _eval_node(node.left, context)
        for operator, comparator in zip(node.ops, node.comparators, strict=True):
            right = _eval_node(comparator, context)
            if isinstance(operator, ast.Eq):
                ok = left == right
            elif isinstance(operator, ast.NotEq):
                ok = left != right
            elif isinstance(operator, ast.Lt):
                ok = left < right
            elif isinstance(operator, ast.LtE):
                ok = left <= right
            elif isinstance(operator, ast.Gt):
                ok = left > right
            elif isinstance(operator, ast.GtE):
                ok = left >= right
            elif isinstance(operator, ast.In):
                ok = left in right
            elif isinstance(operator, ast.NotIn):
                ok = left not in right
            elif isinstance(operator, ast.Is):
                ok = left is right
            elif isinstance(operator, ast.IsNot):
                ok = left is not right
            else:
                raise ValueError("Unsupported comparison operator.")
            if not ok:
                return False
            left = right
        return True
    if isinstance(node, ast.Attribute):
        base = _eval_node(node.value, context)
        if isinstance(base, dict):
            return base.get(node.attr)
        if node.attr in _SAFE_METHODS:
            return getattr(base, node.attr, None)
        return None
    if isinstance(node, ast.Subscript):
        base = _eval_node(node.value, context)
        key = _eval_node(node.slice, context)
        try:
            return base[key]
        except (KeyError, IndexError, TypeError):
            return None
    if isinstance(node, ast.Call):
        args = [_eval_node(arg, context) for arg in node.args]
        kwargs = {kw.arg: _eval_node(kw.value, context) for kw in node.keywords if kw.arg}
        if isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS:
            func = {
                "len": len,
                "str": str,
                "int": int,
                "float": float,
                "bool": bool,
                "abs": abs,
                "min": min,
                "max": max,
                "round": round,
            }[node.func.id]
            return func(*args, **kwargs)
        if isinstance(node.func, ast.Attribute) and node.func.attr in _SAFE_METHODS:
            base = _eval_node(node.func.value, context)
            method = getattr(base, node.func.attr, None)
            if callable(method):
                return method(*args, **kwargs)
        raise ValueError("Unsupported function call in condition.")
    raise ValueError(f"Unsupported expression: {type(node).__name__}")


def evaluate_condition(expression: Any, context: dict[str, Any]) -> bool:
    if isinstance(expression, bool):
        return expression
    if expression is None:
        return True
    text = str(expression).strip()
    if not text:
        return True
    # Substitute {{path}} templates with their Python values before parsing.
    replaced = _TEMPLATE_RE.sub(lambda match: repr(_lookup(context, match.group(1))), text)
    try:
        tree = ast.parse(replaced, mode="eval")
        return bool(_eval_node(tree, context))
    except Exception:
        resolved = resolve_template(text, context)
        if isinstance(resolved, str):
            return resolved.strip().lower() not in {"", "0", "false", "no", "none", "null"}
        return bool(resolved)


# ── Built-in actions ──────────────────────────────────────────────


def _run_ai(prompt: str, context: dict[str, Any], organization_id: str | None = None) -> str:
    from infrastructure.ai.guardrails import (
        with_untrusted_data_instruction,
        wrap_untrusted,
    )
    from infrastructure.ai.llm import complete
    from infrastructure.ai.organization_context import with_organization_context
    from infrastructure.ai.quota import record_ai_usage

    payload_preview = wrap_untrusted(
        json.dumps(context, default=str)[:1500], source="workflow_context"
    )
    full_prompt = (
        f"{prompt.strip() or 'Summarize the workflow input and suggest next steps.'}\n\n"
        f"Context JSON:\n{payload_preview}"
    )
    system = "You are Novixa workflow AI. Reply in concise markdown."
    if organization_id:
        system = with_organization_context(system, organization_id)
    system = with_untrusted_data_instruction(system)
    text = complete(
        full_prompt,
        system=system,
        temperature=0.4,
        organization_id=organization_id,
    )
    if organization_id:
        record_ai_usage(organization_id, tokens=max(10, len(text.split())), feature="workflow")
    return text


def _validate_url(url: str) -> str | None:
    import ipaddress
    from urllib.parse import urlparse

    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return "Only http/https URLs with a hostname are allowed."
    host = parsed.hostname.lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        return "Local network URLs are not allowed."
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return None
    if (
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_reserved
        or address.is_multicast
    ):
        return "Private or reserved network addresses are not allowed."
    return None


def _http_call(
    url: str,
    method: str,
    body: bytes | None,
    headers: dict[str, Any] | None = None,
) -> dict[str, Any]:
    blocked = _validate_url(url)
    if blocked:
        return {"ok": False, "error": blocked, "url": url}
    hdrs = {"Content-Type": "application/json", "Accept": "application/json"}
    if headers:
        hdrs.update({str(k): str(v) for k, v in headers.items()})
    req = urllib_request.Request(url, data=body, method=method, headers=hdrs)
    try:
        with urllib_request.urlopen(req, timeout=20) as resp:
            raw = resp.read(12_000)
            return {
                "ok": True,
                "status": getattr(resp, "status", 200),
                "body": raw.decode("utf-8", errors="replace")[:6000],
                "url": url,
                "method": method,
            }
    except urllib_error.HTTPError as exc:
        detail = exc.read(4000).decode("utf-8", errors="replace") if exc.fp else ""
        return {
            "ok": False,
            "status": exc.code,
            "error": str(exc.reason),
            "body": detail[:2000],
            "url": url,
        }
    except urllib_error.URLError as exc:
        return {"ok": False, "error": str(exc), "url": url}


def _run_http(config: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    """Call an external API in real time; auto-detect OpenAPI when discover=true."""
    url = str(config.get("url") or "").strip()
    discover = bool(config.get("discover") or config.get("detect_api"))
    if not url and discover:
        base = str(config.get("base_url") or context.get("api_base") or "").rstrip("/")
        if base:
            for path in (
                "/openapi.json",
                "/swagger.json",
                "/api/schema/",
                "/.well-known/openapi.json",
            ):
                probe = _http_call(f"{base}{path}", "GET", None)
                if probe.get("ok") and int(probe.get("status") or 0) < 400:
                    return {
                        "detected": True,
                        "schema_url": f"{base}{path}",
                        "status": probe["status"],
                        "body_preview": str(probe.get("body") or "")[:2000],
                    }
            return {"detected": False, "ok": False, "reason": "no_openapi_found", "base_url": base}
        return {"skipped": True, "ok": False, "reason": "missing_url"}
    if not url:
        raise NodeExecutionError("HTTP request node is missing a URL.")
    method = str(config.get("method") or "GET").upper()
    payload = config.get("body")
    if payload is None and method in {"POST", "PUT", "PATCH"}:
        payload = context.get("input") or context
    body = (
        json.dumps(payload, default=str).encode("utf-8")
        if payload is not None and method != "GET"
        else None
    )
    headers = config.get("headers") if isinstance(config.get("headers"), dict) else None
    result = _http_call(url, method, body, headers=headers)
    context["last_http"] = result
    if not result.get("ok"):
        raise NodeExecutionError(
            str(result.get("error") or f"HTTP request failed with status {result.get('status')}"),
            result=result,
        )
    return result


def _run_notify(
    config: dict[str, Any],
    context: dict[str, Any],
    *,
    organization_id: str | None,
    actor_id: str | None,
) -> dict[str, Any]:
    if not organization_id:
        raise NodeExecutionError("Notify node requires an organization context.")
    from apps.dashboard.infrastructure.models import Notification
    from apps.organizations.infrastructure.models import Membership

    target_user_id = config.get("user_id")
    if not target_user_id and actor_id:
        target_user_id = actor_id
    if not target_user_id:
        membership = (
            Membership.objects.filter(
                organization_id=organization_id,
                role__in=["owner", "admin", "member"],
            )
            .order_by("created_at")
            .first()
        )
        target_user_id = membership.user_id if membership else None
    if not target_user_id:
        return {"skipped": True, "ok": False, "reason": "no_recipient"}
    title = _stringify(config.get("title") or "Workflow notification").strip()[:255]
    message = _stringify(config.get("message") or config.get("body") or "").strip()
    notification = Notification.objects.create(
        user_id=target_user_id,
        organization_id=organization_id,
        title=title or "Workflow notification",
        body=message,
        type=Notification.Type.INFO,
        link=_stringify(config.get("link") or "")[:512],
    )
    return {"ok": True, "notification_id": str(notification.id), "user_id": str(target_user_id)}


def _run_create_task(
    config: dict[str, Any],
    context: dict[str, Any],
    *,
    organization_id: str | None,
    actor_id: str | None,
) -> dict[str, Any]:
    if not organization_id:
        raise NodeExecutionError("Create task node requires an organization context.")
    from apps.projects.infrastructure.models import Project, ProjectTask

    title = _stringify(config.get("title") or config.get("name") or "Workflow task").strip()
    if not title:
        raise NodeExecutionError("Create task node is missing a title.")
    project = None
    project_id = config.get("project_id")
    if project_id:
        try:
            project = Project.objects.filter(pk=project_id, organization_id=organization_id).first()
        except (ValueError, TypeError):
            project = None
    if project is None:
        project = (
            Project.objects.filter(organization_id=organization_id).order_by("created_at").first()
        )
    if project is None:
        project = Project.objects.create(
            organization_id=organization_id,
            name="General",
            description="Default project created by workflow automation.",
            owner_id=actor_id,
            created_by_id=actor_id,
        )
    priority = str(config.get("priority") or "medium").lower()
    if priority not in {"low", "medium", "high", "urgent"}:
        priority = "medium"
    due_date = config.get("due_date")
    parsed_due = None
    if due_date:
        try:
            from django.utils.dateparse import parse_date

            parsed_due = parse_date(str(due_date)[:10])
        except (ValueError, TypeError):
            parsed_due = None
    assignee_id = config.get("assignee_id")
    task = ProjectTask.objects.create(
        organization_id=organization_id,
        project=project,
        title=title[:255],
        description=_stringify(config.get("description") or config.get("body") or ""),
        priority=priority,
        due_date=parsed_due,
        assignee_id=assignee_id if assignee_id else None,
        created_by_id=actor_id,
    )
    return {
        "ok": True,
        "task_id": str(task.id),
        "project_id": str(project.id),
        "title": task.title,
    }


def _run_crm(
    config: dict[str, Any],
    context: dict[str, Any],
    *,
    organization_id: str | None,
) -> dict[str, Any]:
    if not organization_id:
        raise NodeExecutionError("CRM node requires an organization context.")
    from apps.crm.infrastructure.models import Company, Contact

    action = str(config.get("action") or "create_contact").strip().lower()
    if action in {"create_company", "company"}:
        name = _stringify(config.get("name") or config.get("company_name") or "").strip()
        if not name:
            raise NodeExecutionError("CRM company node is missing a name.")
        company = Company.objects.create(
            organization_id=organization_id,
            name=name[:255],
            phone=_stringify(config.get("phone") or "")[:64],
        )
        return {"ok": True, "company_id": str(company.id), "name": company.name}
    if action in {"update_contact", "update"}:
        email = _stringify(config.get("email") or "").strip()
        contact = (
            Contact.objects.filter(organization_id=organization_id, email=email).first()
            if email
            else None
        )
        if contact is None:
            raise NodeExecutionError("CRM update node could not find a contact with that email.")
        for field in ("first_name", "last_name", "phone", "title"):
            if field in config:
                setattr(contact, field, _stringify(config.get(field))[:128])
        contact.save()
        return {"ok": True, "contact_id": str(contact.id), "updated": True}
    first_name = _stringify(config.get("first_name") or config.get("name") or "").strip()
    last_name = _stringify(config.get("last_name") or "").strip()
    if first_name and not last_name and " " in first_name:
        first_name, _, last_name = first_name.partition(" ")
    if not first_name:
        raise NodeExecutionError("CRM contact node is missing a name.")
    contact = Contact.objects.create(
        organization_id=organization_id,
        first_name=first_name[:128],
        last_name=last_name[:128],
        email=_stringify(config.get("email") or "").strip()[:254],
        phone=_stringify(config.get("phone") or "").strip()[:64],
        title=_stringify(config.get("title") or "").strip()[:128],
    )
    return {"ok": True, "contact_id": str(contact.id), "name": str(contact)}


def _queue_email_approval(
    config: dict[str, Any],
    *,
    organization_id: str | None,
    actor_id: str | None,
    run_id: str | None,
    node_id: str,
) -> dict[str, Any]:
    if not organization_id:
        raise NodeExecutionError("Send email node requires an organization context.")
    recipient = _stringify(config.get("to") or config.get("recipient") or "").strip()
    subject = _stringify(config.get("subject") or "Workflow email").strip()
    body = _stringify(config.get("body") or config.get("message") or config.get("text") or "")
    if not recipient:
        raise NodeExecutionError("Send email node is missing a recipient.")
    from apps.finance.infrastructure.models import ApprovalRequest

    try:
        entity_id = UUID(str(run_id)) if run_id else uuid4()
    except (ValueError, TypeError):
        entity_id = uuid4()
    approval = ApprovalRequest.objects.create(
        organization_id=organization_id,
        entity_type="workflow_email",
        entity_id=entity_id,
        action="send_email",
        title=f"Send email: {subject}"[:255],
        description=body,
        requested_by_id=actor_id if actor_id else None,
        metadata={
            "to": recipient,
            "subject": subject,
            "body": body,
            "run_id": str(run_id) if run_id else None,
            "node_id": node_id,
        },
    )
    return {
        "ok": True,
        "status": "pending_approval",
        "action": "send_email",
        "approval_id": str(approval.id),
        "to": recipient,
        "subject": subject,
    }


def _run_action_node(
    subtype: str,
    kind: str,
    config: dict[str, Any],
    context: dict[str, Any],
    *,
    node_id: str,
    organization_id: str | None,
    actor_id: str | None,
    run_id: str | None,
) -> dict[str, Any]:
    rendered = resolve_template(config, context)
    if subtype in {"ai", "ai_generate"} or subtype.startswith("ai_"):
        prompt = str(
            rendered.get("prompt") or rendered.get("description") or "Summarize the workflow input."
        )
        text = _run_ai(prompt, context, organization_id=organization_id)
        context["last_ai"] = text
        return {"text": text}
    if subtype in {"http_request", "http", "detect_api", "api"}:
        result = _run_http(rendered, context)
        if result.get("body") and rendered.get("respond_with_ai"):
            reply = _run_ai(
                str(rendered.get("prompt") or "Respond to the client using the API result."),
                {**context, "api_result": result},
                organization_id=organization_id,
            )
            result["client_response"] = reply
            context["last_ai"] = reply
        return result
    if subtype in {"send_email", "email"}:
        return _queue_email_approval(
            rendered,
            organization_id=organization_id,
            actor_id=actor_id,
            run_id=run_id,
            node_id=node_id,
        )
    if subtype in {"notify", "notification"}:
        return _run_notify(rendered, context, organization_id=organization_id, actor_id=actor_id)
    if subtype in {"create_task", "task"}:
        return _run_create_task(
            rendered, context, organization_id=organization_id, actor_id=actor_id
        )
    if subtype in {"crm", "crm_upsert", "crm_create_contact", "create_contact", "update_crm"}:
        return _run_crm(rendered, context, organization_id=organization_id)
    return {"ok": True, "passthrough": True, "subtype": subtype}


# ── Graph execution ───────────────────────────────────────────────


def _branch_of(edge: dict[str, Any]) -> str:
    data = edge.get("data") if isinstance(edge.get("data"), dict) else {}
    raw = (
        edge.get("sourceHandle")
        or data.get("branch")
        or data.get("sourceHandle")
        or edge.get("label")
        or edge.get("condition")
        or ""
    )
    value = str(raw).strip().lower()
    if value in {"true", "yes", "1", "if", "matched", "pass"}:
        return "true"
    if value in {"false", "no", "0", "else", "unmatched", "fail"}:
        return "false"
    return "default"


def _select_branches(edges: list[dict[str, Any]], matched: bool) -> list[dict[str, Any]]:
    branches = [_branch_of(edge) for edge in edges]
    if any(branch in {"true", "false"} for branch in branches):
        wanted = "true" if matched else "false"
        chosen = [edge for edge, branch in zip(edges, branches, strict=True) if branch == wanted]
        if not chosen and not matched:
            chosen = [
                edge for edge, branch in zip(edges, branches, strict=True) if branch == "default"
            ]
        return chosen
    if not matched and len(edges) <= 1:
        return []
    if len(edges) == 1:
        return edges if matched else []
    return [edges[0]] if matched else [edges[1]]


def execute_workflow_definition(
    definition: dict[str, Any] | None,
    input_payload: dict[str, Any] | None = None,
    *,
    organization_id: str | None = None,
    actor_id: str | None = None,
    run_id: str | None = None,
) -> dict[str, Any]:
    """Walk the workflow graph from trigger nodes and execute real actions."""
    definition = definition if isinstance(definition, dict) else {}
    nodes = definition.get("nodes") if isinstance(definition.get("nodes"), list) else []
    edges = definition.get("edges") if isinstance(definition.get("edges"), list) else []
    context: dict[str, Any] = {
        "input": input_payload or {},
        "nodes": {},
        "started_at": datetime.now(tz=UTC).isoformat(),
    }
    steps: list[dict[str, Any]] = []
    pending_approvals: list[str] = []

    if not nodes:
        return {
            "mode": "live",
            "processed": True,
            "warning": "Workflow has no nodes; echoed input only.",
            "echo": input_payload or {},
            "steps": steps,
            "pending_approvals": pending_approvals,
            "completed_at": datetime.now(tz=UTC).isoformat(),
        }

    by_id: dict[str, dict[str, Any]] = {}
    for index, node in enumerate(nodes):
        if not isinstance(node, dict):
            continue
        node_id = str(node.get("id") if node.get("id") is not None else f"node-{index}")
        by_id[node_id] = node
    outgoing: dict[str, list[dict[str, Any]]] = {node_id: [] for node_id in by_id}
    incoming: dict[str, int] = dict.fromkeys(by_id, 0)
    for edge in edges:
        if not isinstance(edge, dict):
            continue
        source = str(edge.get("source") or "")
        target = str(edge.get("target") or "")
        if source in by_id and target in by_id:
            outgoing[source].append(edge)
            incoming[target] += 1

    trigger_ids = [
        node_id
        for node_id, node in by_id.items()
        if _node_kind(node) == "trigger"
        or _node_subtype(node) in {"manual", "webhook", "schedule", "record_created"}
    ]
    start_ids = (
        trigger_ids
        or [node_id for node_id, count in incoming.items() if count == 0]
        or list(by_id)[:1]
    )

    queue: deque[str] = deque(start_ids)
    executed: set[str] = set()
    _update_context = context["nodes"]

    while queue:
        node_id = queue.popleft()
        if node_id in executed:
            continue
        executed.add(node_id)
        node = by_id.get(node_id)
        if node is None:
            continue
        subtype = _node_subtype(node)
        kind = _node_kind(node)
        label = _node_label(node)
        config = _node_config(node)
        step: dict[str, Any] = {
            "id": node_id,
            "label": label,
            "kind": kind or "unknown",
            "subtype": subtype,
            "status": "succeeded",
        }
        started = time.monotonic()
        branch: bool | None = None
        try:
            is_condition = kind == "condition" or subtype in {
                "if",
                "if_else",
                "filter",
                "condition",
            }
            if is_condition:
                expression = config.get("expression")
                if expression in (None, "") and subtype == "filter":
                    field = config.get("field")
                    operator = str(config.get("operator") or "equals").lower()
                    expected = config.get("value")
                    actual = _lookup(context, str(field or "input"))
                    if operator == "exists":
                        matched = actual not in (None, "")
                    elif operator in {"not_equals", "!="}:
                        matched = actual != expected
                    elif operator in {"contains"}:
                        matched = str(expected or "") in str(actual or "")
                    elif operator in {">", "greater_than"}:
                        matched = float(actual or 0) > float(expected or 0)
                    elif operator in {"<", "less_than"}:
                        matched = float(actual or 0) < float(expected or 0)
                    else:
                        matched = actual == expected
                else:
                    matched = evaluate_condition(expression, context)
                branch = matched
                step["result"] = {
                    "branch": "true" if matched else "false",
                    "matched": matched,
                    "expression": expression
                    if expression not in (None, "")
                    else f"{config.get('field', 'input')} {config.get('operator', 'equals')} {config.get('value', '')}",
                }
            elif kind == "trigger" or subtype in {
                "manual",
                "webhook",
                "schedule",
                "record_created",
            }:
                step["result"] = {
                    "ok": True,
                    "trigger": subtype or "trigger",
                    "payload_keys": sorted((input_payload or {}).keys()),
                }
            else:
                retries_raw = config.get("retries")
                default_retries = (
                    2 if subtype in {"http_request", "http", "detect_api", "api"} else 0
                )
                try:
                    retries = (
                        max(0, min(int(retries_raw), 5))
                        if retries_raw is not None
                        else default_retries
                    )
                except (TypeError, ValueError):
                    retries = default_retries
                try:
                    delay = max(
                        0.0,
                        min(float(config.get("retry_delay_seconds") or 0), 2.0),
                    )
                except (TypeError, ValueError):
                    delay = 0.0
                attempts = 0
                last_error: Exception | None = None
                last_result: dict[str, Any] | None = None
                result: dict[str, Any] = {}
                while attempts <= retries:
                    attempts += 1
                    try:
                        result = _run_action_node(
                            subtype,
                            kind,
                            config,
                            context,
                            node_id=node_id,
                            organization_id=organization_id,
                            actor_id=actor_id,
                            run_id=run_id,
                        )
                        last_error = None
                        last_result = None
                        break
                    except NodeExecutionError as exc:
                        last_error = exc
                        last_result = exc.result
                    except Exception as exc:
                        last_error = exc
                        last_result = None
                    if attempts <= retries and delay:
                        time.sleep(delay)
                step["attempts"] = attempts
                if last_error is not None:
                    if last_result:
                        step["result"] = last_result
                    raise NodeExecutionError(str(last_error), result=last_result)
                step["result"] = result
                if result.get("approval_id"):
                    pending_approvals.append(str(result["approval_id"]))
            _update_context[node_id] = step["result"]
        except Exception as exc:
            logger.exception("workflow_node_failed", extra={"node": node_id, "subtype": subtype})
            step["status"] = "failed"
            step["error"] = str(exc)[:500]
            step["duration_ms"] = round((time.monotonic() - started) * 1000, 2)
            steps.append(step)
            on_error = str(config.get("on_error") or "fail").lower()
            if on_error == "continue":
                for edge in outgoing.get(node_id, []):
                    queue.append(str(edge.get("target")))
                continue
            return {
                "mode": "live",
                "processed": False,
                "failed_at": node_id,
                "error": step["error"],
                "steps": steps,
                "context": context,
                "pending_approvals": pending_approvals,
                "completed_at": datetime.now(tz=UTC).isoformat(),
            }

        step["duration_ms"] = round((time.monotonic() - started) * 1000, 2)
        steps.append(step)
        outgoing_edges = outgoing.get(node_id, [])
        if branch is not None:
            next_edges = _select_branches(outgoing_edges, branch)
        else:
            next_edges = outgoing_edges
        for edge in next_edges:
            target = str(edge.get("target") or "")
            if target in by_id and target not in executed:
                queue.append(target)

    return {
        "mode": "live",
        "processed": True,
        "steps": steps,
        "context": context,
        "pending_approvals": pending_approvals,
        "completed_at": datetime.now(tz=UTC).isoformat(),
    }
