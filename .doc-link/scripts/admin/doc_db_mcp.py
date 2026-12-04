"""既存の doc-db に接続する管理操作用 Streamable HTTP クライアント。"""

from __future__ import annotations

import http.client
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from doc_link import docdb_client

PROTOCOL_VERSION = "2025-03-26"


class DocDbError(RuntimeError):
    def __init__(self, message: str, code: str | int | None = None):
        super().__init__(message)
        self.code = code


class Client:
    def __init__(self, timeout: int):
        try:
            self.port = docdb_client.read_port()
        except docdb_client.PortUnavailable as exc:
            code = "PORT_UNAVAILABLE" if isinstance(exc.__cause__, FileNotFoundError) else None
            raise DocDbError(exc.detail, code) from None
        self.timeout = timeout
        self._session = None
        self._version = None
        self._seq = 0

    def _post(self, method: str, params: dict | None = None, *, notify: bool = False):
        body = {"jsonrpc": "2.0", "method": method}
        if not notify:
            self._seq += 1
            body["id"] = self._seq
        if params is not None:
            body["params"] = params
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self._session:
            headers["Mcp-Session-Id"] = self._session
        if self._version:
            headers["MCP-Protocol-Version"] = self._version
        # プロキシや HTTP redirect を経由せず、ローカルサーバーだけに送る。
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=self.timeout)
        try:
            conn.request("POST", "/mcp", json.dumps(body).encode("utf-8"), headers)
            with conn.getresponse() as response:
                if not 200 <= response.status < 300:
                    raise DocDbError(f"doc-db MCP: HTTP {response.status}")
                if notify:
                    return None, None
                if response.headers.get_content_type() == "text/event-stream":
                    reply = self._read_sse(response, body["id"])
                else:
                    reply = json.load(response)
                session = response.getheader("Mcp-Session-Id")
        except (OSError, http.client.HTTPException) as e:
            raise DocDbError(f"doc-db MCP (127.0.0.1:{self.port}) と通信できません: {e}") from e
        except ValueError as e:
            raise DocDbError("doc-db MCP 応答を JSON として読めません") from e
        finally:
            conn.close()
        if not isinstance(reply, dict) or reply.get("id") != body["id"]:
            raise DocDbError("doc-db MCP 応答の ID が一致しません")
        if isinstance(error := reply.get("error"), dict):
            data = error.get("data")
            code = data.get("code") if isinstance(data, dict) else None
            raise DocDbError(str(error.get("message", "doc-db MCP エラー")), code or error.get("code"))
        if not isinstance(result := reply.get("result"), dict):
            raise DocDbError("doc-db MCP 応答に result オブジェクトがありません")
        return result, session

    @staticmethod
    def _read_sse(response, expected_id: int) -> dict | None:
        data = []
        for line in response:
            if line.startswith(b"data:"):
                data.append(line[5:].strip())
            elif not line.strip() and data:
                payload = b"\n".join(data)
                data.clear()
                if not payload:
                    continue
                event = json.loads(payload)
                if isinstance(event, dict) and event.get("id") == expected_id:
                    return event
        return None

    def call(self, name: str, arguments: dict) -> dict:
        if self._version is None:
            result, self._session = self._post("initialize", {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "project-doc-db-ops", "version": "1.0"},
            })
            version = result.get("protocolVersion")
            if not isinstance(version, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", version):
                raise DocDbError("doc-db MCP initialize 応答の protocolVersion が不正です")
            self._version = version
            self._post("notifications/initialized", notify=True)
        result, _ = self._post("tools/call", {"name": name, "arguments": arguments})
        value = result.get("structuredContent")
        content = result.get("content")
        if content is not None and not isinstance(content, list):
            raise DocDbError(f"doc-db MCP ツール応答が不正です: {name}")
        text = next((
            item["text"] for item in (content or [])
            if isinstance(item, dict) and item.get("type") == "text" and isinstance(item.get("text"), str)
        ), None)
        if value is None and isinstance(text, str):
            try:
                value = json.loads(text)
            except json.JSONDecodeError:
                pass
        if result.get("isError"):
            code = value.get("code") if isinstance(value, dict) else None
            raise DocDbError(text or f"doc-db MCP ツールが失敗しました: {name}", code)
        if not isinstance(value, dict):
            raise DocDbError(f"doc-db MCP ツール応答が不正です: {name}")
        return value
