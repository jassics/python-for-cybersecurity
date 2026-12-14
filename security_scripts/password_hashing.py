"""Store and verify passwords safely with scrypt.

    python3 password_hashing.py

Why not SHA-256? It is built to be fast, so an attacker with a stolen database
can try billions of guesses a second. scrypt is slow and uses a lot of memory on purpose.
"""
import base64
import hashlib
import hmac
import os
import time

# OWASP's recommended scrypt settings. Raise N as hardware gets faster.
N, R, P = 2**17, 8, 1


def _scrypt(password, salt, n, r, p):
    return hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, maxmem=256 * n * r, dklen=32)


def hash_password(password):
    """Return one string holding the settings, the salt and the hash."""
    salt = os.urandom(16)  # unique per user, so equal passwords get different hashes
    digest = _scrypt(password, salt, N, R, P)
    return f"scrypt${N}${R}${P}${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def verify_password(password, stored):
    _, n, r, p, salt, expected = stored.split("$")
    digest = _scrypt(password, base64.b64decode(salt), int(n), int(r), int(p))
    # compare_digest takes the same time wherever the first difference is.
    return hmac.compare_digest(digest, base64.b64decode(expected))


def main():
    if not hasattr(hashlib, "scrypt"):
        # Apple's built-in Python is missing it; python.org and Homebrew builds have it.
        raise SystemExit("This Python has no scrypt. Install Python from python.org and try again.")
    password = "correct horse battery staple"
    start = time.perf_counter()
    stored = hash_password(password)
    slow = time.perf_counter() - start
    start = time.perf_counter()
    hashlib.sha256(password.encode()).digest()
    fast = time.perf_counter() - start

    print(f"Stored value:   {stored}")
    print(f"Right password: {verify_password(password, stored)}")
    print(f"Wrong password: {verify_password('letmein', stored)}")
    print(f"Same password, new hash: {hash_password(password) != stored}")
    print(f"scrypt took {slow * 1000:.0f} ms, SHA-256 took {fast * 1000:.4f} ms. Slow is the point.")


if __name__ == "__main__":
    main()
