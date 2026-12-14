"""Run from the repository root:  python3 -m unittest discover security_scripts/tests"""
import contextlib
import hashlib
import io
import os
import pickle
import socket
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
sys.path.insert(0, SCRIPTS)

import file_integrity_monitor
import ioc_extractor
import jwt_checker
import password_breach_check
import password_hashing
import phishing_url_checker
import pickle_scanner
import port_scanner
import python_code_auditor
import secrets_finder
import sql_injection_demo
import ssh_bruteforce_detector
import tls_checker
import web_log_analyzer


def sample(name):
    with open(os.path.join(SCRIPTS, "sample_data", name), encoding="utf-8") as handle:
        return handle.read()


def quiet(function, *args):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return function(*args)


class SshTests(unittest.TestCase):
    def test_flags_attacker_and_successful_login_only(self):
        alerts = ssh_bruteforce_detector.analyze(sample("auth.log").splitlines())
        self.assertEqual(list(alerts), ["203.0.113.50"])
        self.assertEqual(alerts["203.0.113.50"]["failures"], 6)
        self.assertEqual(alerts["203.0.113.50"]["got_in_as"], {"deploy"})

    def test_slow_failures_are_not_flagged(self):
        lines = [f"2026-12-14T{hour:02}:00:00.1+00:00 h sshd[1]: Failed password for a from 203.0.113.9 port 1 ssh2" for hour in range(8)]
        self.assertEqual(ssh_bruteforce_detector.analyze(lines), {})
        self.assertIn("203.0.113.9", ssh_bruteforce_detector.analyze(lines, threshold=3, minutes=300))

    def test_username_cannot_fake_another_address(self):
        line = "Dec 14 09:15:01 h sshd[1]: Failed password for invalid user x from 198.51.100.1 port 9 from 203.0.113.9 port 1 ssh2"
        self.assertEqual(list(ssh_bruteforce_detector.analyze([line], threshold=1)), ["203.0.113.9"])


class WebLogTests(unittest.TestCase):
    def test_finds_attacks_and_ignores_normal_traffic(self):
        hits = web_log_analyzer.analyze(sample("access.log").splitlines())
        self.assertEqual(set(hits), {"203.0.113.50", "203.0.113.77", "203.0.113.90"})
        self.assertIn("Path traversal", hits["203.0.113.77"][0][0])  # double encoded

    def test_quote_in_path_does_not_hide_request(self):
        line = '203.0.113.9 - - [14/Dec/2026:10:00:00 +0000] "GET /?q="<script> HTTP/1.1" 200 1 "-" "x"'
        self.assertIn("203.0.113.9", web_log_analyzer.analyze([line]))


class SecretsTests(unittest.TestCase):
    def test_sample(self):
        found = list(secrets_finder.scan_text(sample("leaky_config.txt")))
        self.assertEqual([(line, kind) for line, kind, _ in found], [(2, "AWS access key"), (3, "Hardcoded credential")])

    def test_output_is_masked(self):
        token = "ghp_" + "a1B2" * 9  # built here so no token-shaped text is in the repository
        (_, kind, shown), = secrets_finder.scan_text(f'token = "{token}"')
        self.assertEqual(kind, "GitHub token")
        self.assertNotIn(token, shown)

    def test_json_style_key(self):
        self.assertEqual(len(list(secrets_finder.scan_text('{"password": "k9-Fj2!pQz7"}'))), 1)


