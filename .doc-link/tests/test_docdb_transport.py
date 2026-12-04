"""HTTP 応答の途中切れと MCP クライアントの再試行を検証する。"""

import http.client
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from doc_link import docdb_client


class DocdbTransportTest(unittest.TestCase):
    def test_truncated_result_is_retried_once(self):
        response = Mock(headers={})
        results = (
            (b'{"id":2,"result":{"structuredContent":{"results":[]}}}', False),
            (http.client.IncompleteRead(b"{}"), True),
        )
        for last_result, fails in results:
            with self.subTest(fails=fails):
                client = docdb_client.Client(12345)
                response.read.side_effect = [
                    b'{"id":1,"result":{}}', b"",
                    http.client.IncompleteRead(b"{}"), last_result,
                ]
                with patch.object(docdb_client._LOCAL_HTTP, "open") as opener:
                    opener.return_value.__enter__.return_value = response
                    if fails:
                        with self.assertRaises(docdb_client.TransportError) as caught:
                            client.call("query", {})
                        self.assertTrue(caught.exception.retried)
                    else:
                        self.assertEqual(client.call("query", {}), {"results": []})
                    self.assertEqual(opener.call_count, 4)

    def test_truncated_http_error_preserves_status(self):
        stream = Mock()
        stream.read.side_effect = http.client.IncompleteRead(b"")
        url = docdb_client.endpoint_url(12345)
        error = urllib.error.HTTPError(url, 503, "Unavailable", {}, stream)
        self.addCleanup(error.close)
        with patch.object(docdb_client._LOCAL_HTTP, "open", side_effect=error):
            with self.assertRaises(docdb_client.HttpError) as caught:
                docdb_client.post_json_rpc(url, {"id": 1}, None, 1)
        self.assertEqual(caught.exception.status, 503)
