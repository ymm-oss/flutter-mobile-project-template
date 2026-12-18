"""文書ツールの E2E 用。ネットワーク境界は localhost の MCP だけ。"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread


class ToolError(Exception):
    def __init__(self, code):
        self.code = code


class FakeMcp:
    def __init__(self):
        self.probes = 0
        self.requests = []
        self.jobs = {}
        self.indexes = {}
        self.trashed = {}
        self.sync_errors = {}
        self.query_errors = {}
        self.query_results = {}
        self.query_warnings = {}
        self.unavailable = False

    def requests_for(self, name):
        return [args for tool, args in self.requests if tool == name]

    def call(self, name, args):
        self.requests.append((name, args))
        if name == "list_indexes":
            return {"indexes": [
                {"key": key, "series": sorted(series)}
                for key, series in sorted(self.indexes.items())
            ]}
        if name == "list_trashed_indexes":
            return {"indexes": [{"key": key} for key in sorted(self.trashed)]}
        if name == "get_sync_status":
            return self.jobs[args["job_id"]]

        key = args["key"]
        if name == "trash_index":
            self.trashed[key] = self.indexes.pop(key)
            return {"key": key}
        if name == "restore_index":
            self.indexes[key] = self.trashed.pop(key)
            return {"key": key}
        if key in self.trashed:
            raise ToolError("KEY_TRASHED")

        series = args["series"]
        if name == "sync_documents":
            documents = args["documents"]
            job_id = f"job-{len(self.jobs) + 1}"
            code = self.sync_errors.get(key)
            if code:
                status = {
                    "status": "failed", "code": code, "processed": 0,
                    "skipped": 0, "failed": len(documents), "document_errors": [],
                }
            else:
                self.indexes.setdefault(key, {})[series] = documents
                status = {
                    "status": "done", "processed": len(documents), "skipped": 0,
                    "failed": 0, "errors": [], "document_errors": [],
                }
            self.jobs[job_id] = status
            return {"job_id": job_id}
        if name == "query":
            if series not in self.indexes.get(key, {}):
                raise ToolError("KEY_NOT_FOUND")
            if key in self.query_errors:
                raise ToolError(self.query_errors[key])
            response = {"results": self.query_results.get(key, [])}
            if key in self.query_warnings:
                response["warnings"] = self.query_warnings[key]
            return response
        if name == "delete_series":
            del self.indexes[key][series]
            return {"key": key, "series": series}
        raise AssertionError(f"予期しない MCP tool: {name}")

    def __enter__(self):
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                if self.path != "/mcp":
                    self.send_error(404)
                    return
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                method = request["method"]
                if method == "initialize":
                    fake.probes += 1
                if fake.unavailable:
                    self.send_error(503)
                    return
                if method == "initialize":
                    payload = {"result": {
                        "protocolVersion": "2025-03-26",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "fake-doc-db", "version": "0.5.2"},
                    }}
                elif self.headers.get("Mcp-Session-Id") != "fake-session":
                    self.send_error(400)
                    return
                elif method == "notifications/initialized":
                    self.send_response(202)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                elif method == "tools/call":
                    params = request["params"]
                    try:
                        result = fake.call(params["name"], params["arguments"])
                    except ToolError as exc:
                        payload = {"error": {
                            "code": -32603, "message": "fake failure",
                            "data": {"code": exc.code},
                        }}
                    else:
                        payload = {"result": {
                            "content": [{"type": "text", "text": json.dumps(result)}],
                            "structuredContent": result,
                        }}
                else:
                    self.send_error(400)
                    return
                body = json.dumps({"jsonrpc": "2.0", "id": request["id"], **payload}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                if method == "initialize":
                    self.send_header("Mcp-Session-Id", "fake-session")
                self.end_headers()
                self.wfile.write(body)

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_port
        self.thread = Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05})
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
