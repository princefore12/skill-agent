#!/usr/bin/env python3
"""
Scanner de dette technique ("Code Smells") pour TypeScript/JavaScript et Python.
Détecte : fichiers > 250 lignes, fonctions > 50 lignes, imbrications > 4 niveaux,
console.log / debugger / print(), et occurrences de `: any` / `as any`.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "coverage"}
CODE_EXTS = {".ts", ".tsx", ".js", ".jsx", ".py"}

DEBUG_TS_RE = re.compile(r"\b(?:console\.(?:log|debug|info)|debugger\b)")
DEBUG_PY_RE = re.compile(r"^\s*print\s*\(")
ANY_TS_RE = re.compile(r"(?::\s*any\b|\bas\s+any\b|<any>)")
TS_FUNC_START_RE = re.compile(
    r"^\s*(?:export\s+)?(?:async\s+)?(?:function\s+([A-Za-z0-9_]+)|(?:const|let)\s+([A-Za-z0-9_]+)\s*=\s*(?:async\s*)?\([^)]*\)\s*(?::[^=]+)?=>)"
)


@dataclass
class Smell:
    severity: str
    rule: str
    file: str
    line: int
    message: str


def iter_code_files(root: Path) -> list[Path]:
    if root.is_file():
        return [root] if root.suffix in CODE_EXTS else []
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in CODE_EXTS:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        files.append(path)
    return sorted(files)


def _check_python_functions(content: str, rel_path: str) -> list[Smell]:
    smells: list[Smell] = []
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return smells

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end_lineno = getattr(node, "end_lineno", node.lineno)
            length = end_lineno - node.lineno + 1
            if length > 50:
                smells.append(Smell(
                    severity="MEDIUM",
                    rule="long-function",
                    file=rel_path,
                    line=node.lineno,
                    message=f"Fonction `{node.name}` trop longue ({length} lignes > 50). Découpe-la.",
                ))
            if len(node.args.args) > 4:
                smells.append(Smell(
                    severity="LOW",
                    rule="too-many-params",
                    file=rel_path,
                    line=node.lineno,
                    message=f"Fonction `{node.name}` a {len(node.args.args)} paramètres (> 4). Regroupe dans un objet/dataclass.",
                ))
    return smells


def _check_ts_functions(lines: list[str], rel_path: str) -> list[Smell]:
    """Estimation par comptage d'accolades pour les fonctions TS/JS > 50 lignes."""
    smells: list[Smell] = []
    i = 0
    while i < len(lines):
        match = TS_FUNC_START_RE.match(lines[i])
        if not match or "{" not in lines[i]:
            i += 1
            continue

        name = match.group(1) or match.group(2) or "anonymous"
        depth = 0
        start = i
        j = i
        while j < len(lines):
            depth += lines[j].count("{") - lines[j].count("}")
            if depth <= 0 and j > start:
                break
            j += 1
        length = j - start + 1
        if length > 50:
            smells.append(Smell(
                severity="MEDIUM",
                rule="long-function",
                file=rel_path,
                line=start + 1,
                message=f"Fonction/Composant `{name}` trop long ({length} lignes > 50). Extrais des hooks ou helpers.",
            ))
        i = j + 1
    return smells


def scan_file(path: Path, root: Path) -> list[Smell]:
    smells: list[Smell] = []
    content = path.read_text(encoding="utf-8", errors="ignore")
    lines = content.splitlines()
    rel_path = path.name if root.is_file() else str(path.relative_to(root))
    is_python = path.suffix == ".py"

    if len(lines) > 250:
        smells.append(Smell(
            severity="MEDIUM",
            rule="oversized-file",
            file=rel_path,
            line=1,
            message=f"Fichier volumineux ({len(lines)} lignes > 250). Envisage de le scinder.",
        ))

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith(("//", "#", "/*", "*")):
            continue

        indent_spaces = len(line) - len(line.lstrip(" \t"))
        # Approximation 4 espaces (ou 1 tab = 4) -> > 16 espaces => niveau > 4
        effective_indent = indent_spaces + (line[:indent_spaces].count("\t") * 3)
        if effective_indent > 16:
            smells.append(Smell(
                severity="LOW",
                rule="deep-nesting",
                file=rel_path,
                line=idx,
                message="Imbrication profonde (> 4 niveaux). Applique des Guard Clauses (early return).",
            ))

        if is_python:
            if DEBUG_PY_RE.match(line):
                smells.append(Smell(
                    severity="LOW",
                    rule="debug-statement",
                    file=rel_path,
                    line=idx,
                    message="`print()` de debug détecté : utilise `logging` ou supprime-le.",
                ))
        else:
            if DEBUG_TS_RE.search(line):
                smells.append(Smell(
                    severity="LOW",
                    rule="debug-statement",
                    file=rel_path,
                    line=idx,
                    message="Instruction de debug (`console.log`/`debugger`) détectée.",
                ))
            if path.suffix in {".ts", ".tsx"} and ANY_TS_RE.search(line):
                smells.append(Smell(
                    severity="MEDIUM",
                    rule="explicit-any",
                    file=rel_path,
                    line=idx,
                    message="Type `any` détecté : remplace par une interface, un générique ou `unknown`.",
                ))

    smells.extend(_check_python_functions(content, rel_path) if is_python else _check_ts_functions(lines, rel_path))
    return smells


def main() -> int:
    parser = argparse.ArgumentParser(description="Scanner de Code Smells Vibe Code Cleanup")
    parser.add_argument("target", nargs="?", default=".", help="Fichier ou dossier à analyser")
    parser.add_argument("--json", action="store_true", help="Sortie JSON")
    args = parser.parse_args()

    root = Path(args.target).resolve()
    if not root.exists():
        print(f"Erreur : chemin introuvable -> {root}", file=sys.stderr)
        return 2

    files = iter_code_files(root)
    all_smells: list[Smell] = []
    for f in files:
        all_smells.extend(scan_file(f, root))

    if args.json:
        print(json.dumps([asdict(s) for s in all_smells], indent=2, ensure_ascii=False))
        return 0

    if not all_smells:
        print(f"[OK] {len(files)} fichier(s) scanné(s) : code propre !")
        return 0

    print(f"[CODE SMELLS] {len(all_smells)} point(s) sur {len(files)} fichier(s)\n")
    for s in all_smells:
        print(f"[{s.severity}] {s.rule} | {s.file}:{s.line} -> {s.message}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
