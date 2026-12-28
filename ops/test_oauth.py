"""Offline tests of local provisioning. Never touch this machine's trust store."""

import http.client
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

from cryptography import x509
from ops.issue_localhost import issue
from ops.oauth import credentials, save
from ops.serve_social import ORIGIN, Redirect


class LocalLogin(unittest.TestCase):
    def test_credentials_are_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            data = credentials("github", "example-client", "application-secret-sample")
            save(folder, data)
            with self.assertRaises(ValueError):
                save(folder, credentials("github", "another-client", "another-secret-value"))
            self.assertEqual((folder / "github_client_id").read_text(), "example-client")
            self.assertEqual(
                (folder / "github_client_secret").read_text(), "application-secret-sample"
            )
            for name in ("google", "microsoft", "github"):
                with self.assertRaises(ValueError):
                    credentials(name, "user@example.org", "not-an-app")
            with self.assertRaises(ValueError):
                credentials("microsoft", "example-client", "application-secret-sample")

    def test_local_certificate(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            issue(folder)
            leaf = x509.load_der_x509_certificate((folder / "localhost.cer").read_bytes())
            self.assertFalse(
                leaf.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
            )
            self.assertFalse(
                leaf.extensions.get_extension_for_class(x509.KeyUsage).value.key_cert_sign
            )
            names = leaf.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            self.assertEqual(names.get_values_for_type(x509.DNSName), ["localhost"])
            with self.assertRaises(ValueError):
                issue(folder)

    def test_http_redirect(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), Redirect) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for method, path, host, expected in [
                    ("GET", "/login?code=example", "localhost:8000", 302),
                    ("GET", "/api/v1/auth/oidc/google/callback", "localhost:8000", 421),
                    ("GET", "/login", "unknown.invalid", 400),
                    ("POST", "/login", "localhost:8000", 501),
                ]:
                    client = http.client.HTTPConnection(*server.server_address, timeout=3)
                    try:
                        client.request(method, path, headers={"Host": host})
                        response = client.getresponse()
                        self.assertEqual(response.status, expected)
                        self.assertEqual(
                            response.getheader("Location"),
                            ORIGIN + "/login" if expected == 302 else None,
                        )
                    finally:
                        client.close()
            finally:
                server.shutdown()
                thread.join()
