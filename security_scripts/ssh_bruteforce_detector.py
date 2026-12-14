"""Find SSH password guessing in a Linux auth log.

Flags any address with many failed logins in a short time, and shows whether
one of those addresses later got in, which is the alert that matters most.

    python3 ssh_bruteforce_detector.py sample_data/auth.log
"""
import argparse
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta

# Matches both "Dec 14 09:15:01" and "2026-12-14T09:15:01.123+00:00" timestamps.
LINE = re.compile(
    r"^(?P<time>\w{3}\s+\d+ \d\d:\d\d:\d\d|\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)\S*\s.*sshd.*?: "
    r"(?P<result>Failed|Accepted) (?:password|publickey) for (?:invalid user )?"
    r"(?P<user>.*) from (?P<ip>\S+) port \d+"
)


def parse_time(text):
    if text[0].isdigit():
        return datetime.fromisoformat(text)
    # Traditional syslog has no year. A leap year is used so Feb 29 is valid.
    return datetime.strptime("2024 " + text, "%Y %b %d %H:%M:%S")


def analyze(lines, threshold=5, minutes=10):
    """Return {ip: {"failures", "users", "got_in_as"}} for suspicious addresses."""
    window = timedelta(minutes=minutes)
    recent = defaultdict(list)
    failures = defaultdict(int)
    users = defaultdict(set)
    alerts = {}

    for line in lines:
        match = LINE.search(line)
        if not match:
            continue
        ip, user, when = match["ip"], match["user"], parse_time(match["time"])
        if match["result"] == "Failed":
            failures[ip] += 1
            users[ip].add(user)
            recent[ip] = [t for t in recent[ip] if when - t <= window] + [when]
            if len(recent[ip]) >= threshold:
                alerts.setdefault(ip, {"got_in_as": set()})
        elif ip in alerts:
            alerts[ip]["got_in_as"].add(user)

    for ip, alert in alerts.items():
        alert.update(failures=failures[ip], users=users[ip])
    return alerts


def main(argv=None):
    parser = argparse.ArgumentParser(description="Find SSH password guessing in an auth log.")
    parser.add_argument("logfile")
    parser.add_argument("--threshold", type=int, default=5, help="failed logins that trigger an alert")
    parser.add_argument("--minutes", type=int, default=10, help="time window for the threshold")
    args = parser.parse_args(argv)

    with open(args.logfile, encoding="utf-8", errors="replace") as log:
        alerts = analyze(log, args.threshold, args.minutes)

    if not alerts:
        print("No password guessing found.")
        return 0
    for ip, alert in sorted(alerts.items(), key=lambda item: -item[1]["failures"]):
        print(f"{ip}: {alert['failures']} failed logins, {len(alert['users'])} usernames tried")
        if alert["got_in_as"]:
            print(f"  CRITICAL: later logged in as {', '.join(sorted(alert['got_in_as']))}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
