"""Detect files that were added, changed or deleted in a folder.

    python3 file_integrity_monitor.py baseline /path/to/folder baseline.json
    python3 file_integrity_monitor.py check /path/to/folder baseline.json

Keep the baseline somewhere an attacker can't edit, such as another machine.
Whoever can change both the files and the baseline can hide their changes.
"""
import argparse
import hashlib
import json
import os
import sys


def hash_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):  # works for large files
            digest.update(block)
    return digest.hexdigest()


def snapshot(folder, ignore=None):
    """Return {relative path: SHA-256} for every regular file in the folder."""
    ignore = os.path.abspath(ignore) if ignore else None
    result = {}
    for parent, _, names in os.walk(folder):
        for name in names:
            path = os.path.join(parent, name)
            if os.path.islink(path) or not os.path.isfile(path) or os.path.abspath(path) == ignore:
                continue
            relative = os.path.relpath(path, folder)
            try:
                result[relative] = hash_file(path)
            except OSError as error:
                # Unreadable is worth reporting, so record it instead of skipping it.
                result[relative] = f"unreadable: {error.strerror}"
    return result


def compare(before, after):
    return {
        "added": sorted(after.keys() - before.keys()),
        "deleted": sorted(before.keys() - after.keys()),
        "changed": sorted(name for name in before.keys() & after.keys() if before[name] != after[name]),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Detect changed files.")
    parser.add_argument("action", choices=["baseline", "check"])
    parser.add_argument("folder")
    parser.add_argument("baseline_file")
    args = parser.parse_args(argv)
    if not os.path.isdir(args.folder):
        parser.error(f"not a folder: {args.folder}")

    current = snapshot(args.folder, ignore=args.baseline_file)
    if args.action == "baseline":
        with open(args.baseline_file, "w", encoding="utf-8") as handle:
            json.dump(current, handle, indent=2, sort_keys=True)
        print(f"Saved {len(current)} file hashes to {args.baseline_file}")
        return 0

    try:
        with open(args.baseline_file, encoding="utf-8") as handle:
            changes = compare(json.load(handle), current)
    except (OSError, ValueError) as error:
        parser.error(f"can't read the baseline: {error}")
    for kind, names in changes.items():
        for name in names:
            print(f"{kind.upper()}: {name}")
    if any(changes.values()):
        return 1
    print("No changes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
