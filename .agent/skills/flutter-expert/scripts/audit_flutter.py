#!/usr/bin/env python3
"""
Audit statique pour projets Flutter / Dart.
Détecte setState, MediaQuery.of(context), force-unwrap (!),
ListView(children:) non virtualisés et Container utilisés inutilement.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", ".dart_tool", "build", ".idea", "ios", "android", "windows", "macos", "linux", "web"}
GENERATED_SUFFIXES = (".g.dart", ".freezed.dart", ".gr.dart")

# Évite de matcher != ou !condition : capture uniquement un identifiant/parenthèse suivi de ! puis . , ) ] ;
FORCE_UNWRAP_RE = re.compile(r"(?<![=!<>])([A-Za-z0-9_\]\)]+)\!(?=\s*[\.\,\)\];\?])")


@dataclass
class Finding:
    severity: str
    rule: str
    file: str
    line: int
    message: str
    snippet: str


def iter_dart_files(root: Path) -> list[Path]:
    """Liste les fichiers .dart du projet en excluant le code généré."""
    search_root = root / "lib" if (root / "lib").is_dir() else root
    files: list[Path] = []
    for path in search_root.rglob("*.dart"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.name.endswith(GENERATED_SUFFIXES):
            continue
        files.append(path)
    return sorted(files)


def _strip_line_comment(line: str) -> str:
    idx = line.find("//")
    return line[:idx] if idx != -1 else line


def check_file(path: Path, root: Path) -> list[Finding]:
    """Applique les règles statiques sur un fichier Dart."""
    findings: list[Finding] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return findings

    rel_path = str(path.relative_to(root)) if path != root else path.name

    for idx, raw_line in enumerate(lines, start=1):
        code = _strip_line_comment(raw_line).strip()
        if not code:
            continue

        if re.search(r"\bsetState\s*\(", code):
            findings.append(Finding(
                severity="MEDIUM",
                rule="avoid-setstate",
                file=rel_path,
                line=idx,
                message="setState() détecté : vérifie qu'il s'agit uniquement d'un micro-état UI local, sinon migre vers Riverpod.",
                snippet=code[:100],
            ))

        if "MediaQuery.of(" in code:
            findings.append(Finding(
                severity="HIGH",
                rule="prefer-mediaquery-of-property",
                file=rel_path,
                line=idx,
                message="MediaQuery.of(context) provoque des rebuilds inutiles. Utilise MediaQuery.sizeOf(context) ou paddingOf(context).",
                snippet=code[:100],
            ))

        if FORCE_UNWRAP_RE.search(code):
            findings.append(Finding(
                severity="HIGH",
                rule="avoid-force-unwrap",
                file=rel_path,
                line=idx,
                message="Opérateur de force-unwrap '!' détecté : risque de crash runtime. Utilise '?.' ou '??'.",
                snippet=code[:100],
            ))

        if re.search(r"\bListView\s*\(", code):
            window = " ".join(lines[idx - 1 : min(len(lines), idx + 4)])
            if "children:" in window:
                findings.append(Finding(
                    severity="HIGH",
                    rule="virtualize-listview",
                    file=rel_path,
                    line=idx,
                    message="ListView(children: ...) instancie tous les widgets d'un coup. Utilise ListView.builder ou SliverList.",
                    snippet=code[:100],
                ))

        if re.search(r"\bContainer\s*\(", code):
            window = " ".join(lines[idx - 1 : min(len(lines), idx + 5)])
            heavy_props = ("decoration:", "color:", "constraints:", "transform:", "alignment:", "foregroundDecoration:")
            if not any(prop in window for prop in heavy_props):
                findings.append(Finding(
                    severity="LOW",
                    rule="prefer-sizedbox-or-padding",
                    file=rel_path,
                    line=idx,
                    message="Container sans décoration/couleur détecté : préfère SizedBox ou Padding (constructibles en const).",
                    snippet=code[:100],
                ))

    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit statique Flutter / Dart Pro Max")
    parser.add_argument("target", nargs="?", default=".", help="Racine du projet Flutter ou dossier lib/")
    parser.add_argument("--json", action="store_true", help="Sortie JSON structurée")
    args = parser.parse_args()

    root = Path(args.target).resolve()
    if not root.exists():
        print(f"Erreur : dossier introuvable -> {root}", file=sys.stderr)
        return 2

    files = iter_dart_files(root)
    findings: list[Finding] = []
    for f in files:
        findings.extend(check_file(f, root))

    if args.json:
        print(json.dumps([asdict(item) for item in findings], indent=2, ensure_ascii=False))
        return 0

    if not findings:
        print(f"[OK] {len(files)} fichier(s) Dart analysé(s) : aucune anomalie détectée.")
        return 0

    print(f"[AUDIT FLUTTER] {len(findings)} point(s) sur {len(files)} fichier(s)\n")
    for item in findings:
        print(f"[{item.severity}] {item.rule} | {item.file}:{item.line}")
        print(f"  -> {item.message}")
        print(f"  -> {item.snippet}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
