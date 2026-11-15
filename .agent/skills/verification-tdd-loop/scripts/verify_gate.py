#!/usr/bin/env python3
"""
Orchestrateur de vérification pré-livraison (verification-tdd-loop).
Détecte la stack d'un projet (Node/TS, Python/Django, Flutter) et liste (--dry-run)
ou exécute (--run) les contrôles disponibles sans shell=True.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class CheckSpec:
    stack: str
    name: str
    cmd: list[str]


@dataclass
class CheckResult:
    stack: str
    name: str
    command: str
    status: str  # PLANNED | PASS | FAIL | MISSING_TOOL
    returncode: int | None
    output_tail: str


def _resolve_exe(name: str) -> str | None:
    """Résout un exécutable dans le PATH (y compris .cmd/.bat sous Windows)."""
    return shutil.which(name)


def detect_checks(root: Path) -> list[CheckSpec]:
    """Construit la liste des vérifications adaptées aux marqueurs présents."""
    checks: list[CheckSpec] = []

    pkg_file = root / "package.json"
    if pkg_file.exists():
        try:
            pkg = json.loads(pkg_file.read_text(encoding="utf-8", errors="ignore"))
        except json.JSONDecodeError:
            pkg = {}
        scripts = pkg.get("scripts", {}) if isinstance(pkg, dict) else {}

        if (root / "tsconfig.json").exists():
            checks.append(CheckSpec("node", "typecheck", ["npx", "tsc", "--noEmit"]))
        for script_key in ("lint", "test", "build"):
            if script_key in scripts:
                cmd = ["npm", "run", script_key] if script_key != "test" else ["npm", "test", "--", "--watchAll=false"]
                checks.append(CheckSpec("node", script_key, cmd))

    has_python = any((root / m).exists() for m in ("pyproject.toml", "requirements.txt", "manage.py"))
    if has_python:
        if _resolve_exe("ruff"):
            checks.append(CheckSpec("python", "ruff-lint", ["ruff", "check", "."]))
        if _resolve_exe("mypy"):
            checks.append(CheckSpec("python", "mypy-types", ["mypy", "."]))
        if (root / "manage.py").exists():
            checks.append(CheckSpec("django", "django-check", [sys.executable, "manage.py", "check"]))
            checks.append(
                CheckSpec("django", "migrations-check", [sys.executable, "manage.py", "makemigrations", "--check", "--dry-run"])
            )
        if _resolve_exe("pytest"):
            checks.append(CheckSpec("python", "pytest", ["pytest", "-q"]))

    if (root / "pubspec.yaml").exists() and _resolve_exe("flutter"):
        checks.append(CheckSpec("flutter", "flutter-analyze", ["flutter", "analyze"]))
        checks.append(CheckSpec("flutter", "flutter-test", ["flutter", "test"]))

    return checks


def run_check(spec: CheckSpec, root: Path, execute: bool) -> CheckResult:
    """Planifie ou exécute une vérification avec shell=False."""
    cmd_str = " ".join(spec.cmd)
    if not execute:
        return CheckResult(spec.stack, spec.name, cmd_str, "PLANNED", None, "")

    exe = _resolve_exe(spec.cmd[0])
    if exe is None:
        return CheckResult(spec.stack, spec.name, cmd_str, "MISSING_TOOL", None, f"Exécutable introuvable: {spec.cmd[0]}")

    resolved_cmd = [exe, *spec.cmd[1:]]
    proc = subprocess.run(
        resolved_cmd,
        cwd=str(root),
        capture_output=True,
        text=True,
        shell=False,
        timeout=300,
    )
    combined = (proc.stdout + "\n" + proc.stderr).strip()
    tail = "\n".join(combined.splitlines()[-20:])
    status = "PASS" if proc.returncode == 0 else "FAIL"
    return CheckResult(spec.stack, spec.name, cmd_str, status, proc.returncode, tail)


def main() -> int:
    parser = argparse.ArgumentParser(description="Boucle de vérification pré-livraison multi-stack")
    parser.add_argument("target", nargs="?", default=".", help="Racine du projet")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Liste les vérifications sans les exécuter (défaut)")
    mode.add_argument("--run", action="store_true", help="Exécute les vérifications détectées")
    parser.add_argument("--json", action="store_true", help="Sortie JSON")
    args = parser.parse_args()

    root = Path(args.target).resolve()
    if not root.exists():
        print(f"Erreur : dossier introuvable -> {root}", file=sys.stderr)
        return 2

    specs = detect_checks(root)
    results = [run_check(s, root, execute=args.run) for s in specs]

    if args.json:
        print(json.dumps([asdict(r) for r in results], indent=2, ensure_ascii=False))
        return 1 if any(r.status == "FAIL" for r in results) else 0

    if not results:
        print(f"[VERIFY GATE] Aucune stack standard détectée dans {root}")
        return 0

    header = "EXECUTION" if args.run else "DRY-RUN"
    print(f"[VERIFY GATE - {header}] {len(results)} contrôle(s) pour {root}\n")
    for r in results:
        print(f"[{r.status}] ({r.stack}) {r.name}: {r.command}")
        if r.status == "FAIL" and r.output_tail:
            print(f"{r.output_tail}\n")

    return 1 if any(r.status == "FAIL" for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
