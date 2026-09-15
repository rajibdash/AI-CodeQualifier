"""Lightweight multi-language structural parser for CodeQualifier.

The module provides a fully executable, dependency-free MVP parser:
- Python files are parsed with the standard-library ``ast`` module.
- C, C++, JavaScript, TypeScript, and Go files are parsed with conservative
  regular-expression heuristics that extract structural landmarks useful for
  pre-review qualification.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

LANGUAGE_BY_EXTENSION = {
    ".py": "python",
    ".c": "c",
    ".cc": "cpp",
    ".cp": "cpp",
    ".cpp": "cpp",
    ".cxx": "cpp",
    ".h": "cpp",
    ".hh": "cpp",
    ".hpp": "cpp",
    ".hxx": "cpp",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".go": "go",
}


@dataclass(slots=True)
class NodeRecord:
    """Serializable structural node."""

    kind: str
    name: str | None = None
    line: int | None = None
    end_line: int | None = None
    metadata: dict[str, object] = field(default_factory=dict)
    children: list["NodeRecord"] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "name": self.name,
            "line": self.line,
            "end_line": self.end_line,
            "metadata": self.metadata,
            "children": [child.to_dict() for child in self.children],
        }


@dataclass(slots=True)
class ParseResult:
    """Parse result returned to analyzers and CLI callers."""

    language: str
    path: str | None
    root: NodeRecord
    errors: list[str] = field(default_factory=list)

    @property
    def node_count(self) -> int:
        return sum(1 for _ in walk_nodes(self.root))

    def to_dict(self) -> dict[str, object]:
        return {
            "language": self.language,
            "path": self.path,
            "node_count": self.node_count,
            "errors": list(self.errors),
            "root": self.root.to_dict(),
        }


def walk_nodes(node: NodeRecord) -> Iterable[NodeRecord]:
    """Yield a node and all descendants depth-first."""

    yield node
    for child in node.children:
        yield from walk_nodes(child)


def detect_language(path: str | Path) -> str:
    """Infer a supported language from a filename."""

    suffix = Path(path).suffix.lower()
    if suffix not in LANGUAGE_BY_EXTENSION:
        raise ValueError(f"Unsupported file extension: {suffix or '<none>'}")
    return LANGUAGE_BY_EXTENSION[suffix]


def parse_file(path: str | Path, language: str | None = None) -> ParseResult:
    """Parse a source file into a serializable structure."""

    source_path = Path(path)
    source = source_path.read_text(encoding="utf-8")
    selected_language = language or detect_language(source_path)
    return parse_source(source, selected_language, path=str(source_path))


def parse_source(source: str, language: str, path: str | None = None) -> ParseResult:
    """Parse source text for the requested language."""

    normalized_language = language.lower()
    if normalized_language == "python":
        return _parse_python_source(source, path)
    return _parse_structural_source(source, normalized_language, path)


def _parse_python_source(source: str, path: str | None) -> ParseResult:
    errors: list[str] = []
    try:
        tree = ast.parse(source, filename=path or "<memory>")
    except SyntaxError as exc:
        root = NodeRecord(kind="module", line=1, end_line=max(1, source.count("\n") + 1))
        errors.append(str(exc))
        return ParseResult(language="python", path=path, root=root, errors=errors)
    return ParseResult(language="python", path=path, root=_python_node_to_record(tree), errors=errors)


def _python_node_to_record(node: ast.AST) -> NodeRecord:
    kind = node.__class__.__name__
    name = getattr(node, "name", None)
    line = getattr(node, "lineno", None)
    end_line = getattr(node, "end_lineno", line)
    metadata: dict[str, object] = {}
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        names = [alias.name for alias in node.names]
        metadata["imports"] = names
    if isinstance(node, ast.Assign):
        metadata["targets"] = [ast.unparse(target) for target in node.targets]
    if isinstance(node, ast.AnnAssign):
        metadata["target"] = ast.unparse(node.target)
    record = NodeRecord(kind=kind, name=name, line=line, end_line=end_line, metadata=metadata)
    record.children = [_python_node_to_record(child) for child in ast.iter_child_nodes(node)]
    return record


def _parse_structural_source(source: str, language: str, path: str | None) -> ParseResult:
    root = NodeRecord(
        kind=f"{language}_translation_unit",
        line=1,
        end_line=max(1, source.count("\n") + 1),
    )
    patterns = _language_patterns(language)
    for line_number, line in enumerate(source.splitlines(), start=1):
        for kind, pattern in patterns:
            match = pattern.search(line)
            if not match:
                continue
            group_dict = match.groupdict()
            name = group_dict.get("name") or group_dict.get("name2")
            metadata = {
                key: value
                for key, value in group_dict.items()
                if key not in {"name", "name2"} and value is not None
            }
            root.children.append(
                NodeRecord(kind=kind, name=name, line=line_number, end_line=line_number, metadata=metadata)
            )
        if language in {"c", "cpp"}:
            function_name = _extract_c_like_function_name(line)
            if function_name is not None:
                root.children.append(
                    NodeRecord(kind="function", name=function_name, line=line_number, end_line=line_number)
                )
    root.children.sort(key=lambda node: (node.line or 0, node.kind, node.name or ""))
    return ParseResult(language=language, path=path, root=root)


def _language_patterns(language: str) -> list[tuple[str, re.Pattern[str]]]:
    c_like_patterns = [
        ("include", re.compile(r"^\s*#include\s+[<\"](?P<name>[^>\"]+)[>\"]")),
        ("namespace", re.compile(r"^\s*namespace\s+(?P<name>[A-Za-z_]\w*)")),
        ("class", re.compile(r"^\s*(?:template\s*<[^>]+>\s*)?(?:class|struct)\s+(?P<name>[A-Za-z_]\w*)")),
        ("enum", re.compile(r"^\s*enum(?:\s+class)?\s+(?P<name>[A-Za-z_]\w*)")),
    ]
    if language in {"c", "cpp"}:
        return c_like_patterns
    if language in {"javascript", "typescript"}:
        return [
            ("import", re.compile(r"^\s*import\s+(?P<name>.+?)\s+from\s+[\"'].*[\"']")),
            ("class", re.compile(r"^\s*class\s+(?P<name>[A-Za-z_]\w*)")),
            ("function", re.compile(r"^\s*(?:export\s+)?function\s+(?P<name>[A-Za-z_]\w*)\s*\(")),
            (
                "arrow_function",
                re.compile(r"^\s*(?:const|let|var)\s+(?P<name>[A-Za-z_]\w*)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>"),
            ),
            ("interface", re.compile(r"^\s*interface\s+(?P<name>[A-Za-z_]\w*)")),
            ("type", re.compile(r"^\s*type\s+(?P<name>[A-Za-z_]\w*)\s*=")),
        ]
    if language == "go":
        return [
            ("import", re.compile(r"^\s*import\s+(?:\((?P<name>.*)\)|[\"`](?P<name2>.*)[\"`])")),
            ("type", re.compile(r"^\s*type\s+(?P<name>[A-Za-z_]\w*)\s+(?:struct|interface)")),
            ("function", re.compile(r"^\s*func\s+(?:\([^)]*\)\s*)?(?P<name>[A-Za-z_]\w*)\s*\(")),
        ]
    return []


def _extract_c_like_function_name(line: str) -> str | None:
    stripped = line.strip()
    if not stripped or stripped.startswith(("#", "//", "/*", "*")):
        return None
    if "(" not in stripped or ")" not in stripped:
        return None
    if stripped.endswith("="):
        return None
    forbidden_prefixes = ("if", "for", "while", "switch", "catch", "return")
    if any(stripped.startswith(f"{prefix} ") or stripped.startswith(f"{prefix}(") for prefix in forbidden_prefixes):
        return None
    parameter_section = stripped[stripped.find("(") + 1 : stripped.rfind(")")]
    if any(token in parameter_section for token in ("[", "]", "{", "}")):
        return None
    head = stripped.split("(", 1)[0].rstrip()
    if not head or head.endswith(("=", ",")):
        return None
    if "::" not in head and " " not in head:
        return None
    tokens = re.findall(r"[A-Za-z_~]\w*", head)
    if len(tokens) < 2:
        return None
    candidate = tokens[-1]
    if candidate in {"if", "for", "while", "switch", "catch", "return"}:
        return None
    return candidate


def main() -> int:
    """CLI entry point."""

    parser = argparse.ArgumentParser(description="Parse source code into a lightweight structural tree")
    parser.add_argument("path", help="Path to the source file to parse")
    parser.add_argument("--language", help="Override language detection")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    args = parser.parse_args()

    result = parse_file(args.path, language=args.language)
    json.dump(result.to_dict(), sys.stdout, indent=2 if args.pretty else None)
    sys.stdout.write("\n")
    return 0 if not result.errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
