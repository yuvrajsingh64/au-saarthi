"""Zero-dependency WSGI-to-API-Gateway v2 (HTTP API) Lambda handler + 24h refresh handler."""

from __future__ import annotations

import base64
import io
import json
import os
from urllib.parse import urlencode

from backend.app import app


def api_handler(event: dict, context) -> dict:
    """Invoke Flask WSGI app from AWS API Gateway HTTP API (v2) event."""
    rc = event.get("requestContext", {})
    http_info = rc.get("http", {})
    method = http_info.get("method", event.get("httpMethod", "GET"))
    raw_path = event.get("rawPath", event.get("path", "/"))
    raw_query = event.get("rawQueryString", "")
    if not raw_query and isinstance(event.get("queryStringParameters"), dict):
        raw_query = urlencode(event["queryStringParameters"])

    headers = event.get("headers") or {}
    body_str = event.get("body") or ""
    if event.get("isBase64Encoded") and body_str:
        body_bytes = base64.b64decode(body_str)
    else:
        body_bytes = body_str.encode("utf-8")

    environ = {
        "REQUEST_METHOD": method,
        "SCRIPT_NAME": "",
        "PATH_INFO": raw_path,
        "QUERY_STRING": raw_query,
        "SERVER_NAME": headers.get("host", "lambda"),
        "SERVER_PORT": headers.get("x-forwarded-port", "443"),
        "SERVER_PROTOCOL": "HTTP/1.1",
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": headers.get("x-forwarded-proto", "https"),
        "wsgi.input": io.BytesIO(body_bytes),
        "wsgi.errors": io.StringIO(),
        "wsgi.multithread": False,
        "wsgi.multiprocess": False,
        "wsgi.run_once": True,
        "CONTENT_LENGTH": str(len(body_bytes)),
    }
    if "content-type" in {k.lower(): k for k in headers}:
        ct_key = {k.lower(): k for k in headers}["content-type"]
        environ["CONTENT_TYPE"] = headers[ct_key]

    for k, v in headers.items():
        environ[f"HTTP_{k.upper().replace('-', '_')}"] = v

    captured_status = "200 OK"
    captured_headers = []

    def start_response(status, resp_headers, exc_info=None):
        nonlocal captured_status, captured_headers
        captured_status = status
        captured_headers = resp_headers

    resp_chunks = app.wsgi_app(environ, start_response)
    raw_body = b"".join(resp_chunks)
    if hasattr(resp_chunks, "close"):
        resp_chunks.close()

    status_code = int(captured_status.split(" ", 1)[0])
    out_headers = {k: v for k, v in captured_headers}
    is_binary = not any(
        ct in out_headers.get("Content-Type", "").lower()
        for ct in ("text/", "application/json", "application/javascript")
    )
    return {
        "statusCode": status_code,
        "headers": out_headers,
        "body": base64.b64encode(raw_body).decode("ascii") if is_binary else raw_body.decode("utf-8"),
        "isBase64Encoded": is_binary,
    }


def refresh_handler(event: dict, context) -> dict:
    """Scheduled 24-hour EventBridge handler verifying KB health & logging summary."""
    with app.test_client() as client:
        resp = client.post("/api/v1/admin/refresh", json={})
        return {"statusCode": resp.status_code, "body": json.dumps(resp.get_json())}
