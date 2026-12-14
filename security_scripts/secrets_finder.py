"""Find passwords, API keys and private keys left in source code.

Matches are masked, so the report itself doesn't leak the secret.

    python3 secrets_finder.py sample_data/leaky_config.txt
    python3 secrets_finder.py /path/to/project

For real projects, also scan git history with Gitleaks or TruffleHog: a secret
removed in a later commit is still exposed and must be replaced.
"""
import argparse
import math
import os
import re
import sys
from collections import Counter

PATTERNS = {
    "AWS access key": re.compile(r"\b((?:AKIA|ASIA)[0-9A-Z]{16})\b"),
    "GitHub token": re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{36,})\b"),
    "Google API key": re.compile(r"\b(AIza[0-9A-Za-z_-]{35})"),
    "Slack token": re.compile(r"\b(xox[abprs]-[0-9A-Za-z-]{10,})"),
    "Private key": re.compile(r"(-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----)"),
}
ASSIGNMENT = re.compile(
    r"""(?:password|passwd|secret|api_?key|access_?key|token)["']?\s*[:=]\s*["']([^"'\s]{8,})["']""", re.I
)
PLACEHOLDER = re.compile(r"change_?me|your[_-]|example|placeholder|xxxx|\$\{|\{\{|<.*>", re.I)
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}
MAX_BYTES = 1_000_000


def entropy(text):
    """Bits of randomness per character. Random keys score higher than words."""
    counts = Counter(text)
    return -sum(n / len(text) * math.log2(n / len(text)) for n in counts.values())


def mask(secret):
    return secret[:4] + "*" * 8


def scan_text(text):
    """Yield (line number, kind, masked value)."""
    for number, line in enumerate(text.splitlines(), 1):
        known = False
        for kind, pattern in PATTERNS.items():
            for match in pattern.finditer(line):
                known = True
                yield number, kind, match[1] if kind == "Private key" else mask(match[1])
        if known:
            continue
        for match in ASSIGNMENT.finditer(line):
            value = match[1]
            if not PLACEHOLDER.search(value) and entropy(value) >= 2.5:
                yield number, "Hardcoded credential", mask(value)


def files_under(path):
    if os.path.isfile(path):
        yield path
        return
    for folder, subfolders, names in os.walk(path):
        subfolders[:] = [name for name in subfolders if name not in SKIP_DIRS]
        for name in names:
            yield os.path.join(folder, name)


def scan_path(path):
    for filename in files_under(path):
        try:
            if os.path.getsize(filename) > MAX_BYTES:
                continue
            with open(filename, "rb") as handle:
                data = handle.read()
        except OSError as error:
            print(f"Skipped {filename}: {error}", file=sys.stderr)
            continue
        if b"\0" in data:  # binary file
            continue
        for number, kind, value in scan_text(data.decode("utf-8", errors="replace")):
            yield filename, number, kind, value


def main(argv=None):
    parser = argparse.ArgumentParser(description="Find secrets left in source code.")
    parser.add_argument("path", help="file or folder to scan")
    args = parser.parse_args(argv)
    if not os.path.exists(args.path):
        parser.error(f"no such file or folder: {args.path}")

    count = 0
    for filename, number, kind, value in scan_path(args.path):
        count += 1
        print(f"{filename}:{number}: {kind}: {value}")
    print(f"{count} possible secrets found.")
    return 1 if count else 0


if __name__ == "__main__":
    sys.exit(main())