class JwtTests(unittest.TestCase):
    now = 1_800_000_000

    def check(self, payload, secret="a-long-random-value-71c9", **header):
        token = jwt_checker.sign({"alg": "HS256", **header}, payload, secret)
        return " ".join(jwt_checker.check(token, now=self.now))

    def test_good_token(self):
        self.assertEqual(self.check({"aud": "shop", "iat": self.now, "exp": self.now + 900}), "")

    def test_weaknesses(self):
        self.assertIn("common secret", self.check({}, secret="secret"))
        self.assertIn("no expiry", self.check({}))
        self.assertIn("expired", self.check({"exp": self.now - 1}))
        self.assertIn("more than a day", self.check({"exp": self.now + 10 * 86400}))
        self.assertIn("'password'", self.check({"password": "x"}))
        self.assertIn("jku", self.check({}, jku="https://example.com"))

    def test_unsigned_token(self):
        part = jwt_checker.b64encode
        token = part(b'{"alg": "None"}') + "." + part(b"{}") + "."
        self.assertIn("anyone can forge", " ".join(jwt_checker.check(token)))

    def test_garbage_is_an_error_not_a_crash(self):
        for text in ("", "a.b", "a.b.c", "!!.??.##", "W10.W10.W10"):
            with self.assertRaises(ValueError):
                jwt_checker.decode(text)


class TlsTests(unittest.TestCase):
    def test_days_left(self):
        expiry = "Jan 11 00:00:00 2030 GMT"
        now = tls_checker.ssl.cert_time_to_seconds("Jan  1 00:00:00 2030 GMT")
        self.assertEqual(tls_checker.days_left(expiry, now), 10)
        self.assertLess(tls_checker.days_left(expiry, now + 11 * 86400), 0)


class IntegrityTests(unittest.TestCase):
    def test_detects_every_kind_of_change(self):
        with tempfile.TemporaryDirectory() as folder:
            def write(name, text):
                with open(os.path.join(folder, name), "w") as handle:
                    handle.write(text)

            for name in ("same", "edited", "removed"):
                write(name, name)
            baseline = os.path.join(folder, "baseline.json")
            self.assertEqual(quiet(file_integrity_monitor.main, ["baseline", folder, baseline]), 0)
            self.assertEqual(quiet(file_integrity_monitor.main, ["check", folder, baseline]), 0)
            before = file_integrity_monitor.snapshot(folder, ignore=baseline)
            write("edited", "new text")
            write("new", "new")
            os.remove(os.path.join(folder, "removed"))
            after = file_integrity_monitor.snapshot(folder, ignore=baseline)
            self.assertEqual(
                file_integrity_monitor.compare(before, after),
                {"added": ["new"], "deleted": ["removed"], "changed": ["edited"]},
            )
            self.assertEqual(quiet(file_integrity_monitor.main, ["check", folder, baseline]), 1)


class PasswordTests(unittest.TestCase):
    def test_breach_lookup_sends_only_a_prefix(self):
        prefix, suffix = password_breach_check.split_hash("password")
        self.assertEqual(prefix, "5BAA6")
        self.assertEqual(password_breach_check.count_in(f"{'0' * 35}:4\r\n{suffix}:21\r\n", suffix), 21)
        self.assertEqual(password_breach_check.count_in(f"{'0' * 35}:4", suffix), 0)

    @unittest.skipUnless(hasattr(hashlib, "scrypt"), "this Python has no scrypt")
    def test_hash_and_verify(self):
        stored = password_hashing.hash_password("correct horse")
        self.assertTrue(password_hashing.verify_password("correct horse", stored))
        self.assertFalse(password_hashing.verify_password("wrong", stored))


class IocTests(unittest.TestCase):
    def test_sample(self):
        found = ioc_extractor.extract(sample("threat_report.txt"))
        self.assertEqual(found["ipv4"], ["198.51.100.23", "203.0.113.50"])
        self.assertEqual(found["domain"], ["invoices-portal.example"])
        self.assertEqual(found["url"], ["https://invoices-portal.example/view/invoice.pdf"])
        self.assertEqual(found["email"], ["billing@invoices-portal.example"])
        self.assertEqual(found["cve"], ["CVE-2021-44228"])
        self.assertEqual(len(found["sha256"]), 1)
        self.assertNotIn("md5", found)

    def test_defang(self):
        self.assertEqual(ioc_extractor.defang("http://bad.example"), "hxxp://bad[.]example")


