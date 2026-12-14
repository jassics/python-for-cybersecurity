"""Pull indicators of compromise (IOCs) out of a threat report or email.

Understands "defanged" text such as hxxp://bad[.]example and prints results
defanged, so nobody clicks a malicious link by accident.

    python3 ioc_extractor.py sample_data/threat_report.txt
"""
import argparse
import ipaddress
import re
import sys

PATTERNS = {
    "url": re.compile(r"\bhttps?://[^\s<>\"')\]]+", re.I),
    "email": re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"),
    "ipv4": re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.]*\d)"),
    "domain": re.compile(r"\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}\b", re.I),
    "sha256": re.compile(r"\b[a-f0-9]{64}\b", re.I),
    "sha1": re.compile(r"\b[a-f0-9]{40}\b", re.I),
    "md5": re.compile(r"\b[a-f0-9]{32}\b", re.I),
    "cve": re.compile(r"\bCVE-\d{4}-\d{4,}\b", re.I),
}
# File names look like domains, so "invoice.exe" must not be reported as one.
FILE_ENDINGS = {"exe", "dll", "doc", "docx", "xls", "xlsx", "pdf", "js", "ps1", "bat", "txt", "php", "html", "jar", "png", "jpg"}


def refang(text):
    """Turn hxxp://bad[.]example back into a normal address."""
    text = re.sub(r"\bhxxp", "http", text, flags=re.I)
    text = re.sub(r"\[\.\]|\(\.\)|\[dot\]", ".", text, flags=re.I)
    return text.replace("[:]", ":").replace("[@]", "@")


def defang(text):
    return re.sub(r"^http", "hxxp", text, flags=re.I).replace(".", "[.]")


def valid_ip(text):
    try:
        ipaddress.IPv4Address(text)
        return True
    except ValueError:
        return False


def extract(text):
    """Return {kind: sorted unique values}."""
    text = refang(text)
    found = {kind: set(pattern.findall(text)) for kind, pattern in PATTERNS.items()}
    found["url"] = {url.rstrip(".,;:") for url in found["url"]}
    found["ipv4"] = {ip for ip in found["ipv4"] if valid_ip(ip)}
    found["domain"] = {name.lower() for name in found["domain"] if name.rsplit(".", 1)[1].lower() not in FILE_ENDINGS}
    found["cve"] = {cve.upper() for cve in found["cve"]}
    return {kind: sorted(values) for kind, values in found.items() if values}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Extract indicators of compromise from text.")
    parser.add_argument("file")
    args = parser.parse_args(argv)
    with open(args.file, encoding="utf-8", errors="replace") as handle:
        results = extract(handle.read())

    for kind, values in results.items():
        print(f"{kind} ({len(values)})")
        for value in values:
            print("  " + (defang(value) if kind in ("url", "email", "ipv4", "domain") else value))
    if not results:
        print("No indicators found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
