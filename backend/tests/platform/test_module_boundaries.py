"""Module boundary rules from the adaptive-interviewer spec (§10).

Missing packages are skipped so this stays green until later plans create them.
"""

import ast
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]

PURE_MODULES = [
    "app/interview/confidence",
    "app/interview/hire_signal",
    "app/interview/concept_graph/core",
    "app/interview/answer_patterns/detectors",
    "app/interview/revision/scheduler",
]
FORBIDDEN_IN_PURE = ("sqlalchemy", "motor", "httpx", "app.gateway", "app.db")
NEW_MODULES = [
    "app/flags",
    "app/cache",
    "app/retrieval",
    "app/analytics",
    "app/notifications",
    "app/resilience",
    "app/onboarding/coach_state",
    "app/llm",
    "app/llm/providers",
    "app/llm/prompts",
    "app/llm/budget",
    "app/llm/safety",
    "app/admin",
    "app/admin/insights",
    "app/onboarding/deep_dive",
    "app/interview/concept_graph",
    "app/interview/concept_graph/core",
    "app/interview/confidence",
    "app/interview/hire_signal",
    "app/interview/turn_engine",
    "app/interview/agenda",
    "app/interview/coding",
    "app/streaming",
    "app/evals",
    "app/interview/answer_patterns",
    "app/interview/answer_patterns/detectors",
    "app/interview/revision",
    "app/interview/revision/scheduler",
    "app/privacy",
    "app/llm_access",
]


def _existing(rel: str) -> Path | None:
    path = BACKEND / rel
    return path if path.is_dir() else None


def _module_name(rel: str) -> str:
    return rel.replace("/", ".")


def _imported_modules(tree: ast.AST) -> list[str]:
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.append(node.module)
            # `from app.flags import _registry` reaches a private module too.
            for alias in node.names:
                if alias.name.startswith("_"):
                    found.append(f"{node.module}.{alias.name}")
    return found


def _is_forbidden(module: str) -> bool:
    return any(module == prefix or module.startswith(prefix + ".") for prefix in FORBIDDEN_IN_PURE)


def _has_all(tree: ast.AST) -> bool:
    for node in tree.body if isinstance(tree, ast.Module) else []:
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            targets = list(node.targets)
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        for target in targets:
            if isinstance(target, ast.Name) and target.id == "__all__":
                return True
    return False


_SKIP_DIRS = {".venv", "__pycache__", ".pytest_cache", "node_modules"}


def _py_files(root: Path) -> list[Path]:
    return [p for p in root.rglob("*.py") if not any(part in _SKIP_DIRS for part in p.parts)]


def test_pure_modules_have_no_io_imports():
    violations: list[str] = []
    for rel in PURE_MODULES:
        folder = _existing(rel)
        if folder is None:
            continue
        for path in _py_files(folder):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for module in _imported_modules(tree):
                if _is_forbidden(module):
                    violations.append(f"{path.relative_to(BACKEND)} imports {module}")
    assert violations == []


def test_new_modules_have_readme_and_public_api():
    missing: list[str] = []
    for rel in NEW_MODULES:
        folder = _existing(rel)
        if folder is None:
            continue
        if not (folder / "README.md").is_file():
            missing.append(f"{rel}/README.md")
        init = folder / "__init__.py"
        if not init.is_file():
            missing.append(f"{rel}/__init__.py")
            continue
        tree = ast.parse(init.read_text(encoding="utf-8"), filename=str(init))
        if not _has_all(tree):
            missing.append(f"{rel}/__init__.py __all__")
    assert missing == []


def test_no_private_cross_module_imports():
    packages = [rel for rel in [*NEW_MODULES, *PURE_MODULES] if _existing(rel) is not None]
    if not packages:
        return
    violations: list[str] = []
    for path in _py_files(BACKEND):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError:
            continue
        rel_posix = path.relative_to(BACKEND).as_posix()
        for module in _imported_modules(tree):
            for rel in packages:
                prefix = _module_name(rel)
                if not _is_private_submodule(module, prefix):
                    continue
                inside = rel_posix.startswith(rel + "/") or rel_posix == f"{rel}.py"
                if inside:
                    continue
                violations.append(f"{rel_posix} imports {module}")
    assert violations == []


def _is_private_submodule(module: str, package: str) -> bool:
    if not module.startswith(package + "."):
        return False
    rest = module[len(package) + 1 :]
    return any(part.startswith("_") for part in rest.split("."))
