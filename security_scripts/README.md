# Security scripts

Fourteen small scripts, each teaching one real security job. They need Python 3.9 or later and nothing else: no packages to install. All sample data is fake.

Start from this folder:

```bash
cd security_scripts
python3 sql_injection_demo.py
```

**Only scan or test systems you own or have written permission to test.**

## Suggested order

### 1. Understand the attack

| Script | What you learn | Try it |
| --- | --- | --- |
| `sql_injection_demo.py` | How SQL injection works, and why query parameters stop it | `python3 sql_injection_demo.py` |
| `password_hashing.py` | Why passwords need a slow hash, a salt and a safe comparison | `python3 password_hashing.py` |
| `jwt_checker.py` | What is inside a JWT and how weak ones get forged | `python3 jwt_checker.py --demo` |
| `pickle_scanner.py` | Why loading an untrusted machine learning model can run code | `python3 pickle_scanner.py --demo` |

### 2. Find problems in code

| Script | What you learn | Try it |
| --- | --- | --- |
| `secrets_finder.py` | Finding leaked keys with patterns and entropy | `python3 secrets_finder.py sample_data/leaky_config.txt` |
| `python_code_auditor.py` | How security scanners read code through its syntax tree | `python3 python_code_auditor.py sample_data/vulnerable_app.py` |

### 3. Detect and investigate

| Script | What you learn | Try it |
| --- | --- | --- |
| `ssh_bruteforce_detector.py` | Time windows, and spotting the guess that worked | `python3 ssh_bruteforce_detector.py sample_data/auth.log` |
| `web_log_analyzer.py` | Recognizing attacks in a web log, even when double encoded | `python3 web_log_analyzer.py sample_data/access.log` |
| `ioc_extractor.py` | Pulling addresses, domains and hashes out of a threat report | `python3 ioc_extractor.py sample_data/threat_report.txt` |
| `file_integrity_monitor.py` | Noticing changed files by comparing hashes | `python3 file_integrity_monitor.py baseline sample_data /tmp/baseline.json` |

### 4. Check systems and accounts

| Script | What you learn | Try it |
| --- | --- | --- |
| `tls_checker.py` | Certificates, expiry and TLS versions | `python3 tls_checker.py example.com` |
| `port_scanner.py` | TCP connections, threads and risky open ports | `python3 port_scanner.py` |
| `phishing_url_checker.py` | How misleading links are built | `python3 phishing_url_checker.py "http://paypal.com.account-check.example/login"` |
| `password_breach_check.py` | Checking a breach service without revealing your password | `python3 password_breach_check.py` |

`tls_checker.py` and `password_breach_check.py` use the internet. The others don't, unless you point the port scanner at another machine.

## Use them in automation

Checkers exit with `0` when nothing was found, `1` when there are findings and `2` when something went wrong. The demos, the port scanner and the IOC extractor exit with `0` when they finish.

## Run the tests

From the top folder of the repository:

```bash
python3 -m unittest discover security_scripts/tests
```

GitHub also runs them on every pull request.

## Exercises

1. Make `ssh_bruteforce_detector.py` catch one username tried from many addresses.
2. Add a new pattern to `secrets_finder.py`, with a test for it and one for a false alarm.
3. Add an `--output json` option to `web_log_analyzer.py`.
4. Teach `python_code_auditor.py` to report `random` used to create tokens.
5. Write a log line that `web_log_analyzer.py` misses, then fix the script.

## Know the limits

These scripts are for learning. They show how professional tools work but don't replace them. For real projects, look at Gitleaks (secrets), Bandit and Semgrep (code), Nmap (ports) and [weightguard](https://github.com/jassics/weightguard) (machine learning models).
