"""Find risky Python code by reading its syntax tree. The code is never run.

    python3 python_code_auditor.py sample_data/vulnerable_app.py

Reading the tree beats searching text: the word eval() in a comment isn't
reported, and "from os import system as s" is still caught.
For real projects use Bandit or Semgrep, which work in a similar way.
"""
import argparse
import ast
import sys

RISKY_CALLS = {
    "eval": "runs text as code",
    "exec": "runs text as code",
    "os.system": "runs a shell command; use subprocess.run with a list",
    "os.popen": "runs a shell command; use subprocess.run with a list",
    "pickle.load": "loading untrusted pickle data can run code",
    "pickle.loads": "loading untrusted pickle data can run code",
    "hashlib.md5": "MD5 is broken for security use",
    "hashlib.sha1": "SHA-1 is broken for security use",
    "tempfile.mktemp": "open to a race condition; use NamedTemporaryFile",
}
SECRET_NAMES = ("password", "passwd", "secret", "api_key", "apikey", "token")


class Auditor(ast.NodeVisitor):
    def __init__(self):
        self.names = {}  # local name -> real name, for "import x as y"
        self.findings = []

    def report(self, node, message):
        self.findings.append((node.lineno, message))

    def visit_Import(self, node):
        for item in node.names:
            if item.asname:
                self.names[item.asname] = item.name

    def visit_ImportFrom(self, node):
        for item in node.names:
            self.names[item.asname or item.name] = f"{node.module}.{item.name}"

    def full_name(self, node):
        if isinstance(node, ast.Name):
            return self.names.get(node.id, node.id)
        if isinstance(node, ast.Attribute):
            return f"{self.full_name(node.value)}.{node.attr}"
        return ""

    def visit_Call(self, node):
        name = self.full_name(node.func)
        options = {item.arg: item.value for item in node.keywords if item.arg}

        def is_set_to(option, value):
            given = options.get(option)
            return isinstance(given, ast.Constant) and given.value is value

        if name in RISKY_CALLS and not is_set_to("usedforsecurity", False):
            self.report(node, f"{name}: {RISKY_CALLS[name]}")
        if name.startswith("subprocess.") and is_set_to("shell", True):
            self.report(node, f"{name} with shell=True: input can inject commands")
        if is_set_to("verify", False):
            self.report(node, "verify=False turns off TLS certificate checks")
        if name.endswith(".run") and is_set_to("debug", True):
            self.report(node, "debug=True can let visitors run code; never use it in production")
        if name == "yaml.load":
            loader = options.get("Loader") or (node.args[1] if len(node.args) > 1 else None)
            if not self.full_name(loader).endswith("SafeLoader"):
                self.report(node, "yaml.load can create arbitrary objects; use yaml.safe_load")
        if name.endswith((".execute", ".executemany")) and node.args and self.is_built_text(node.args[0]):
            self.report(node, "SQL built from text: use query parameters instead")
        self.generic_visit(node)

    @staticmethod
    def is_built_text(node):
        """True for f-strings with values, "a" + b, "a %s" % b and "a {}".format(b)."""
        if isinstance(node, ast.JoinedStr):
            return any(isinstance(part, ast.FormattedValue) for part in node.values)
        if isinstance(node, ast.BinOp):
            return isinstance(node.op, (ast.Add, ast.Mod))
        return isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format"

    def visit_Assign(self, node):
        value = node.value
        if isinstance(value, ast.Constant) and isinstance(value.value, str) and len(value.value) >= 6:
            for target in node.targets:
                name = getattr(target, "id", getattr(target, "attr", "")).lower()
                if any(word in name for word in SECRET_NAMES):
                    self.report(node, f"possible hardcoded secret in '{name}'")
        self.generic_visit(node)


def audit(source):
    """Return sorted (line number, message) findings."""
    auditor = Auditor()
    auditor.visit(ast.parse(source))
    return sorted(auditor.findings)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Find risky Python code.")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args(argv)

    total, failed = 0, False
    for filename in args.files:
        try:
            with open(filename, "rb") as handle:
                findings = audit(handle.read())
        except (OSError, SyntaxError, ValueError) as error:
            print(f"Could not read {filename}: {error}", file=sys.stderr)
            failed = True
            continue
        total += len(findings)
        for line, message in findings:
            print(f"{filename}:{line}: {message}")
    print(f"{total} findings.")
    return 2 if failed else int(total > 0)


if __name__ == "__main__":
    sys.exit(main())
