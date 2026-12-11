"""Exercise the real command and OpenAI SDK against a loopback Images API."""

import base64
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

CLI = Path(__file__).resolve().parents[1] / "gpt_image_cli.py"
PNG64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4z/AfAAQAAf8iCjrwAAAAAElFTkSuQmCC"
PNG = base64.b64decode(PNG64)


class ImagesAPI(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.calls.append((self.path, self.headers["Content-Type"], body))
        status, data = self.server.reply
        if status is None:  # Received the request; connection lost before the response.
            self.close_connection = True
            return
        payload = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


class ImageCommand(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name).resolve()
        self.api = ThreadingHTTPServer(("127.0.0.1", 0), ImagesAPI)
        self.api.calls = []
        self.api.reply = (200, {"created": 1, "data": [{"b64_json": PNG64}]})
        thread = threading.Thread(target=self.api.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self.api.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(self.api.shutdown)

    def cli(self, *args, prompt="雲を描く", with_key=True):
        # Do not inherit API keys, SDK logs, or an alternate provider from the host.
        keys = ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR")
        env = {k: os.environ[k] for k in keys if k in os.environ}
        if with_key:
            env["OPENAI_API_KEY"] = "offline-fixture"
        env.update(PYTHONIOENCODING="ascii", NO_PROXY="127.0.0.1",
                   OPENAI_BASE_URL=f"http://127.0.0.1:{self.api.server_port}/v1",
                   HTTP_PROXY="http://127.0.0.1:1", HTTPS_PROXY="http://127.0.0.1:1")
        return subprocess.run([sys.executable, str(CLI), *args], cwd=self.cwd, env=env,
                              input=prompt, capture_output=True, encoding="utf-8", timeout=30)

    def saved(self, result, directory):
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
        self.assertEqual(result.stderr, "")
        [line] = result.stdout.splitlines()
        path = Path(line)
        self.assertTrue(path.is_absolute())
        self.assertEqual(path.parent, directory)
        self.assertEqual(path.read_bytes(), PNG)
        return path

    def test_help_is_an_offline_parameter_reference(self):
        result = self.cli("--help", with_key=False)
        self.assertEqual((result.returncode, result.stderr, self.api.calls), (0, "", []))
        for example in ("--model", "gpt-image-2.6-sunburst", "gpt-image-2.6-flare",
                        "--size", "1024x1536", "--quality", "low", "xhigh", "max", "--output-dir", "--name",
                        "--complexity", "--background", "--moderation"):
            self.assertIn(example, result.stdout)

    def test_generate_utf8_preserves_bytes_and_existing_files(self):
        prompt = "冬の街。\n一盏灯。"
        (self.cwd / "指示 file.txt").write_text(prompt, encoding="utf-8")
        first = self.saved(self.cli("指示 file.txt"), self.cwd)
        second = self.saved(self.cli("指示 file.txt"), self.cwd)
        self.assertNotEqual(first, second)
        self.assertEqual(first.read_bytes(), PNG)
        self.assertEqual(len(self.api.calls), 2)
        for endpoint, content_type, body in self.api.calls:
            self.assertEqual(endpoint, "/v1/images/generations")
            self.assertIn("application/json", content_type)
            data = json.loads(body)
            self.assertEqual(data["prompt"], prompt)
            self.assertEqual(data["model"], "gpt-image-2.6-sunburst")
            self.assertNotIn("quality", data)
            self.assertNotIn("size", data)
            for field in ("complexity", "background", "moderation"):
                self.assertNotIn(field, data)

    def test_generate_passes_extra_options(self):
        result = self.cli("-", "--complexity", "high", "--background", "transparent",
                          "--moderation", "low")
        self.saved(result, self.cwd)
        [(endpoint, _, body)] = self.api.calls
        self.assertEqual(endpoint, "/v1/images/generations")
        data = json.loads(body)
        self.assertEqual([data[key] for key in ("complexity", "background", "moderation")],
                         ["high", "transparent", "low"])

    def test_edit_stdin_ordered_references_and_options(self):
        for name in ["first.png", "second.png"]:
            (self.cwd / name).write_bytes(PNG)
        out = self.cwd / "新 图 🌸"  # Legacy redirected stdout still has to return a UTF-8 path.
        # Deliberately unlisted values: the provider, not a local enum, decides validity.
        options = ("gpt-image-future-test", "1792x1280", "future-quality")
        result = self.cli("-", "second.png", "first.png", "--model", options[0],
                          "--size", options[1], "--quality", options[2], "--output-dir", str(out),
                          "--complexity", "medium", "--background", "opaque", "--moderation", "auto")
        self.saved(result, out)
        [(endpoint, ctype, body)] = self.api.calls
        self.assertEqual(endpoint, "/v1/images/edits")
        msg = BytesParser(policy=policy.default).parsebytes(
            b"Content-Type: " + ctype.encode("ascii") + b"\r\n\r\n" + body)
        fields, images = {}, []
        for part in msg.iter_parts():
            key = part.get_param("name", header="Content-Disposition")
            payload = part.get_payload(decode=True)
            if part.get_filename() is None:
                fields[key] = payload.decode()
            else:
                images.append((key, part.get_filename(), payload))
        self.assertEqual(images, [("image[]", "second.png", PNG), ("image[]", "first.png", PNG)])
        self.assertEqual([fields[k] for k in ("prompt", "model", "size", "quality")],
                         ["雲を描く", *options])
        self.assertEqual([fields[key] for key in ("complexity", "background", "moderation")],
                         ["medium", "opaque", "auto"])

    def test_named_output_is_png_and_keeps_existing_files(self):
        out = self.cwd / "renders"
        first = self.saved(self.cli("-", "--output-dir", str(out), "--name", "封面"), out)
        self.assertEqual(first.name, "封面.png")
        first.write_bytes(b"existing")
        second = self.saved(self.cli("-", "--output-dir", str(out), "--name", "封面.PNG"), out)
        self.assertEqual(second.name, "封面-2.png")
        self.assertEqual(first.read_bytes(), b"existing")
        self.assertEqual(len(self.api.calls), 2)

    def test_invalid_names_fail_before_the_request(self):
        for name in ("", ".", "..", ".png", "../escape", r"folder\escape", "NUL", "bad:name"):
            with self.subTest(name=name):
                result = self.cli("-", "--name", name)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (1, "NO_IMAGE\n", ""))
        self.assertEqual(self.api.calls, [])

    def test_local_failure_is_quiet_and_makes_no_request(self):
        result = self.cli("missing.txt")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (1, "NO_IMAGE\n", ""))
        self.assertEqual(self.api.calls, [])

    def test_remote_failures_are_quiet_and_not_retried(self):
        for status, body in [(500, {"error": {"message": "internal diagnostic"}}),
                             (None, None), (200, {"data": [{"b64_json": "%%%"}]}),
                             (200, {"data": [{"b64_json": base64.b64encode(PNG[:-5]).decode()}]})]:
            with self.subTest(status=status):
                self.api.calls.clear()
                self.api.reply = (status, body)
                result = self.cli("-")
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (1, "NO_IMAGE\n", ""))
                self.assertEqual(len(self.api.calls), 1)
                self.assertEqual(list(self.cwd.iterdir()), [])

    def test_quota_errors_add_only_a_stable_stderr_marker(self):
        cases = (
            {"code": "insufficient_quota"},
            {"code": "billing_hard_limit_reached"},
            {"code": "credit_balance_exhausted"},
            {"code": "organization_usage_limit_exceeded"},
            {"code": "organization_spend_limit_exceeded"},
            {"code": "project_spend_limit_exceeded"},
            {"code": "api_key_spend_limit_exceeded"},
            {"type": "insufficient_quota"},
        )
        for fields in cases:
            with self.subTest(fields=fields):
                self.api.calls.clear()
                self.api.reply = (429, {"error": {"message": "private API diagnostic", **fields}})
                result = self.cli("-")
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (1, "NO_IMAGE\n", "QUOTA_EXHAUSTED\n"))
                self.assertEqual([call[0] for call in self.api.calls], ["/v1/images/generations"])
                self.assertEqual(list(self.cwd.iterdir()), [])

    def test_edit_quota_error_preserves_reference_and_does_not_retry(self):
        reference = self.cwd / "reference.png"
        reference.write_bytes(PNG)
        self.api.reply = (400, {"error": {"code": "billing_hard_limit_reached"}})
        result = self.cli("-", reference.name)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, "NO_IMAGE\n", "QUOTA_EXHAUSTED\n"))
        self.assertEqual([call[0] for call in self.api.calls], ["/v1/images/edits"])
        self.assertEqual(list(self.cwd.iterdir()), [reference])
        self.assertEqual(reference.read_bytes(), PNG)

    def test_rate_limit_and_unclassified_429_are_not_quota_errors(self):
        for fields in ({"code": "rate_limit_exceeded", "type": "insufficient_quota"},
                       {"code": "slow_down", "type": "rate_limit_error"}, {},
                       {"code": "not_a_documented_code"}):
            with self.subTest(fields=fields):
                self.api.calls.clear()
                self.api.reply = (429, {"error": {"message": "insufficient_quota", **fields}})
                result = self.cli("-")
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (1, "NO_IMAGE\n", ""))
                self.assertEqual(len(self.api.calls), 1)
                self.assertEqual(list(self.cwd.iterdir()), [])
