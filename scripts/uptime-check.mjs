#!/usr/bin/env node
/**
 * Uptime check for the Novixa production endpoints.
 *
 * Usage: node scripts/uptime-check.mjs
 * Env overrides:
 *   UPTIME_API_HEALTH_URL  (default https://novixa-api.vercel.app/api/v1/health/)
 *   UPTIME_WEB_URL         (default https://www.novixaai.site/)
 *   UPTIME_ALERT_WEBHOOK_URL (optional Slack/Discord/generic JSON webhook)
 */

const apiHealthUrl =
  process.env.UPTIME_API_HEALTH_URL || "https://novixa-api.vercel.app/api/v1/health/";
const webUrl = process.env.UPTIME_WEB_URL || "https://www.novixaai.site/";
const alertWebhookUrl = process.env.UPTIME_ALERT_WEBHOOK_URL || "";
const timeoutMs = Number(process.env.UPTIME_TIMEOUT_MS || 15000);

async function check(name, url, validate) {
  const started = Date.now();
  try {
    const response = await fetch(url, {
      method: "GET",
      redirect: "follow",
      headers: { "user-agent": "novixa-uptime-monitor/1.0" },
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status} ${response.statusText}`);
    }
    if (validate) {
      const body = await response.json();
      validate(body);
    }
    return { name, url, ok: true, status: response.status, durationMs: Date.now() - started };
  } catch (error) {
    return {
      name,
      url,
      ok: false,
      status: 0,
      durationMs: Date.now() - started,
      error: error instanceof Error ? error.message : String(error),
    };
  }
}

function validateHealth(body) {
  if (!body || body.status !== "ok") {
    throw new Error(`Unhealthy status: ${JSON.stringify(body?.checks ?? body)}`);
  }
  if (body.checks?.database !== "ok") {
    throw new Error(`Database check failed: ${JSON.stringify(body.checks)}`);
  }
}

async function notify(results) {
  if (!alertWebhookUrl) return;
  const failures = results.filter((r) => !r.ok);
  const payload = {
    text: `Novixa uptime alert: ${failures.map((r) => `${r.name} ${r.error}`).join("; ")}`,
    service: "novixa-uptime",
    failures,
    checkedAt: new Date().toISOString(),
  };
  try {
    await fetch(alertWebhookUrl, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(timeoutMs),
    });
  } catch (error) {
    console.error("Alert webhook failed:", error instanceof Error ? error.message : error);
  }
}

const results = await Promise.all([
  check("api-health", apiHealthUrl, validateHealth),
  check("web", webUrl),
]);

for (const result of results) {
  const detail = result.ok
    ? `OK ${result.status} in ${result.durationMs}ms`
    : `FAIL ${result.error} in ${result.durationMs}ms`;
  console.log(`[uptime] ${result.name} ${result.url} -> ${detail}`);
}

if (results.some((r) => !r.ok)) {
  await notify(results);
  process.exit(1);
}
