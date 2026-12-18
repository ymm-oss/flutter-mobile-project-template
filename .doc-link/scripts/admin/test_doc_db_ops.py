"""外部 API を使わない、CLI と doc-db MCP 境界の統合テスト。"""

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


CLI = Path(__file__).with_name("doc_db_ops.py")
CONFIG = Path(".doc-db/doc-db.yaml")


class MockMcp(ThreadingHTTPServer):
    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.active = {}
        self.trash = {}
        self.jobs = {}
        self.calls = []
        self.errors = {}
        self.job_status = {"status": "done", "failed": 0}
        self.results = []

    def tool(self, name, args):
        self.calls.append((name, args))
        if name in self.errors:
            return self.errors[name]
        if name == "list_indexes":
            return {"indexes": [{"key": k, "series": v, "doc_count": 1} for k, v in self.active.items()]}
        if name == "list_trashed_indexes":
            return {"indexes": [{"key": k, "remaining_seconds": 3600} for k in self.trash]}
        if name == "trash_index":
            self.trash[args["key"]] = self.active.pop(args["key"])
            return {"key": args["key"], "trashed": True}
        if name == "restore_index":
            self.active[args["key"]] = self.trash.pop(args["key"])
            return {"key": args["key"], "restored": True}
        if name == "delete_series":
            self.active[args["key"]].remove(args["series"])
            return {"removed_records": 1, "updated_records": 0}
        if name == "sync_documents":
            job = f"job-{len(self.jobs) + 1}"
            self.jobs[job] = self.job_status.copy()
            self.active[args["key"]] = [args["series"]] if args["documents"] else None
            return {"job_id": job}
        if name == "get_sync_status":
            if args["job_id"] not in self.jobs:
                return {"rpc_error": {"message": "指定の job_id が見つかりません", "code": -32602}}
            return self.jobs[args["job_id"]]
        if name == "query":
            return {"results": self.results, "warnings": ["mock warning"]}
        raise AssertionError(name)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        assert self.path == "/mcp"
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        method = request["method"]
        if method != "initialize":
            assert self.headers["Mcp-Session-Id"] == "mock-session"
            assert self.headers["MCP-Protocol-Version"] == "2025-03-26"
        if method == "notifications/initialized":
            self.send_response(202)
            self.end_headers()
            return
        reply = {"jsonrpc": "2.0", "id": request["id"]}
        if method == "initialize":
            reply["result"] = {"protocolVersion": "2025-03-26"}
        else:
            assert method == "tools/call"
            tool = request["params"]
            result = self.server.tool(tool["name"], tool["arguments"])
            if "rpc_error" in result:
                reply["error"] = result["rpc_error"]
            elif tool["name"] == "query":
                reply["result"] = {"content": [{"type": "text", "text": json.dumps(result)}]}
            else:
                reply["result"] = {"structuredContent": result}
        self.send_response(200)
        if method == "initialize":
            self.send_header("Content-Type", "application/json")
            self.send_header("Mcp-Session-Id", "mock-session")
            data = json.dumps(reply).encode()
        else:
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            data = b": stream started\n\nevent: message\ndata: " + json.dumps(reply).encode() + b"\n\n"
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class DocDbOpsTests(unittest.TestCase):
    def setUp(self):
        temp_dir = CLI.resolve().parents[3] / ".doc-link/local/tests"
        temp_dir.mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=temp_dir, prefix="doc-db-ops-test-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.server = MockMcp()
        self.addCleanup(self.server.server_close)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.addCleanup(self.shutdown)
        self.home = self.root / "home"
        port = self.home / CONFIG
        port.parent.mkdir(parents=True)
        port.write_text(f"server:\n  port: {self.server.server_port}\n")

    def shutdown(self):
        self.server.shutdown()
        self.thread.join()

    def run_cli(self, *args, exit_code=0, override=None, parse=True):
        env = os.environ.copy()
        env["HOME"] = str(self.home)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        if override is not None:
            home = self.root / f"home-{override}"
            (home / CONFIG).parent.mkdir(parents=True, exist_ok=True)
            (home / CONFIG).write_text(f"server:\n  port: {override}\n")
            env["HOME"] = str(home)
        proc = subprocess.run(
            [sys.executable, str(CLI), "--project-root", str(self.root), "--timeout", "2", *map(str, args)],
            capture_output=True, text=True, env=env, cwd=self.root, timeout=10,
        )
        self.assertEqual(proc.returncode, exit_code, (proc.stdout, proc.stderr))
        return json.loads(proc.stdout) if parse else proc

    def generic_location(self):
        import hashlib
        info = self.run_cli("generic", "list")
        identity = {field: info[field] for field in ("key", "series")}
        digest = hashlib.sha256(f"{identity['key']}\0{identity['series']}".encode()).hexdigest()
        return self.root / ".doc-link/local" / f"generic-docs-{digest}.json", identity

    def doc(self, name, text="Document content"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_generic_lifecycle_and_empty_resync(self):
        self.assertEqual(self.run_cli("generic", "list")["count"], 0)
        self.assertEqual(self.run_cli("generic", "query", "--query", "test")["status"], "empty")
        self.assertEqual(self.run_cli("generic", "resync")["status"], "unregistered")
        self.assertFalse(self.server.calls)
        a = self.doc("notebooks/a.MD")
        b = self.doc("notebooks/sub/b.txt")
        c = self.doc("notebooks/c.rst")

        self.assertEqual(self.run_cli("generic", "add", "notebooks")["added"], 2)
        added = self.run_cli("generic", "add", c, "--start-only")
        self.assertEqual((added["status"], added["total"]), ("accepted", 3))
        desired = self.server.calls[-1][1]
        self.assertEqual(desired, {
            **self.generic_location()[1],
            "documents": [{"path": str(p), "local_path": str(p)} for p in (a, c, b)],
        })
        self.assertEqual(self.run_cli("generic", "sync-status", "--job-id", added["job_id"])["status"], "done")
        self.assertEqual(self.run_cli("generic", "list")["documents"], list(map(str, (a, c, b))))

        b.unlink()
        self.assertEqual(self.run_cli("generic", "list")["missing"], 1)
        self.assertEqual(self.run_cli("generic", "remove", a)["pruned"], 1)
        self.assertTrue(a.is_file())
        self.assertEqual(self.run_cli("generic", "remove", c)["total"], 0)
        self.assertEqual(self.run_cli("generic", "resync")["total"], 0)
        self.assertEqual(self.run_cli("db", "list")["indexes"][0]["series"], None)

    def test_generic_query_options_fallback_and_index_state(self):
        a = self.doc("a.md", "Index INDEX config")
        b = self.doc("b.md", "設定")
        self.run_cli("generic", "add", a, b)

        result = self.run_cli("generic", "query", "--query", "「設定」", "--mode", "lex",
                              "--literal", "INDEX", "--literal", "CI", "--top-n", 5)
        self.assertEqual((result["backend"], result["results"]), ("doc-db", []))
        self.assertEqual(self.server.calls[-2:], [
            ("list_indexes", {}),
            ("query", {**self.generic_location()[1], "query": "「設定」", "mode": "lex",
                       "top_n": 5, "literals": ["INDEX", "CI"]}),
        ])
        self.assertIn("mock warning", result["warnings"])

        result = self.run_cli("generic", "query", "--query", "設定", "--literal", "INDEX",
                              "--fallback-term", "config")
        self.assertEqual(result["backend"], "doc-db")
        (self.home / CONFIG).unlink()
        manifest_before = (self.generic_location()[0]).read_bytes()
        result = self.run_cli("generic", "query", "--query", "設定", "--literal", "INDEX",
                              "--fallback-term", "config")
        self.assertEqual(result["backend"], "grep")
        self.assertEqual([x["path"] for x in result["results"]], [str(a), str(b)])
        self.assertTrue(result["warnings"])
        self.assertEqual((self.generic_location()[0]).read_bytes(), manifest_before)
        with socket.socket() as stopped:
            stopped.bind(("127.0.0.1", 0))
            result = self.run_cli("generic", "query", "--query", "設定", override=stopped.getsockname()[1])
        self.assertEqual(result["backend"], "grep")

        self.run_cli("db", "trash", "--key", self.generic_location()[1]["key"], override=self.server.server_port)
        for expected in ("KEY_TRASHED", "SERIES_NOT_FOUND"):
            result = self.run_cli("generic", "query", "--query", "設定", exit_code=3,
                                  override=self.server.server_port)
            self.assertEqual((result["status"], result["code"]), ("not_indexed", expected))
            self.server.trash.clear()
        self.run_cli("generic", "query", "--query", "設定", override="invalid", exit_code=1)

    def test_sync_partial_failure_retry_and_no_overlapping_submissions(self):
        a = self.doc("a.md")
        b = self.doc("b.md")
        self.server.job_status = {"status": "running", "failed": 0}
        old = self.run_cli("generic", "add", a, "--start-only")
        failure = self.run_cli("generic", "add", b, exit_code=1)
        self.assertEqual(failure["code"], "SYNC_IN_PROGRESS")
        self.assertEqual(len([1 for n, _ in self.server.calls if n == "sync_documents"]), 1)

        self.server.jobs.clear()  # 再起動後は新しい同期を受理できる。
        self.server.job_status = {"status": "done", "failed": 0, "document_errors": [
            {"path": str(b), "code": "EMBEDDING_FAILED", "skipped_chunks": [0]},
        ]}
        job = self.run_cli("generic", "add", b, exit_code=4)
        self.assertEqual(job["document_errors"][0]["code"], "EMBEDDING_FAILED")
        self.assertEqual(self.run_cli("generic", "list")["count"], 2)
        self.assertEqual(self.run_cli("generic", "sync-status", "--job-id", job["job_id"], exit_code=4)["status"], "done")

        self.server.errors["sync_documents"] = {"rpc_error": {
            "message": "mock rejection", "code": -31002, "data": {"code": "KEY_TRASHED"},
        }}
        manifest_before = (self.generic_location()[0]).read_bytes()
        self.assertEqual(self.run_cli("generic", "remove", b, exit_code=1)["code"], "KEY_TRASHED")
        self.assertEqual((self.generic_location()[0]).read_bytes(), manifest_before)
        self.assertEqual(old["status"], "accepted")

    def test_management_requires_real_explicit_keys_and_series(self):
        generic = self.generic_location()[1]["key"]
        prefix = generic.replace("doc-link-generic.", "doc-link.")
        key, other, series = f"{prefix}.specs", f"{prefix}.rules", "worktree-a/series"
        self.server.active = {key: [series, "old/branch"], other: None, "foreign": [series]}
        self.run_cli("db", "trash", exit_code=2, parse=False)
        self.run_cli("db", "restore", "--key", " ", exit_code=2, parse=False)
        self.run_cli("db", "delete-series", "--key", key, exit_code=2, parse=False)
        self.assertFalse(self.server.calls)
        self.assertEqual(len(self.run_cli("db", "list")["indexes"]), 2)
        result = self.run_cli("db", "delete-series", "--key", key, "--key", "unknown",
                              "--series", series, exit_code=1)
        self.assertEqual(result["status"], "foreign_key")
        result = self.run_cli("db", "delete-series", "--key", key, "--series", "missing")
        self.assertEqual((result["status"], self.server.calls[-1][0]), ("no_op", "list_indexes"))
        result = self.run_cli("db", "delete-series", "--key", key, "--key", other, "--series", series)
        self.assertEqual([x["status"] for x in result["results"]], ["deleted", "not_present"])
        self.assertEqual(self.server.active[key], ["old/branch"])
        self.assertTrue(self.run_cli("db", "trash", "--key", key)["trashed"])
        self.assertEqual(self.run_cli("db", "trashed")["indexes"][0]["key"], key)
        self.assertTrue(self.run_cli("db", "restore", "--key", key)["restored"])
        self.assertFalse((self.generic_location()[0]).exists())

    def test_invalid_manifest_is_not_used_for_sync(self):
        path = self.generic_location()[0]
        path.write_text(json.dumps({**self.generic_location()[1], "documents": ["relative.md"]}))
        self.run_cli("generic", "resync", exit_code=1)
        self.assertFalse(self.server.calls)

    def test_wait_timeout_keeps_accepted_manifest_and_job_id(self):
        a = self.doc("a.md")
        self.server.job_status = {"status": "running", "failed": 0}
        result = self.run_cli("generic", "add", a, "--wait", 1, exit_code=4)
        self.assertEqual(result["status"], "timeout")
        self.assertEqual(self.run_cli("generic", "list")["documents"], [str(a)])
        self.server.jobs[result["job_id"]]["status"] = "done"
        result = self.run_cli("generic", "sync-status", "--job-id", result["job_id"])
        self.assertEqual(result["status"], "done")


if __name__ == "__main__":
    unittest.main()
