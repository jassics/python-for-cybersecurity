"""Check whether a password appears in known data breaches.

Uses the free Pwned Passwords service. Only the first 5 characters of the
password's SHA-1 hash are sent, so the service never sees the password.

    python3 password_breach_check.py
"""
import getpass
import hashlib
import sys
import urllib.request

API = "https://api.pwnedpasswords.com/range/"


def split_hash(password):
    # SHA-1 is only the service's lookup format. Never store passwords with it.
    digest = hashlib.sha1(password.encode(), usedforsecurity=False).hexdigest().upper()
    return digest[:5], digest[5:]


def count_in(response, suffix):
    """Find our hash suffix in lines such as '0018A45C4D1DEF81644B54AB7F969B88D65:21'."""
    for line in response.splitlines():
        candidate, _, count = line.partition(":")
        if candidate.strip().upper() == suffix:
            return int(count)
    return 0


def breach_count(password):
    prefix, suffix = split_hash(password)
    # Padding makes every reply a similar size, so its length reveals nothing.
    request = urllib.request.Request(
        API + prefix, headers={"User-Agent": "python-for-cybersecurity-example", "Add-Padding": "true"}
    )
    with urllib.request.urlopen(request, timeout=10) as reply:
        return count_in(reply.read().decode(), suffix)


def main():
    password = getpass.getpass("Password to check (not shown): ")
    if not password:
        print("Nothing entered.")
        return 2
    try:
        count = breach_count(password)
    except OSError as error:
        print(f"Could not reach the service: {error}", file=sys.stderr)
        return 2
    if count:
        print(f"Found in breaches {count:,} times. Don't use this password anywhere.")
        return 1
    print("Not found in known breaches. That doesn't make it strong: length still matters.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
