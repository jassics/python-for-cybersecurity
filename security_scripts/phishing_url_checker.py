"""Explain what looks suspicious about a link, without opening it.

    python3 phishing_url_checker.py "http://paypal.com.account-check.example/login"

These are warning signs, not proof. A clean result doesn't mean a link is safe.
"""
import argparse
import ipaddress
import sys
from urllib.parse import urlsplit

# The real domains for names that are often impersonated. Add your own company.
BRANDS = {
    "paypal": ("paypal.com",),
    "google": ("google.com", "google.co.in", "google.co.uk"),
    "microsoft": ("microsoft.com", "microsoftonline.com"),
    "amazon": ("amazon.com", "amazon.in", "amazon.co.uk"),
    "apple": ("apple.com",),
}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "ow.ly"}
LURES = ("login", "verify", "account", "secure", "update", "password", "invoice")


def belongs_to(host, domain):
    # The dot matters: "evilpaypal.com" ends with "paypal.com" but isn't PayPal.
    return host == domain or host.endswith("." + domain)


def is_ip(host):
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def check(url):
    """Return a list of warning signs."""
    parts = urlsplit(url if "://" in url else "http://" + url)
    host = (parts.hostname or "").rstrip(".").lower()
    if not host:
        raise ValueError("no host name in this link")
    signs = []
    official = any(belongs_to(host, d) for domains in BRANDS.values() for d in domains)

    if parts.scheme != "https":
        signs.append("doesn't use HTTPS")
    if parts.username is not None:
        signs.append(f"has text before an @ sign; the real destination is {host}")
    if is_ip(host):
        signs.append("uses an IP address instead of a name")
    if not host.isascii() or any(label.startswith("xn--") for label in host.split(".")):
        signs.append("uses international characters, which can imitate other letters")
    if host in SHORTENERS:
        signs.append("is a shortened link that hides its destination")
    if not official:
        for brand, domains in BRANDS.items():
            if brand in host:
                signs.append(f"mentions {brand} but isn't on {domains[0]}")
        if not is_ip(host) and host.count(".") >= 4:
            signs.append("has an unusually long chain of subdomains")
        lures = [word for word in LURES if word in (host + parts.path).lower()]
        if lures:
            signs.append(f"uses words common in phishing: {', '.join(lures)}")
    return signs


def main(argv=None):
    parser = argparse.ArgumentParser(description="Explain what looks suspicious about a link.")
    parser.add_argument("url")
    args = parser.parse_args(argv)
    try:
        signs = check(args.url)
    except ValueError as error:
        print(f"Can't read that link: {error}", file=sys.stderr)
        return 2
    if not signs:
        print("No warning signs found. That doesn't prove the link is safe.")
        return 0
    print("This link:")
    for sign in signs:
        print(f"  - {sign}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
