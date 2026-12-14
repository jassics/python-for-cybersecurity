"""Find open TCP ports on your own machine or a system you may test.

    python3 port_scanner.py
    python3 port_scanner.py 192.168.1.10 --ports 1-1024 --i-have-permission

Scanning systems without permission is illegal in many countries.
"""
import argparse
import ipaddress
import socket
import sys
from concurrent.futures import ThreadPoolExecutor

COMMON = "21,22,23,25,53,80,110,143,443,445,1433,3000,3306,3389,5432,5900,6379,8000,8080,8443,9200,27017"
RISKY = {
    21: "FTP sends passwords unencrypted",
    23: "Telnet sends passwords unencrypted",
    445: "file sharing shouldn't be reachable from the internet",
    3389: "remote desktop is a common ransomware entry point",
    6379: "Redis is often left without a password",
    9200: "Elasticsearch is often left without a password",
    27017: "MongoDB is often left without a password",
}


def parse_ports(text):
    """Turn '22,80,8000-8010' into a sorted list of port numbers."""
    ports = set()
    for part in text.split(","):
        first, _, last = part.partition("-")
        ports.update(range(int(first), int(last or first) + 1))
    if not ports or min(ports) < 1 or max(ports) > 65535:
        raise ValueError("ports must be between 1 and 65535")
    return sorted(ports)


def is_open(address, port, timeout=1.0):
    family = socket.AF_INET6 if ":" in address else socket.AF_INET
    with socket.socket(family, socket.SOCK_STREAM) as connection:
        connection.settimeout(timeout)
        return connection.connect_ex((address, port)) == 0


def scan(address, ports, workers=50):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = pool.map(lambda port: is_open(address, port), ports)
        return [port for port, opened in zip(ports, results) if opened]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Find open TCP ports.")
    parser.add_argument("host", nargs="?", default="127.0.0.1")
    parser.add_argument("--ports", default=COMMON, help="for example: 22,80,8000-8010")
    parser.add_argument("--i-have-permission", action="store_true", help="required for any other machine")
    args = parser.parse_args(argv)
    try:
        ports = parse_ports(args.ports)
        address = socket.getaddrinfo(args.host, None)[0][4][0]
    except (ValueError, OSError) as error:
        parser.error(str(error))
    if not ipaddress.ip_address(address.split("%")[0]).is_loopback and not args.i_have_permission:
        parser.error("this isn't your own machine; add --i-have-permission if you may scan it")

    found = scan(address, ports)
    print(f"{args.host} ({address}): {len(found)} of {len(ports)} ports open")
    for port in found:
        try:
            service = socket.getservbyport(port, "tcp")
        except OSError:
            service = "unknown"
        warning = f"  WARN: {RISKY[port]}" if port in RISKY else ""
        print(f"  {port}/tcp {service}{warning}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
