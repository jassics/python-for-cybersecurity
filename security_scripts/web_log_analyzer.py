"""Find attack attempts in an Apache or Nginx access log (combined format).

    python3 web_log_analyzer.py sample_data/access.log
"""
import argparse
import re
import sys
from collections import defaultdict
from urllib.parse import unquote_plus

LINE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[[^\]]+\] "(?P<method>[A-Z]+) (?P<path>.*?) HTTP/[\d.]+" '
    r'(?P<status>\d{3}) \S+(?: "[^"]*" "(?P<agent>[^"]*)")?'
)

ATTACKS = {
    "SQL injection": re.compile(r"union\s+(all\s+)?select|'\s*or\s+['\d]|sleep\s*\(|information_schema", re.I),
    "Path traversal": re.compile(r"\.\./|\.\.\\|/etc/passwd", re.I),
    "Cross-site scripting": re.compile(r"<script|javascript:|onerror\s*=", re.I),
    "Command injection": re.compile(r"[;|`]\s*(cat|id|whoami|wget|curl|nc)\b|\$\(", re.I),
    "Sensitive file probe": re.compile(r"/\.(env|git/|aws/)|wp-config\.php|\.(bak|sql)(\?|$)", re.I),
}
SCANNERS = re.compile(r"sqlmap|nikto|nuclei|gobuster|dirbuster|wpscan|masscan", re.I)


def decode(path):
    """Attackers often encode twice (%252e) to slip past simple filters."""
    return unquote_plus(unquote_plus(path))


def classify(path, agent=""):
    found = [name for name, pattern in ATTACKS.items() if pattern.search(decode(path))]
    if SCANNERS.search(agent or ""):
        found.append("Scanner user agent")
    return found


def analyze(lines):
    """Return {ip: [(attack names, method, path, status), ...]}."""
    hits = defaultdict(list)
    for line in lines:
        match = LINE.match(line)
        if match:
            names = classify(match["path"], match["agent"])
            if names:
                hits[match["ip"]].append((names, match["method"], match["path"], int(match["status"])))
    return dict(hits)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Find attack attempts in a web access log.")
    parser.add_argument("logfile")
    args = parser.parse_args(argv)

    with open(args.logfile, encoding="utf-8", errors="replace") as log:
        hits = analyze(log)

    if not hits:
        print("No known attack patterns found.")
        return 0
    for ip, requests in sorted(hits.items(), key=lambda item: -len(item[1])):
        print(f"{ip}: {len(requests)} suspicious requests")
        for names, method, path, status in requests:
            # A 2xx reply doesn't prove the attack worked, but check those first.
            note = "  <-- server accepted it, investigate" if 200 <= status < 300 else ""
            # repr() stops a crafted path from sending control codes to your terminal.
            print(f"  [{status}] {', '.join(names)}: {method} {path[:100]!r}{note}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