class PhishingTests(unittest.TestCase):
    def test_official_sites_are_clean(self):
        for url in ("https://www.paypal.com/login", "https://accounts.google.com/", "https://example.com/about"):
            self.assertEqual(phishing_url_checker.check(url), [], url)

    def test_suspicious_links(self):
        cases = {
            "https://paypal.com.account-check.example/": "isn't on paypal.com",
            "https://evilpaypal.com/": "isn't on paypal.com",
            "https://google.com@203.0.113.5/": "the real destination is 203.0.113.5",
            "http://example.com": "doesn't use HTTPS",
            "https://xn--pple-43d.example": "international characters",
            "https://bit.ly/abc": "hides its destination",
        }
        for url, expected in cases.items():
            self.assertIn(expected, " ".join(phishing_url_checker.check(url)), url)


class AuditorTests(unittest.TestCase):
    def test_sample(self):
        findings = python_code_auditor.audit(sample("vulnerable_app.py"))
        text = " ".join(message for _, message in findings)
        for expected in ("hardcoded secret", "SQL built", "os.system", "shell=True", "pickle.loads", "md5", "verify=False"):
            self.assertIn(expected, text)
        self.assertEqual(len(findings), 7)  # nothing extra, so no false alarms

    def test_safe_code(self):
        safe = "import yaml, hashlib\nyaml.load(f, Loader=yaml.SafeLoader)\nhashlib.md5(b'', usedforsecurity=False)\n"
        self.assertEqual(python_code_auditor.audit(safe), [])
        self.assertEqual(len(python_code_auditor.audit("import yaml\nyaml.load(f)")), 1)


class SqlTests(unittest.TestCase):
    def test_attack_works_then_fails(self):
        database, attack = sql_injection_demo.make_database(), "x' OR '1'='1"
        self.assertEqual(len(quiet(sql_injection_demo.notes_vulnerable, database, attack)), 3)
        self.assertEqual(quiet(sql_injection_demo.notes_safe, database, attack), [])
        self.assertEqual(len(quiet(sql_injection_demo.notes_safe, database, "asha")), 1)


class PickleTests(unittest.TestCase):
    def test_plain_data_is_clean_and_code_is_flagged(self):
        from collections import OrderedDict

        for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
            self.assertEqual(pickle_scanner.check(pickle.dumps({"a": [1, "x"]}, protocol)), [], protocol)
            self.assertEqual(pickle_scanner.check(pickle.dumps([OrderedDict(a=1), OrderedDict(b=2)], max(protocol, 2))), [], protocol)
            self.assertTrue(pickle_scanner.check(pickle.dumps(pickle_scanner.Demo(), protocol)), protocol)

    def test_hidden_and_broken_files_are_flagged(self):
        # Pushes os.system, then pushes and drops a safe-looking pair.
        hidden = (b"\x80\x04\x8c\x02os\x8c\x06system\x8c\x0bcollections\x8c\x0bOrderedDict00\x93.")
        self.assertTrue(pickle_scanner.check(hidden))
        self.assertTrue(pickle_scanner.check(b"not a pickle"))
        self.assertTrue(pickle_scanner.check(pickle.dumps({"a": 1})[:-1]))


class PortTests(unittest.TestCase):
    def test_finds_a_real_open_port(self):
        with socket.socket() as server:
            server.bind(("127.0.0.1", 0))
            server.listen()
            port = server.getsockname()[1]
            self.assertEqual(port_scanner.scan("127.0.0.1", [port]), [port])
        self.assertEqual(port_scanner.scan("127.0.0.1", [port]), [])

    def test_other_machines_need_permission(self):
        with self.assertRaises(SystemExit):
            quiet(port_scanner.main, ["203.0.113.5", "--ports", "80"])

    def test_port_list(self):
        self.assertEqual(port_scanner.parse_ports("22,80-82"), [22, 80, 81, 82])
        for bad in ("0", "70000", "x"):
            with self.assertRaises(ValueError):
                port_scanner.parse_ports(bad)


if __name__ == "__main__":
    unittest.main()
