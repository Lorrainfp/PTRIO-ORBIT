import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import backup_supabase_resources as backup


class StorageMock(BaseHTTPRequestHandler):
    source_objects = {
        "hello.txt": b"hello ORBIT",
        "sub/data.bin": b"\x00\x01\x02payload",
    }
    source_buckets = [{
        "id": "documents",
        "name": "documents",
        "public": False,
        "file_size_limit": 1048576,
        "allowed_mime_types": ["text/plain", "application/octet-stream"],
    }]
    target_buckets = []
    target_objects = {}
    target_cache_control = {}

    def log_message(self, *_args):
        pass

    def _json(self, status, value):
        raw = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _bytes(self, status, value, content_type="application/octet-stream"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(value)))
        self.end_headers()
        self.wfile.write(value)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/auth/v1/admin/users":
            query = parse_qs(parsed.query)
            page = int(query.get("page", ["1"])[0])
            self._json(200, {"users": [{"id": "user-1", "email": "u@example.test"}] if page == 1 else []})
            return
        if parsed.path == "/storage/v1/bucket":
            buckets = self.source_buckets if self.server.role == "source" else self.target_buckets
            self._json(200, buckets)
            return
        prefix = "/storage/v1/object/authenticated/documents/"
        if parsed.path.startswith(prefix):
            object_name = unquote(parsed.path[len(prefix):])
            objects = self.source_objects if self.server.role == "source" else self.target_objects
            if object_name not in objects:
                self._json(404, {"message": "not found"})
            else:
                self._bytes(200, objects[object_name])
            return
        self._json(404, {"message": "unknown route"})

    def do_POST(self):
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        if parsed.path == "/storage/v1/object/list/documents":
            payload = json.loads(body or b"{}")
            prefix = payload.get("prefix", "")
            if prefix == "":
                self._json(200, [
                    {"name": "hello.txt", "id": "file-1", "metadata": {"mimetype": "text/plain", "size": 11, "cacheControl": "3600"}},
                    {"name": "sub", "id": None},
                ])
            elif prefix == "sub":
                self._json(200, [
                    {"name": "data.bin", "id": "file-2", "metadata": {"mimetype": "application/octet-stream", "size": 10}},
                ])
            else:
                self._json(200, [])
            return
        if parsed.path == "/storage/v1/bucket":
            payload = json.loads(body)
            self.target_buckets.append(payload)
            self._json(200, payload)
            return
        prefix = "/storage/v1/object/documents/"
        if parsed.path.startswith(prefix):
            object_name = unquote(parsed.path[len(prefix):])
            self.target_objects[object_name] = body
            self.target_cache_control[object_name] = self.headers.get("cache-control")
            self._json(200, {"Key": f"documents/{object_name}"})
            return
        self._json(404, {"message": "unknown route"})


class BackupResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), StorageMock)
        cls.server.role = "source"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()

    def setUp(self):
        StorageMock.target_buckets = []
        StorageMock.target_objects = {}
        StorageMock.target_cache_control = {}

    def test_export_auth_and_nested_storage_then_restore_and_verify_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            auth_count = backup.export_auth(self.url, "test-key", root / "auth")
            bucket_count, object_count = backup.export_storage(self.url, "test-key", root)
            self.assertEqual(auth_count, 1)
            self.assertEqual(bucket_count, 1)
            self.assertEqual(object_count, 2)
            self.assertTrue((root / "storage" / "objects" / "documents" / "sub" / "data.bin").is_file())

            self.server.role = "target"
            restored_buckets, restored_objects = backup.restore_storage(self.url, "test-key", root)
            self.assertEqual(restored_buckets, 1)
            self.assertEqual(restored_objects, 2)
            self.assertEqual(StorageMock.target_objects, StorageMock.source_objects)
            self.assertEqual(StorageMock.target_buckets[0]["id"], "documents")
            self.assertEqual(StorageMock.target_cache_control["hello.txt"], "3600")
            self.server.role = "source"

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(backup.ApiError):
                backup.safe_object_path(Path(tmp), "documents", "../outside.txt")


if __name__ == "__main__":
    unittest.main()
