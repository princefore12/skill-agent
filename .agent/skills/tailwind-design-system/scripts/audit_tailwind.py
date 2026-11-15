#!/usr/bin/env python3
"""
Audit statique Tailwind Design System.
Détecte les directives @apply abusives, les valeurs hex en dur,
les chaînes de plus de 20 classes et les éléments interactifs sans focus-visible.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".turbo", "coverage"}
UI_EXTS = {".tsx", ".jsx", ".html", ".vue", ".svelte"}
CSS_EXTS = {".css", ".scss"}

CLASS_ATTR_RE = re.compile(r'(?:className|class)\s*=\s*["\']([^"\']+)["\']')
ARB_HEX_RE = re.compile(r"\b(?:bg|text|border|ring|fill|stroke)-\[#[0-9a-fA-F]{3,8}\]")
INTERACTIVE_TAG_RE = re.compile(r"<(?:button|a)\b[^>]*class(?:Name)?\s*=\s*[\"']([^\"']+)[\"']", re.IGNORECASE)
SLOP_GRADIENT_RE = re.compile(
    r"bg-gradient-to-[a-z]+\b[^\"']*(?:from-(?:purple|indigo|violet)-\d+[^\"']*to-(?:blue|purple|pink|indigo)-\d+)",
    re.IGNORECASE,
)
HEAVY_ANIM_RE = re.compile(r"\banimate-(?:bounce|pulse|ping|spin)\b")


@dataclass
class Finding:
    severity: str
    rule: str
    file: str
    line: int
    message: str
    snippet: str


def iter_target_files(root: Path) -> list[Path]:
    """Liste les fichiers UI et CSS pertinents dans le projet."""
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix in UI_EXTS or path.suffix in CSS_EXTS:
            files.append(path)
    return sorted(files)


def scan_css_file(path: Path, rel_path: str) -> list[Finding]:
    """Signale les @apply utilisés en dehors de @layer base."""
    findings: list[Finding] = []
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    in_layer_base = False
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if "@layer base" in stripped:
            in_layer_base = True
        elif stripped.startswith("@layer ") and "base" not in stripped:
            in_layer_base = False

        if "@apply" in stripped and not in_layer_base:
            findings.append(Finding(
                severity="HIGH",
                rule="no-apply-components",
                file=rel_path,
                line=idx,
                message="@apply détecté hors @layer base : extrais plutôt un composant React/UI avec cva + cn().",
                snippet=stripped[:100],
            ))
    return findings


def scan_ui_file(path: Path, rel_path: str) -> list[Finding]:
    """Contrôle les chaînes de classes, les couleurs hex et l'accessibilité focus-visible."""
    findings: list[Finding] = []
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()

    for idx, line in enumerate(lines, start=1):
        for match in CLASS_ATTR_RE.finditer(line):
            cls_str = match.group(1)
            classes = cls_str.split()
            if len(classes) > 20:
                findings.append(Finding(
                    severity="MEDIUM",
                    rule="max-class-chain",
                    file=rel_path,
                    line=idx,
                    message=f"Chaîne de {len(classes)} classes (> 20). Découpe en sous-composants ou variantes cva.",
                    snippet=cls_str[:100],
                ))
            if SLOP_GRADIENT_RE.search(cls_str):
                findings.append(Finding(
                    severity="LOW",
                    rule="anti-slop-gradient",
                    file=rel_path,
                    line=idx,
                    message="Dégradé générique violet/indigo/bleu détecté (AI Slop) : privilégie une palette produit intentionnelle.",
                    snippet=cls_str[:100],
                ))
            if "shadow-2xl" in classes:
                findings.append(Finding(
                    severity="LOW",
                    rule="excessive-shadow-2xl",
                    file=rel_path,
                    line=idx,
                    message="Usage de `shadow-2xl` : préfère des bordures fines (`border border-border`) ou `shadow-sm`/`shadow-md`.",
                    snippet=cls_str[:100],
                ))
            if HEAVY_ANIM_RE.search(cls_str) and "motion-reduce:" not in cls_str:
                findings.append(Finding(
                    severity="MEDIUM",
                    rule="missing-motion-reduce",
                    file=rel_path,
                    line=idx,
                    message="Animation `animate-*` sans `motion-reduce:animate-none` pour l'accessibilité.",
                    snippet=cls_str[:100],
                ))

        for hex_match in ARB_HEX_RE.finditer(line):
            findings.append(Finding(
                severity="MEDIUM",
                rule="no-hardcoded-hex",
                file=rel_path,
                line=idx,
                message=f"Couleur hex arbitraire `{hex_match.group(0)}` : remplace par un token sémantique (ex: bg-primary).",
                snippet=line.strip()[:100],
            ))

        for tag_match in INTERACTIVE_TAG_RE.finditer(line):
            cls_str = tag_match.group(1)
            if "focus-visible:" not in cls_str and "focus:" not in cls_str:
                findings.append(Finding(
                    severity="HIGH",
                    rule="require-focus-visible",
                    file=rel_path,
                    line=idx,
                    message="Élément interactif (<button>/<a>) avec classes Tailwind sans `focus-visible:`.",
                    snippet=line.strip()[:100],
                ))
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Tailwind Design System Pro Max")
    parser.add_argument("target", nargs="?", default=".", help="Dossier ou fichier à auditer")
    parser.add_argument("--json", action="store_true", help="Sortie JSON")
    args = parser.parse_args()

    root = Path(args.target).resolve()
    if not root.exists():
        print(f"Erreur : chemin introuvable -> {root}", file=sys.stderr)
        return 2

    files = [root] if root.is_file() else iter_target_files(root)
    findings: list[Finding] = []
    for path in files:
        rel_path = path.name if root.is_file() else str(path.relative_to(root))
        if path.suffix in CSS_EXTS:
            findings.extend(scan_css_file(path, rel_path))
        elif path.suffix in UI_EXTS:
            findings.extend(scan_ui_file(path, rel_path))

    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
        return 0

    if not findings:
        print(f"[OK] {len(files)} fichier(s) audité(s) : conforme au Design System Tailwind.")
        return 0

    print(f"[AUDIT TAILWIND] {len(findings)} point(s) sur {len(files)} fichier(s)\n")
    for f in findings:
        print(f"[{f.severity}] {f.rule} | {f.file}:{f.line}")
        print(f"  -> {f.message}")
        print(f"  -> {f.snippet}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
