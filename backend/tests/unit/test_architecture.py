"""Enforces the Clean Architecture dependency rule (docs/architecture.md, ADR-0002)."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

PACKAGE = "clear_to_close"
SRC = Path(__file__).resolve().parents[2] / "src" / PACKAGE
COMPOSITION_ROOT = {"main.py", "dependencies.py"}


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module)
    return names


def _layer_files(layer: str) -> list[Path]:
    return sorted((SRC / layer).rglob("*.py"))


def _violations(layer: str, forbidden: tuple[str, ...], skip: set[str] | None = None) -> list[str]:
    found = []
    for path in _layer_files(layer):
        if skip and path.name in skip:
            continue
        for name in _imports(path):
            if name.startswith(forbidden):
                found.append(f"{path.relative_to(SRC)} imports {name}")
    return found


def test_domain_imports_only_stdlib_and_domain() -> None:
    allowed_stdlib = sys.stdlib_module_names | {"__future__"}
    bad = [
        f"{path.relative_to(SRC)} imports {name}"
        for path in _layer_files("domain")
        for name in _imports(path)
        if not name.startswith(f"{PACKAGE}.domain") and name.split(".")[0] not in allowed_stdlib
    ]
    assert bad == []


def test_application_does_not_import_outer_layers_or_frameworks() -> None:
    forbidden = (
        f"{PACKAGE}.infrastructure",
        f"{PACKAGE}.api",
        "fastapi",
        "starlette",
        "sqlalchemy",
    )
    assert _violations("application", forbidden) == []


def test_infrastructure_does_not_import_api() -> None:
    assert _violations("infrastructure", (f"{PACKAGE}.api", "fastapi")) == []


def test_api_imports_infrastructure_only_in_composition_root() -> None:
    assert _violations("api", (f"{PACKAGE}.infrastructure",), skip=COMPOSITION_ROOT) == []


@pytest.mark.parametrize("layer", ["domain", "application", "infrastructure", "api"])
def test_layer_package_exists(layer: str) -> None:
    assert (SRC / layer / "__init__.py").is_file()
