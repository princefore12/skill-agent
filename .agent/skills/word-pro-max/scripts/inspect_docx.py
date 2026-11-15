#!/usr/bin/env python3
"""
Linter QA pour documents Word (.docx) générés avec word-pro-max.
Vérifie :
1. Absence de doubles sauts de ligne (\n\n) utilisés pour l'espacement
2. Présence de keep_with_next = True sur les titres (Heading 1..3)
3. Respect du style Edward Tufte (absence de bordures verticales w:insideV non nulles)
4. Marges généreuses (>= 2.0 cm)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
import docx
from docx.oxml.ns import qn


def check_docx(path: Path) -> list[str]:
    """Inspecte un fichier .docx et retourne la liste des anomalies détectées."""
    document = docx.Document(str(path))
    issues: list[str] = []

    # 1. Marges des sections
    for idx, sec in enumerate(document.sections, start=1):
        left_cm = sec.left_margin.cm if sec.left_margin else 0
        right_cm = sec.right_margin.cm if sec.right_margin else 0
        if left_cm < 2.0 or right_cm < 2.0:
            issues.append(
                f"[MARGES] Section {idx} : marges latérales trop étroites ({left_cm:.1f}cm / {right_cm:.1f}cm < 2.0cm)."
            )

    # 2. Paragraphes : \n\n et keep_with_next sur les titres
    consecutive_empty = 0
    for idx, p in enumerate(document.paragraphs, start=1):
        text = p.text
        if "\n\n" in text:
            issues.append(f"[ESPACEMENT] Paragraphe {idx} contient '\\n\\n' : utilise space_after = Pt(6).")

        has_page_break = bool(p._element.xpath(".//w:br[@w:type='page']"))
        if not text.strip() and not has_page_break:
            consecutive_empty += 1
            if consecutive_empty >= 2:
                issues.append(f"[ESPACEMENT] Paragraphes vides consécutifs autour du paragraphe {idx}.")
        else:
            consecutive_empty = 0

        style_name = p.style.name if p.style else ""
        if style_name in {"Heading 1", "Heading 2", "Heading 3"}:
            if not p.paragraph_format.keep_with_next:
                issues.append(
                    f"[ORPHELIN] {style_name} au paragraphe {idx} ('{text[:40]}') n'a pas keep_with_next=True."
                )

    # 3. Tableaux : vérifier que insideV != single/thick (tolérer les callouts 1x1)
    for t_idx, table in enumerate(document.tables, start=1):
        if len(table.rows) <= 1 and len(table.columns) <= 1:
            continue
        tblPr = table._tbl.tblPr
        borders = tblPr.xpath("w:tblBorders")
        if not borders:
            issues.append(f"[TABLEAU] Tableau {t_idx} sans style Tufte explicite (bordures par défaut probables).")
            continue
        inside_v = borders[0].find(qn("w:insideV"))
        if inside_v is not None and inside_v.get(qn("w:val")) not in {"none", "nil"}:
            issues.append(f"[TABLEAU] Tableau {t_idx} possède des bordures verticales (anti-Tufte).")

    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Linter QA Word Pro Max (.docx)")
    parser.add_argument("docx_path", help="Chemin du fichier .docx à contrôler")
    args = parser.parse_args()

    path = Path(args.docx_path).resolve()
    if not path.exists():
        print(f"Erreur : fichier introuvable -> {path}", file=sys.stderr)
        return 2

    issues = check_docx(path)
    if not issues:
        print(f"[OK] {path.name} est 100 % conforme aux règles Word Pro Max.")
        return 0

    print(f"[INSPECT DOCX] {len(issues)} anomalie(s) dans {path.name} :\n")
    for issue in issues:
        print(f"  - {issue}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
