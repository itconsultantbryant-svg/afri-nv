"""Gmail API client (REST v1) used by the email service."""

from __future__ import annotations

import base64
from email.message import EmailMessage
from typing import Any

import httpx

GMAIL_BASE = "https://gmail.googleapis.com/gmail/v1/users/me"


class GmailError(RuntimeError):
    pass


def _headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}


def _request(method: str, url: str, token: str, **kwargs: Any) -> dict:
    try:
        response = httpx.request(method, url, headers=_headers(token), timeout=25, **kwargs)
    except httpx.HTTPError as exc:
        raise GmailError("Gmail is unreachable. Try again.") from exc
    if response.status_code >= 400:
        raise GmailError(f"Gmail rejected the request ({response.status_code}).")
    try:
        return response.json()
    except ValueError as exc:
        raise GmailError("Gmail returned an invalid response.") from exc


def list_message_ids(token: str, *, query: str = "", max_results: int = 10) -> list[str]:
    data = _request(
        "GET",
        f"{GMAIL_BASE}/messages",
        token,
        params={"q": query or "in:inbox", "maxResults": max(1, min(max_results, 25))},
    )
    return [str(item.get("id")) for item in data.get("messages") or [] if item.get("id")]


def _header(headers: list[dict], name: str) -> str:
    wanted = name.lower()
    for header in headers:
        if str(header.get("name", "")).lower() == wanted:
            return str(header.get("value", ""))
    return ""


def _decode_body(payload: dict) -> str:
    def walk(part: dict) -> str:
        mime = str(part.get("mimeType") or "")
        body = part.get("body") or {}
        data = body.get("data")
        if data and mime == "text/plain":
            try:
                return base64.urlsafe_b64decode(data + "==").decode("utf-8", "replace")
            except Exception:
                return ""
        for child in part.get("parts") or []:
            text = walk(child)
            if text:
                return text
        return ""

    text = walk(payload)
    if text:
        return text
    data = (payload.get("body") or {}).get("data")
    if data:
        try:
            return base64.urlsafe_b64decode(data + "==").decode("utf-8", "replace")
        except Exception:
            return ""
    return ""


def parse_message(data: dict) -> dict:
    payload = data.get("payload") or {}
    headers = payload.get("headers") or []
    return {
        "id": str(data.get("id") or ""),
        "thread_id": str(data.get("threadId") or ""),
        "snippet": str(data.get("snippet") or ""),
        "subject": _header(headers, "Subject"),
        "from": _header(headers, "From"),
        "to": _header(headers, "To"),
        "date": _header(headers, "Date"),
        "message_id": _header(headers, "Message-ID") or _header(headers, "Message-Id"),
        "references": _header(headers, "References"),
        "body": _decode_body(payload),
        "labels": data.get("labelIds") or [],
    }


def get_message(token: str, message_id: str) -> dict:
    data = _request("GET", f"{GMAIL_BASE}/messages/{message_id}", token, params={"format": "full"})
    return parse_message(data)


def get_metadata(token: str, message_id: str) -> dict:
    data = _request(
        "GET",
        f"{GMAIL_BASE}/messages/{message_id}",
        token,
        params=[
            ("format", "metadata"),
            ("metadataHeaders", "Subject"),
            ("metadataHeaders", "From"),
            ("metadataHeaders", "Date"),
        ],
    )
    return parse_message(data)


def send_message(
    token: str,
    *,
    to: str,
    subject: str,
    body: str,
    thread_id: str = "",
    in_reply_to: str = "",
    references: str = "",
    cc: str = "",
) -> dict:
    message = EmailMessage()
    message["To"] = to
    if cc:
        message["Cc"] = cc
    message["Subject"] = subject
    if in_reply_to:
        message["In-Reply-To"] = in_reply_to
        message["References"] = references or in_reply_to
    message.set_content(body)
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii").rstrip("=")
    payload: dict[str, Any] = {"raw": raw}
    if thread_id:
        payload["threadId"] = thread_id
    return _request("POST", f"{GMAIL_BASE}/messages/send", token, json=payload)


def profile(token: str) -> dict:
    return _request("GET", f"{GMAIL_BASE}/profile", token)
