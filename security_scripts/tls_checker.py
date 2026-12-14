"""Check a website's TLS certificate and connection.

    python3 tls_checker.py example.com
"""
import argparse
import socket
import ssl
import sys
import time


def days_left(not_after, now=None):
    """Whole days until a certificate date such as 'Jun  1 12:00:00 2030 GMT'."""
    now = time.time() if now is None else now
    return int((ssl.cert_time_to_seconds(not_after) - now) // 86400)


def inspect(host, port=443, timeout=10):
    # The default context checks the certificate chain and the host name.
    # Never turn those checks off to "fix" an error: the error is the finding.
    context = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as connection:
        with context.wrap_socket(connection, server_hostname=host) as tls:
            certificate = tls.getpeercert()
            issuer = dict(item[0] for item in certificate["issuer"])
            return {
                "protocol": tls.version(),
                "cipher": tls.cipher()[0],
                "issuer": issuer.get("organizationName", issuer.get("commonName", "unknown")),
                "names": [value for kind, value in certificate.get("subjectAltName", ()) if kind == "DNS"],
                "days_left": days_left(certificate["notAfter"]),
            }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check a website's TLS certificate.")
    parser.add_argument("host", help="for example: example.com")
    parser.add_argument("--port", type=int, default=443)
    parser.add_argument("--warn-days", type=int, default=21, help="warn when fewer days than this remain")
    args = parser.parse_args(argv)

    try:
        result = inspect(args.host, args.port)
    except ssl.SSLCertVerificationError as error:
        print(f"FAIL: certificate not trusted: {error.verify_message}")
        return 1
    except (OSError, ssl.SSLError) as error:
        print(f"Could not connect to {args.host}:{args.port}: {error}", file=sys.stderr)
        return 2

    print(f"Protocol: {result['protocol']} ({result['cipher']})")
    print(f"Issuer:   {result['issuer']}")
    print(f"Names:    {', '.join(result['names'][:5])}")
    print(f"Expires:  in {result['days_left']} days")
    if result["days_left"] < args.warn_days:
        print("WARN: renew this certificate soon")
        return 1
    print("OK: certificate is trusted and current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
