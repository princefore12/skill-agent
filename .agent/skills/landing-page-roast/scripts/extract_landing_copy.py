#!/usr/bin/env python3
"""
Extracteur de copywriting et d'éléments de conversion pour Landing Pages (HTML, JSX, TSX).
Extrait H1-H3, boutons/CTAs, liens, champs de formulaires, images sans alt et buzzwords.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from bs4 import BeautifulSoup

BUZZWORDS = [
    "révolutionnaire",
    "innovant",
    "synergie",
    "tout-en-un",
    "all-in-one",
    "next-gen",
    "nouvelle génération",
    "solution ultime",
    "boostez",
    "optimisez",
    "propulsé par l'ia",
    "dopé à l'ia",
    "seamless",
    "empower",
    "game-changer",
    "cutting-edge",
    "scalable",
]

PASSIVE_CTAS = {
    "en savoir plus",
    "learn more",
    "envoyer",
    "submit",
    "cliquer ici",
    "click here",
    "découvrir",
    "voir plus",
    "commencer",
    "get started",
}


def clean_text(raw: str) -> str:
    """Normalise les espaces et nettoie les expressions JSX simples."""
    cleaned = re.sub(r"\s+", " ", raw).strip()
    return cleaned


def extract_from_file(path: Path) -> dict:
    """Parse un fichier HTML/JSX/TSX et retourne l'inventaire CRO."""
    content = path.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(content, "html.parser")

    headings: list[dict[str, str]] = []
    for tag_name in ("h1", "h2", "h3"):
        for tag in soup.find_all(tag_name):
            txt = clean_text(tag.get_text(" ", strip=True))
            if txt:
                headings.append({"tag": tag_name, "text": txt})

    ctas: list[dict[str, str | bool]] = []
    for tag in soup.find_all(["button", "a"]):
        txt = clean_text(tag.get_text(" ", strip=True))
        if not txt:
            continue
        is_passive = txt.lower() in PASSIVE_CTAS
        ctas.append({
            "tag": tag.name,
            "text": txt,
            "href": str(tag.get("href", "")),
            "passive_cta_warning": is_passive,
        })

    # Fallback pour composants React <Button ...>Texte</Button>
    for match in re.finditer(r"<Button\b[^>]*>(.*?)</Button>", content, re.DOTALL):
        txt = clean_text(re.sub(r"<[^>]+>", " ", match.group(1)))
        if txt:
            ctas.append({
                "tag": "Button",
                "text": txt,
                "href": "",
                "passive_cta_warning": txt.lower() in PASSIVE_CTAS,
            })

    inputs: list[dict[str, str]] = []
    for inp in soup.find_all(["input", "textarea", "select"]):
        inputs.append({
            "tag": inp.name,
            "type": str(inp.get("type", "text")),
            "name": str(inp.get("name", "")),
            "placeholder": str(inp.get("placeholder", "")),
        })

    images_missing_alt: list[str] = []
    for img in soup.find_all("img"):
        alt = str(img.get("alt", "")).strip()
        if not alt:
            images_missing_alt.append(str(img.get("src", "<sans src>")))

    full_text_lower = clean_text(soup.get_text(" ", strip=True)).lower()
    detected_buzzwords = [bw for bw in BUZZWORDS if bw in full_text_lower]

    return {
        "file": str(path),
        "headings": headings,
        "ctas": ctas,
        "form_fields_count": len(inputs),
        "form_fields": inputs,
        "images_missing_alt": images_missing_alt,
        "detected_buzzwords": detected_buzzwords,
    }


def collect_files(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    exts = {".html", ".htm", ".tsx", ".jsx"}
    skip = {"node_modules", ".next", "dist", "build", ".git"}
    return sorted(
        p for p in target.rglob("*")
        if p.is_file() and p.suffix in exts and not any(s in p.parts for s in skip)
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Extraction CRO pour Landing Page Roast")
    parser.add_argument("target", help="Fichier HTML/JSX/TSX ou dossier cible")
    parser.add_argument("--json", action="store_true", help="Sortie au format JSON")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.exists():
        print(f"Erreur : cible introuvable -> {target}", file=sys.stderr)
        return 2

    files = collect_files(target)
    reports = [extract_from_file(f) for f in files]

    if args.json:
        print(json.dumps(reports, indent=2, ensure_ascii=False))
        return 0

    for rep in reports:
        print(f"=== {rep['file']} ===")
        print(f"Titres ({len(rep['headings'])}) :")
        for h in rep["headings"]:
            print(f"  - [{h['tag'].upper()}] {h['text']}")
        print(f"CTAs / Liens ({len(rep['ctas'])}) :")
        for c in rep["ctas"]:
            flag = " [PASSIF !]" if c["passive_cta_warning"] else ""
            print(f"  - <{c['tag']}> {c['text']}{flag}")
        print(f"Champs formulaire : {rep['form_fields_count']}")
        print(f"Images sans alt : {len(rep['images_missing_alt'])}")
        print(f"Buzzwords détectés : {', '.join(rep['detected_buzzwords']) or 'Aucun'}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
