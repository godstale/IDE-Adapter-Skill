#!/usr/bin/env python3
"""
IDEAS (IDE Adapter Skill) WebSocket client for Claude Code.

Connects to the IDE Adapter VS Code extension, performs handshake,
sends a single request, and prints the JSON response.

Port and token are auto-detected from .vscode/settings.json if not specified.

Usage:
    python idea_client.py --topic <topic> --params '<json>'
    python idea_client.py --topic <topic> --params '<json>' --port 7200 --token <token>

Requirements:
    pip install websocket-client
"""

import argparse
import json
import sys
import uuid
from pathlib import Path

import websocket


def find_settings() -> dict:
    """Search for .vscode/settings.json from cwd upward and return parsed contents."""
    for directory in [Path.cwd(), *Path.cwd().parents]:
        settings_path = directory / ".vscode" / "settings.json"
        if settings_path.exists():
            try:
                with open(settings_path, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    return {}


def send_request(port: int, token, topic: str, params: dict) -> dict:
    """Connect to IDE Adapter, handshake, send request, return response."""
    ws = websocket.WebSocket()
    try:
        ws.connect(f"ws://localhost:{port}", timeout=5)
    except Exception as e:
        return {"error": {"code": "CONNECTION_FAILED", "message": str(e)}}

    try:
        handshake = {"type": "handshake"}
        if token:
            handshake["token"] = token
        ws.send(json.dumps(handshake))
        hs_resp = json.loads(ws.recv())

        if "error" in hs_resp:
            return hs_resp

        request = {
            "topic": topic,
            "requestId": str(uuid.uuid4()),
            "params": params,
        }
        ws.send(json.dumps(request))
        return json.loads(ws.recv())

    except Exception as e:
        return {"error": {"code": "REQUEST_FAILED", "message": str(e)}}
    finally:
        ws.close()


def main():
    # Fix stdout encoding on Windows (prevents UnicodeEncodeError with cp949)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="IDEAS WebSocket client")
    parser.add_argument("--port", type=int, default=None,
                        help="Server port (default: from .vscode/settings.json or 7200)")
    parser.add_argument("--token", default=None,
                        help="Auth token (default: from .vscode/settings.json)")
    parser.add_argument("--topic", required=True, help="Request topic")
    parser.add_argument("--params", default="{}", help="Request params as JSON string")
    args = parser.parse_args()

    # Auto-detect port and token from .vscode/settings.json
    settings = find_settings()
    port = args.port or settings.get("idea.server.port", 7200)
    token = args.token or settings.get("idea.server.authToken")

    try:
        params = json.loads(args.params)
    except json.JSONDecodeError as e:
        print(json.dumps({"error": {"code": "INVALID_PARAMS", "message": f"Invalid JSON: {e}"}}))
        sys.exit(1)

    result = send_request(port, token, args.topic, params)
    print(json.dumps(result, ensure_ascii=False, indent=2))

    if "error" in result:
        sys.exit(1)


if __name__ == "__main__":
    main()
