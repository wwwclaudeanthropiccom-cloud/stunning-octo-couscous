"""Offline tests for the Atlas defensive security posture auditor."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import socket
import tempfile
import threading
import unittest
from unittest.mock import patch

from atlas.security_audit import (
    Finding, ScanResult, audit_http, main, normalize_url, parse_ports,
    require_authorization, scan_tcp_ports, write_reports,
)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(404 if self.path.startswith("/missing") else 200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Set-Cookie", "sessionid=DO_NOT_LEAK; Path=/")
        self.send_header("X-Debug-Token", "DO_NOT_PERSIST_HEADER")
        self.end_headers()
        self.wfile.write(b"local test response")
    def log_message(self, *_args): pass

class SecurityAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_url_validation(self):
        self.assertEqual(normalize_url("localhost:8080"), "https://localhost:8080/")
        with self.assertRaises(ValueError): normalize_url("https://user:secret@example.test/")
        with self.assertRaises(ValueError): normalize_url("ftp://example.test/")

    def test_port_parser_limits(self):
        self.assertEqual(parse_ports("80,443,80,8000-8002"), [80,443,8000,8001,8002])
        for value in ("0", "bad", "1-999999999"):
            with self.assertRaises(ValueError): parse_ports(value)

    def test_remote_requires_explicit_grant(self):
        with patch("atlas.security_audit.is_loopback_target", return_value=False):
            with self.assertRaises(PermissionError): require_authorization("external.invalid")
            self.assertEqual(require_authorization("external.invalid", authorized=True),
                             "user-asserted-authorized-remote")

    def test_http_audit_redacts_cookie_values_and_arbitrary_headers(self):
        url=f"http://127.0.0.1:{self.port}/private?token=DO_NOT_PERSIST_QUERY"
        meta, findings = audit_http(url)
        self.assertEqual(meta["status"], 200)
        self.assertEqual(meta["method"], "GET")
        self.assertTrue(any(x.finding_id == "CSP-MISSING" for x in findings))
        self.assertEqual(meta["cookies"][0]["name"], "sessionid")
        serialized=json.dumps(meta)
        self.assertNotIn("DO_NOT_LEAK", serialized)
        self.assertNotIn("DO_NOT_PERSIST_HEADER", serialized)
        self.assertNotIn("DO_NOT_PERSIST_QUERY", serialized)

    def test_http_error_status_is_still_audited(self):
        meta, findings = audit_http(f"http://127.0.0.1:{self.port}/missing")
        self.assertEqual(meta["status"], 404)
        self.assertTrue(any(x.finding_id == "CSP-MISSING" for x in findings))

    def test_http_api_blocks_remote_without_grant(self):
        with patch("atlas.security_audit.is_loopback_target", return_value=False):
            with self.assertRaises(PermissionError): audit_http("https://external.invalid/")

    def test_tcp_connect_scan_local_only(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0)); listener.listen(1)
            port=listener.getsockname()[1]
            rows=scan_tcp_ports("127.0.0.1", [port], timeout=.2, workers=1)
        self.assertEqual(rows[0]["port"], port)
        self.assertEqual(rows[0]["state"], "open")

    def test_report_generation(self):
        report=ScanResult("1.0","test","http://127.0.0.1/","start","finish","loopback-only")
        report.findings.append(Finding("TEST",report.target,"Test finding","INFO","Description","Fix"))
        with tempfile.TemporaryDirectory() as directory:
            jp,mp=write_reports(report,Path(directory)/"nested")
            self.assertEqual(json.loads(jp.read_text())["summary"]["finding_count"],1)
            self.assertIn("Atlas Defensive Security",mp.read_text())

    def test_cli_blocks_remote_without_acknowledgement(self):
        with patch("atlas.security_audit.is_loopback_target", return_value=False):
            self.assertEqual(main(["--url","https://external.invalid","--no-http","--no-ports"]),2)

if __name__ == "__main__": unittest.main()
