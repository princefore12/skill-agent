from __future__ import annotations

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Cm, Pt, RGBColor


def _replace_xml_child(parent, xpath_tag: str, element) -> None:
    """Remplace un nœud XML OOXML existant afin de garantir l'idempotence."""
    existing = parent.xpath(xpath_tag)
    for node in existing:
        parent.remove(node)
    parent.append(element)


def _to_rgb(color: tuple[int, int, int] | str) -> RGBColor:
    """Convertit un tuple RGB ou une chaîne hexadécimale en RGBColor."""
    if isinstance(color, tuple) and len(color) == 3:
        return RGBColor(*color)
    hex_str = str(color).lstrip("#")
    if len(hex_str) == 6:
        return RGBColor(int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16))
    return RGBColor(30, 58, 138)


def _to_hex(color: tuple[int, int, int] | str) -> str:
    """Normalise une couleur en chaîne hexadécimale sans '#'."""
    if isinstance(color, tuple) and len(color) == 3:
        return f"{color[0]:02X}{color[1]:02X}{color[2]:02X}"
    return str(color).lstrip("#").upper()


def apply_callout_style(cell, accent_color: str = "1E3A8A", bg_color: str = "F8FAFC") -> None:
    """
    Transforme une cellule de tableau en 'Callout Box' stylisée :
    - Bordure gauche épaisse colorée
    - Fond très léger
    - Padding généreux
    """
    tcPr = cell._tc.get_or_add_tcPr()
    accent_hex = _to_hex(accent_color)
    bg_hex = _to_hex(bg_color)

    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{bg_hex}"/>')
    _replace_xml_child(tcPr, "w:shd", shd)

    # Bordure gauche uniquement (sz=24 => 3pt)
    tcBorders = parse_xml(f"""
        <w:tcBorders {nsdecls("w")}>
            <w:top w:val="none"/>
            <w:left w:val="single" w:sz="24" w:space="0" w:color="{accent_hex}"/>
            <w:bottom w:val="none"/>
            <w:right w:val="none"/>
        </w:tcBorders>
    """)
    _replace_xml_child(tcPr, "w:tcBorders", tcBorders)

    tcMar = parse_xml(f"""
        <w:tcMar {nsdecls("w")}>
            <w:top w:w="160" w:type="dxa"/>
            <w:bottom w:w="160" w:type="dxa"/>
            <w:left w:w="240" w:type="dxa"/>
            <w:right w:w="240" w:type="dxa"/>
        </w:tcMar>
    """)
    _replace_xml_child(tcPr, "w:tcMar", tcMar)


def add_callout_box(
    doc: docx.Document,
    text: str,
    title: str | None = None,
    border_color: str = "1E3A8A",
    bg_color: str = "F8FAFC",
):
    """
    Crée et insère un encadré Callout (tableau 1x1 sans bordures externes).
    Compatible avec l'interface documentée dans ANTIGRAVITY_BRAIN_MASTER.md.
    """
    table = doc.add_table(rows=1, cols=1)
    tblPr = table._tbl.tblPr
    borders = parse_xml(f"""
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="none"/><w:bottom w:val="none"/>
            <w:left w:val="none"/><w:right w:val="none"/>
            <w:insideH w:val="none"/><w:insideV w:val="none"/>
        </w:tblBorders>
    """)
    _replace_xml_child(tblPr, "w:tblBorders", borders)

    cell = table.cell(0, 0)
    apply_callout_style(cell, accent_color=border_color, bg_color=bg_color)

    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_together = True

    if title:
        run_title = paragraph.add_run(f"{title}\n")
        run_title.font.name = "Arial"
        run_title.font.bold = True
        run_title.font.size = Pt(11)
        run_title.font.color.rgb = _to_rgb(border_color)

    run_body = paragraph.add_run(text)
    run_body.font.name = "Arial"
    run_body.font.size = Pt(10.5)
    run_body.font.color.rgb = RGBColor(30, 41, 59)
    return table


