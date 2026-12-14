"""Read a JSON Web Token (JWT) and point out common weaknesses.

A JWT is signed, not encrypted: anyone who holds it can read its contents.

    python3 jwt_checker.py --demo
    python3 jwt_checker.py < token.txt

The token is read from standard input so it doesn't end up in shell history.
This script doesn't prove a token is valid. In an application, use a maintained
library such as PyJWT and fix the allowed algorithms in your code.
"""
import argparse
import base64
import hashlib
import hmac
import json
import sys
import time

HASHES = {"HS256": hashlib.sha256, "HS384": hashlib.sha384, "HS512": hashlib.sha512}
COMMON_SECRETS = ("secret", "password", "changeme", "jwt_secret", "your-256-bit-secret", "supersecret", "123456", "key", "admin", "test")
SENSITIVE = ("password", "passwd", "ssn", "credit_card", "card_number", "secret")
DAY = 24 * 60 * 60


def b64decode(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def b64encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def sign(header, payload, secret):
    """Build an HMAC-signed token. Used by the demo and the tests."""
    body = ".".join(b64encode(json.dumps(part).encode()) for part in (header, payload))
    signature = hmac.new(secret.encode(), body.encode(), HASHES[header["alg"]]).digest()
    return f"{body}.{b64encode(signature)}"


def decode(token):
    parts = token.strip().split(".")
    if len(parts) != 3:
        raise ValueError("a signed JWT has three parts separated by dots")
    header, payload = json.loads(b64decode(parts[0])), json.loads(b64decode(parts[1]))
    if not isinstance(header, dict) or not isinstance(payload, dict):
        raise ValueError("header and payload must be JSON objects")
    return header, payload, b64decode(parts[2])


def check(token, now=None, wordlist=COMMON_SECRETS):
    """Return a list of weaknesses found in the token."""
    now = time.time() if now is None else now
    header, payload, signature = decode(token)
    issues = []

    algorithm = str(header.get("alg", "none"))
    if algorithm.lower() == "none":
        issues.append("CRITICAL: no signature (alg is 'none'), so anyone can forge this token")
    if algorithm in HASHES:
        body = token.strip().rsplit(".", 1)[0].encode()
        for secret in wordlist:
            guess = hmac.new(secret.encode(), body, HASHES[algorithm]).digest()
            if hmac.compare_digest(guess, signature):
                issues.append(f"CRITICAL: signed with a common secret ({secret!r}), so anyone can forge tokens")
                break
    for name in ("jku", "x5u", "jwk"):
        if name in header:
            issues.append(f"HIGH: header has '{name}'; a server that trusts it may accept an attacker's key")

    expires, issued = payload.get("exp"), payload.get("iat")
    if not isinstance(expires, (int, float)):
        issues.append("HIGH: no expiry time (exp), so a stolen token works until the key changes")
    elif expires < now:
        issues.append("INFO: expired, so a server should reject it")
    elif expires - (issued if isinstance(issued, (int, float)) else now) > DAY:
        issues.append("MEDIUM: valid for more than a day, which gives a thief a long time to use it")
    if "aud" not in payload:
        issues.append("LOW: no audience (aud), so another service may accept it by mistake")
    for name in payload:
        if any(word in name.lower() for word in SENSITIVE):
            issues.append(f"HIGH: claim '{name}' looks sensitive, and anyone holding the token can read it")
    return issues


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check a JWT for common weaknesses.")
    parser.add_argument("--demo", action="store_true", help="check a deliberately weak token")
    args = parser.parse_args(argv)

    if args.demo:
        token = sign({"alg": "HS256", "typ": "JWT"}, {"sub": "1001", "role": "admin"}, "secret")
        print(f"Demo token: {token}\n")
    else:
        if sys.stdin.isatty():
            print("Paste the token, then press Enter:")
        token = sys.stdin.readline()

    try:
        header, payload, _ = decode(token)
        issues = check(token)
    except ValueError as error:
        print(f"Not a readable JWT: {error}", file=sys.stderr)
        return 2
    print("Header: ", json.dumps(header))
    print("Payload:", json.dumps(payload))
    print("\n".join(issues) or "No common weaknesses found.")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
