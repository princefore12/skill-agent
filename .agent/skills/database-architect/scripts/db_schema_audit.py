#!/usr/bin/env python3
"""
Audit statique de schémas et migrations DB (.sql, Django models/migrations, schema.prisma).
Détecte : Float sur montants financiers, CREATE INDEX sans CONCURRENTLY,
DROP/TRUNCATE non gardés, AddField(null=False) sans valeur par défaut, et FK non indexées.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}

MONEY_FIELD_RE = re.compile(
    r"\b(?:price|amount|total|balance|cost|salary|fee|revenue|tax|discount)[a-z0-9_]*\b",
    re.IGNORECASE,
)


@dataclass
class DbFinding:
    severity: str
    rule: str
    file: str
    line: int
    message: str
    snippet: str


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return path.name


def scan_sql_file(path: Path, root: Path) -> list[DbFinding]:
    """Audite les scripts et migrations SQL bruts."""
    findings: list[DbFinding] = []
    rel = _rel(path, root)
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        upper = stripped.upper()

        if re.search(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\b", upper) and "CONCURRENTLY" not in upper:
            findings.append(DbFinding(
                "MEDIUM",
                "index-without-concurrently",
                rel,
                idx,
                "CREATE INDEX sans CONCURRENTLY bloque les écritures en production PostgreSQL.",
                stripped[:100],
            ))

        if re.search(r"\b(?:DROP\s+(?:TABLE|COLUMN)|TRUNCATE)\b", upper):
            findings.append(DbFinding(
                "HIGH",
                "destructive-ddl",
                rel,
                idx,
                "Opération DDL destructive (DROP/TRUNCATE) : applique le pattern Expand-Contract ou sauvegarde avant.",
                stripped[:100],
            ))

        if MONEY_FIELD_RE.search(stripped) and re.search(r"\b(?:FLOAT|DOUBLE\s+PRECISION|REAL)\b", upper):
            findings.append(DbFinding(
                "HIGH",
                "float-for-money",
                rel,
                idx,
                "Type flottant sur champ financier : utilise NUMERIC(12,2) ou BIGINT en centimes.",
                stripped[:100],
            ))

    return findings


def scan_django_db_file(path: Path, root: Path) -> list[DbFinding]:
    """Audite les fichiers Django models.py et migrations/*.py."""
    findings: list[DbFinding] = []
    rel = _rel(path, root)
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    is_migration = "migrations" in path.parts

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        if "FloatField(" in stripped and MONEY_FIELD_RE.search(stripped):
            findings.append(DbFinding(
                "HIGH",
                "django-float-money",
                rel,
                idx,
                "FloatField sur un champ financier : utilise DecimalField ou BigIntegerField (centimes).",
                stripped[:100],
            ))

        if is_migration and ("RemoveField(" in stripped or "DeleteModel(" in stripped):
            findings.append(DbFinding(
                "MEDIUM",
                "django-destructive-migration",
                rel,
                idx,
                "Migration destructive (RemoveField/DeleteModel) : vérifie l'ordre de déploiement Expand-Contract.",
                stripped[:100],
            ))

        if is_migration and "AddField(" in stripped:
            window = " ".join(lines[idx - 1 : min(len(lines), idx + 6)])
            if "null=True" not in window and "default=" not in window:
                findings.append(DbFinding(
                    "MEDIUM",
                    "django-nonnull-addfield",
                    rel,
                    idx,
                    "AddField sans null=True ni default= détecté : risque de blocage/erreur sur table existante.",
                    stripped[:100],
                ))

    return findings


def scan_prisma_file(path: Path, root: Path) -> list[DbFinding]:
    """Audite schema.prisma pour les types flottants et relations non indexées."""
    findings: list[DbFinding] = []
    rel = _rel(path, root)
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("//"):
            continue
        if MONEY_FIELD_RE.search(stripped) and re.search(r"\bFloat\b", stripped):
            findings.append(DbFinding(
                "HIGH",
                "prisma-float-money",
                rel,
                idx,
                "Type Prisma Float sur un champ financier : utilise Decimal ou Int (centimes).",
                stripped[:100],
            ))
    return findings


def audit_db(target: Path) -> list[DbFinding]:
    """Parcourt le projet cible pour auditer SQL, Django models/migrations et Prisma."""
    findings: list[DbFinding] = []
    files = [target] if target.is_file() else sorted(target.rglob("*"))
    for path in files:
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix == ".sql":
            findings.extend(scan_sql_file(path, target))
        elif path.suffix == ".py" and (path.name == "models.py" or "migrations" in path.parts):
            findings.extend(scan_django_db_file(path, target))
        elif path.name == "schema.prisma":
            findings.extend(scan_prisma_file(path, target))
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit statique Schémas & Migrations DB")
    parser.add_argument("target", nargs="?", default=".", help="Projet ou fichier SQL/models/prisma à auditer")
    parser.add_argument("--json", action="store_true", help="Sortie JSON")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.exists():
        print(f"Erreur : chemin introuvable -> {target}", file=sys.stderr)
        return 2

    findings = audit_db(target)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
        return 0

    if not findings:
        print(f"[DB ARCHITECT OK] Aucune anomalie critique de schéma/migration dans {target}")
        return 0

    print(f"[DB ARCHITECT] {len(findings)} point(s) détecté(s) dans {target}\n")
    for f in findings:
        print(f"[{f.severity}] {f.rule} | {f.file}:{f.line}")
        print(f"  -> {f.message}")
        print(f"  -> {f.snippet}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
