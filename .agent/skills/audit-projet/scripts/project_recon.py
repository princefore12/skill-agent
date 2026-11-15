#!/usr/bin/env python3
"""
Reconnaissance autonome (Phase 1) pour audit-projet.
Détecte automatiquement la stack technique, compte les fichiers/lignes,
contrôle la protection .env/.gitignore et repère les signaux de dette ou sécurité.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".next",
    "dist",
    "build",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "coverage",
    ".dart_tool",
}

STACK_MARKERS: dict[str, str] = {
    "package.json": "Node.js / JS / TS",
    "next.config.js": "Next.js",
    "next.config.mjs": "Next.js",
    "next.config.ts": "Next.js",
    "manage.py": "Django",
    "requirements.txt": "Python (pip)",
    "pyproject.toml": "Python (PEP 621 / Poetry / uv)",
    "pubspec.yaml": "Flutter / Dart",
    "Dockerfile": "Docker",
    "docker-compose.yml": "Docker Compose",
    "docker-compose.yaml": "Docker Compose",
    "tsconfig.json": "TypeScript",
}

SECRET_RE = re.compile(
    r"(?:API_KEY|SECRET_KEY|JWT_SECRET|AWS_SECRET_ACCESS_KEY|PRIVATE_KEY)\s*[:=]\s*['\"][A-Za-z0-9_\-/+=]{16,}['\"]"
)
DEBUG_RE = re.compile(r"\b(?:console\.log|debugger)\b|^\s*print\s*\(")
TODO_RE = re.compile(r"\b(?:TODO|FIXME|HACK|XXX)\b")


def detect_stacks(root: Path) -> list[str]:
    """Identifie les technologies présentes à la racine ou au premier niveau."""
    found: list[str] = []
    for filename, label in STACK_MARKERS.items():
        if (root / filename).exists():
            found.append(f"{label} ({filename})")
    return found


def check_env_hygiene(root: Path) -> dict[str, bool]:
    """Vérifie la présence de .env, .env.example et la protection dans .gitignore."""
    has_env = (root / ".env").exists()
    has_env_example = (root / ".env.example").exists()
    gitignore_path = root / ".gitignore"
    env_ignored = False
    if gitignore_path.exists():
        content = gitignore_path.read_text(encoding="utf-8", errors="ignore")
        env_ignored = any(line.strip() in {".env", ".env*", "*.env"} for line in content.splitlines())
    return {
        "has_env": has_env,
        "has_env_example": has_env_example,
        "env_in_gitignore": env_ignored,
    }


def scan_repository(root: Path) -> dict:
    """Parcourt le dépôt et agrège métriques et signaux d'alerte."""
    ext_counts: Counter[str] = Counter()
    ext_lines: Counter[str] = Counter()
    large_files: list[dict[str, int | str]] = []
    potential_secrets: list[str] = []
    debug_hits = 0
    todo_hits = 0
    total_files = 0

    code_exts = {".py", ".ts", ".tsx", ".js", ".jsx", ".dart", ".html", ".css", ".sql", ".yml", ".yaml"}

    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue

        total_files += 1
        suffix = path.suffix.lower() or "<no-ext>"
        ext_counts[suffix] += 1

        if suffix not in code_exts:
            continue

        rel = str(path.relative_to(root))
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        ext_lines[suffix] += len(lines)

        if len(lines) > 300:
            large_files.append({"file": rel, "lines": len(lines)})

        for idx, line in enumerate(lines, start=1):
            if SECRET_RE.search(line):
                potential_secrets.append(f"{rel}:{idx}")
            if DEBUG_RE.search(line):
                debug_hits += 1
            if TODO_RE.search(line):
                todo_hits += 1

    return {
        "root": str(root),
        "stacks": detect_stacks(root),
        "env_hygiene": check_env_hygiene(root),
        "total_files": total_files,
        "files_by_extension": dict(ext_counts.most_common(12)),
        "lines_by_extension": dict(ext_lines.most_common(12)),
        "large_files_over_300_lines": sorted(large_files, key=lambda x: int(x["lines"]), reverse=True)[:15],
        "potential_hardcoded_secrets": potential_secrets[:20],
        "debug_statements_count": debug_hits,
        "todo_fixme_count": todo_hits,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Reconnaissance Phase 1 pour audit-projet")
    parser.add_argument("target", nargs="?", default=".", help="Dossier racine du projet")
    parser.add_argument("--json", action="store_true", help="Sortie JSON")
    args = parser.parse_args()

    root = Path(args.target).resolve()
    if not root.exists():
        print(f"Erreur : dossier introuvable -> {root}", file=sys.stderr)
        return 2

    report = scan_repository(root)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    print(f"=== RECON PROJET : {report['root']} ===")
    print("Stacks détectées :", ", ".join(report["stacks"]) or "Non déterminée")
    env = report["env_hygiene"]
    print(f"Hygiène .env     : .env={env['has_env']} | .env.example={env['has_env_example']} | .gitignore={env['env_in_gitignore']}")
    print(f"Fichiers totaux  : {report['total_files']}")
    print(f"Debug / TODOs    : {report['debug_statements_count']} debug | {report['todo_fixme_count']} TODO/FIXME")
    if report["potential_hardcoded_secrets"]:
        print("Secrets suspects :", ", ".join(report["potential_hardcoded_secrets"]))
    if report["large_files_over_300_lines"]:
        print("Fichiers > 300 lignes :")
        for lf in report["large_files_over_300_lines"]:
            print(f"  - {lf['file']} ({lf['lines']} lignes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
