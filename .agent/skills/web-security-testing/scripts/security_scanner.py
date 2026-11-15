#!/usr/bin/env python3
"""
Scanner SAST rapide pour Web Security Testing.
Détecte les sinks dangereux (XSS, Command Injection, SQLi, eval/exec, secrets en dur,
stockage JWT en localStorage) afin d'orienter l'audit Source-to-Sink.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "migrations"}
TARGET_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".html", ".vue", ".svelte"}


@dataclass
class SecurityPattern:
    rule_id: str
    cwe: str
    severity: str
    regex: re.Pattern[str]
    message: str


PATTERNS: list[SecurityPattern] = [
    SecurityPattern(
        "xss-dangerously-set",
        "CWE-79",
        "HIGH",
        re.compile(r"dangerouslySetInnerHTML"),
        "Usage de dangerouslySetInnerHTML : risque XSS si le HTML n'est pas assaini (DOMPurify).",
    ),
    SecurityPattern(
        "xss-django-safe",
        "CWE-79",
        "HIGH",
        re.compile(r"(?:\|\s*safe\b|mark_safe\s*\()"),
        "Désactivation de l'échappement HTML Django (|safe / mark_safe) : risque XSS.",
    ),
    SecurityPattern(
        "code-exec-eval",
        "CWE-95",
        "CRITICAL",
        re.compile(r"\b(?:eval|exec)\s*\("),
        "Appel eval()/exec() détecté : risque d'exécution de code arbitraire.",
    ),
    SecurityPattern(
        "cmd-injection-shell",
        "CWE-78",
        "CRITICAL",
        re.compile(r"(?:shell\s*=\s*True|child_process\.exec\s*\(|os\.system\s*\()"),
        "Exécution shell potentiellement injectable : préfère des arguments en liste (shell=False / execFile).",
    ),
    SecurityPattern(
        "sqli-fstring",
        "CWE-89",
        "CRITICAL",
        re.compile(r"(?:execute|raw)\s*\(\s*f[\"'].*(?:SELECT|INSERT|UPDATE|DELETE)\b", re.IGNORECASE),
        "Requête SQL construite via f-string : utilise impérativement des requêtes paramétrées.",
    ),
    SecurityPattern(
        "jwt-localstorage",
        "CWE-922",
        "HIGH",
        re.compile(r"localStorage\.setItem\s*\(\s*['\"][^'\"]*(?:token|jwt|auth|session)[^'\"]*['\"]", re.IGNORECASE),
        "Token stocké dans localStorage (vulnérable aux XSS) : préfère des cookies HttpOnly + Secure.",
    ),
    SecurityPattern(
        "hardcoded-secret",
        "CWE-798",
        "CRITICAL",
        re.compile(r"(?:API_KEY|SECRET_KEY|JWT_SECRET|PRIVATE_KEY|AWS_SECRET)\s*[:=]\s*['\"][A-Za-z0-9_\-/+=]{16,}['\"]"),
        "Secret potentiellement codé en dur : déplace-le vers les variables d'environnement.",
    ),
    SecurityPattern(
        "csrf-exempt",
        "CWE-352",
        "MEDIUM",
        re.compile(r"@csrf_exempt\b"),
        "@csrf_exempt détecté : vérifie que l'endpoint n'utilise pas d'authentification par cookie.",
    ),
]


@dataclass
class Finding:
    severity: str
    rule_id: str
    cwe: str
    file: str
    line: int
    message: str
    snippet: str


def iter_files(root: Path) -> list[Path]:
    if root.is_file():
        return [root] if root.suffix in TARGET_EXTS else []
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in TARGET_EXTS:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        files.append(path)
    return sorted(files)


def scan_file(path: Path, root: Path) -> list[Finding]:
    findings: list[Finding] = []
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    rel_path = path.name if root.is_file() else str(path.relative_to(root))

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith(("//", "#", "/*", "*")):
            continue
        for pat in PATTERNS:
            if pat.regex.search(line):
                findings.append(Finding(
                    severity=pat.severity,
                    rule_id=pat.rule_id,
                    cwe=pat.cwe,
                    file=rel_path,
                    line=idx,
                    message=pat.message,
                    snippet=stripped[:100],
                ))
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Scanner SAST Web Security Testing Pro Max")
    parser.add_argument("target", nargs="?", default=".", help="Fichier ou projet à scanner")
    parser.add_argument("--json", action="store_true", help="Sortie JSON")
    args = parser.parse_args()

    root = Path(args.target).resolve()
    if not root.exists():
        print(f"Erreur : chemin introuvable -> {root}", file=sys.stderr)
        return 2

    files = iter_files(root)
    findings: list[Finding] = []
    for f in files:
        findings.extend(scan_file(f, root))

    if args.json:
        print(json.dumps([asdict(item) for item in findings], indent=2, ensure_ascii=False))
        return 0

    if not findings:
        print(f"[OK] {len(files)} fichier(s) scanné(s) : aucun sink critique détecté.")
        return 0

    print(f"[SECURITY SCAN] {len(findings)} piste(s) sur {len(files)} fichier(s)\n")
    for item in findings:
        print(f"[{item.severity}][{item.cwe}] {item.rule_id} | {item.file}:{item.line}")
        print(f"  -> {item.message}")
        print(f"  -> {item.snippet}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