def create_tufte_table(
    table,
    header_bg: str | None = None,
    line_color: str = "E2E8F0",
) -> None:
    """
    Applique le style Edward Tufte à un tableau python-docx :
    supprime toutes les bordures verticales et ne garde que de fines lignes horizontales.
    """
    tblPr = table._tbl.tblPr
    line_hex = _to_hex(line_color)
    borders = parse_xml(f"""
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="6" w:space="0" w:color="{line_hex}"/>
            <w:bottom w:val="single" w:sz="6" w:space="0" w:color="{line_hex}"/>
            <w:insideH w:val="single" w:sz="2" w:space="0" w:color="F1F5F9"/>
            <w:left w:val="none"/>
            <w:right w:val="none"/>
            <w:insideV w:val="none"/>
        </w:tblBorders>
    """)
    _replace_xml_child(tblPr, "w:tblBorders", borders)

    tblCellMar = parse_xml(f"""
        <w:tblCellMar {nsdecls("w")}>
            <w:top w:w="100" w:type="dxa"/>
            <w:bottom w:w="100" w:type="dxa"/>
            <w:left w:w="100" w:type="dxa"/>
            <w:right w:w="100" w:type="dxa"/>
        </w:tblCellMar>
    """)
    _replace_xml_child(tblPr, "w:tblCellMar", tblCellMar)

    if header_bg and len(table.rows) > 0:
        header_hex = _to_hex(header_bg)
        for cell in table.rows[0].cells:
            tcPr = cell._tc.get_or_add_tcPr()
            shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{header_hex}"/>')
            _replace_xml_child(tcPr, "w:shd", shd)
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.bold = True


def create_kpi_block(
    doc: docx.Document,
    metrics: list[tuple[str, str]],
    accent_color: tuple[int, int, int] | str = (30, 58, 138),
):
    """
    Crée un bloc de KPI géants sans bordure.
    metrics = [("42%", "CROISSANCE"), ("1.2M", "REVENUS")]
    """
    if not metrics:
        raise ValueError("metrics ne peut pas être vide")

    table = doc.add_table(rows=2, cols=len(metrics))
    tblPr = table._tbl.tblPr
    borders = parse_xml(f"""
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="none"/><w:bottom w:val="none"/>
            <w:left w:val="none"/><w:right w:val="none"/>
            <w:insideH w:val="none"/><w:insideV w:val="none"/>
        </w:tblBorders>
    """)
    _replace_xml_child(tblPr, "w:tblBorders", borders)

    rgb_accent = _to_rgb(accent_color)
    for idx, (val, label) in enumerate(metrics):
        cell_val = table.cell(0, idx)
        p_val = cell_val.paragraphs[0]
        p_val.paragraph_format.space_after = Pt(2)
        run_val = p_val.add_run(val)
        run_val.font.name = "Georgia"
        run_val.font.size = Pt(36)
        run_val.font.bold = True
        run_val.font.color.rgb = rgb_accent

        cell_lbl = table.cell(1, idx)
        p_lbl = cell_lbl.paragraphs[0]
        p_lbl.paragraph_format.space_before = Pt(0)
        p_lbl.paragraph_format.space_after = Pt(6)
        run_lbl = p_lbl.add_run(label.upper())
        run_lbl.font.name = "Arial"
        run_lbl.font.size = Pt(9)
        run_lbl.font.bold = True
        run_lbl.font.color.rgb = RGBColor(100, 116, 139)

    return table


def add_kpi_block(
    doc: docx.Document,
    number: str,
    label: str,
    accent_color: tuple[int, int, int] | str = (30, 58, 138),
):
    """Insère une carte KPI unique (alias compatible avec ANTIGRAVITY_BRAIN_MASTER.md)."""
    return create_kpi_block(doc, [(number, label)], accent_color=accent_color)


def add_executive_cover(
    doc: docx.Document,
    title: str,
    subtitle: str,
    author: str = "",
    date_str: str = "",
    accent_color: str = "1E3A8A",
) -> None:
    """
    Génère une page de garde asymétrique niveau cabinet de conseil,
    configure les marges généreuses (3.0 cm gauche/droite) et insère un saut de page.
    """
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(3.0)

    rgb_accent = _to_rgb(accent_color)

    p_eyebrow = doc.add_paragraph()
    p_eyebrow.paragraph_format.space_before = Pt(72)
    p_eyebrow.paragraph_format.space_after = Pt(8)
    r_eye = p_eyebrow.add_run("DOCUMENT EXÉCUTIF")
    r_eye.font.name = "Arial"
    r_eye.font.size = Pt(9.5)
    r_eye.font.bold = True
    r_eye.font.color.rgb = rgb_accent

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(14)
    p_title.paragraph_format.keep_with_next = True
    r_title = p_title.add_run(title)
    r_title.font.name = "Georgia"
    r_title.font.size = Pt(34)
    r_title.font.bold = True
    r_title.font.color.rgb = RGBColor(30, 41, 59)

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(36)
    r_sub = p_sub.add_run(subtitle)
    r_sub.font.name = "Arial"
    r_sub.font.size = Pt(14)
    r_sub.font.color.rgb = RGBColor(100, 116, 139)

    meta_parts = [part for part in (author, date_str) if part]
    if meta_parts:
        add_callout_box(doc, " · ".join(meta_parts), border_color=accent_color, bg_color="F8FAFC")

    doc.add_page_break()
