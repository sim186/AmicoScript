import ast
from pathlib import Path


BACKEND = Path(__file__).resolve().parents[1] / "backend"


def _imports(node):
    if isinstance(node, ast.Import):
        yield from (alias.name for alias in node.names)
    elif isinstance(node, ast.ImportFrom):
        module = node.module or ""
        if node.level == 1:
            return  # sibling in core/
        yield module
        yield from (f"{module}.{alias.name}".strip(".") for alias in node.names)


def test_core_does_not_import_the_http_application():
    violations = []
    for path in (BACKEND / "core").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            for name in _imports(node):
                if name.removeprefix("backend.").split(".", 1)[0] in {"api", "main"}:
                    violations.append(f"{path.relative_to(BACKEND)}:{node.lineno}: {name}")
    assert not violations, "Core must not depend on the HTTP application:\n" + "\n".join(violations)
