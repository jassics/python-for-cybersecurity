"""Check a pickle file for code that would run when it is loaded.

Many machine learning models are shared as pickle files, and loading one can run
an attacker's code. This script reads the instructions without loading the file.

    python3 pickle_scanner.py --demo
    python3 pickle_scanner.py model.pkl

For real model files use weightguard (https://github.com/jassics/weightguard),
which also covers PyTorch, Keras, ONNX and GGUF.
"""
import argparse
import io
import pickle
import pickletools
import sys

# Anything not listed here is reported. An allowlist is safer than a blocklist,
# because nobody can list every dangerous function.
SAFE = {
    ("collections", "OrderedDict"), ("collections", "defaultdict"), ("collections", "deque"),
    ("datetime", "date"), ("datetime", "datetime"), ("datetime", "timedelta"),
    ("builtins", "set"), ("builtins", "frozenset"), ("builtins", "bytearray"), ("builtins", "complex"),
    ("decimal", "Decimal"),
}
STRINGS = {"SHORT_BINUNICODE", "BINUNICODE", "BINUNICODE8", "UNICODE", "STRING", "BINSTRING", "SHORT_BINSTRING"}
SAVES = {"MEMOIZE", "PUT", "BINPUT", "LONG_BINPUT"}
READS = {"GET", "BINGET", "LONG_BINGET"}


def imports(data):
    """Return every (module, name) the pickle would import. Unknown ones are (None, None)."""
    found = []
    memo = {}
    texts = []  # text values pushed by the instructions directly before this one
    for opcode, argument, _ in pickletools.genops(io.BytesIO(data)):
        if opcode.name in ("GLOBAL", "INST"):
            module, _, name = argument.partition(" ")
            found.append((module, name))
        elif opcode.name == "STACK_GLOBAL":
            # Anything unusual between the two names counts as unknown, so a
            # file can't hide an import by shuffling its instructions.
            pair = texts[-2:]
            found.append(tuple(pair) if len(pair) == 2 and None not in pair else (None, None))

        if opcode.name in STRINGS:
            texts.append(argument)
        elif opcode.name in READS:
            texts.append(memo.get(int(argument)))
        elif opcode.name in SAVES:
            slot = len(memo) if opcode.name == "MEMOIZE" else int(argument)
            memo[slot] = texts[-1] if texts else None
        else:
            texts = []
    return found


def check(data):
    """Return a list of problems."""
    try:
        found = imports(data)
    except Exception as error:  # a broken file can still run code before it fails
        return [f"can't be fully read ({error}), so don't load it"]
    problems = []
    for module, name in found:
        if module is None:
            problems.append("imports something this scanner can't identify")
        elif (module, name) not in SAFE:
            problems.append(f"imports {module}.{name}")
    return problems


class Demo:
    """Pickles into an instruction to call print(). Real attacks call os.system."""

    def __reduce__(self):
        return print, ("this code ran just because the file was loaded",)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check a pickle file without loading it.")
    parser.add_argument("file", nargs="?")
    parser.add_argument("--demo", action="store_true", help="scan a harmless example payload")
    args = parser.parse_args(argv)
    if args.demo:
        data = pickle.dumps(Demo())
    elif args.file:
        with open(args.file, "rb") as handle:
            data = handle.read()
    else:
        parser.error("give a file name or use --demo")

    problems = check(data)
    for problem in problems:
        print(f"SUSPICIOUS: {problem}")
    if problems:
        print("Don't load this file unless you trust where it came from.")
        return 1
    print("No unexpected imports found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
