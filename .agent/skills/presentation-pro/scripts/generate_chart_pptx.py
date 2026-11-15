#!/usr/bin/env python3
"""
Moteur Graphique PowerPoint (style Edward Tufte / McKinsey) pour presentation-pro.
Génère des graphiques natifs python-pptx sans quadrillage parasite, sans légende superflue,
avec barres neutres en gris et mise en exergue de la métrique clé par la couleur d'accent.
"""

from __future__ import annotations

from typing import Sequence
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_DATA_LABEL_POSITION
from pptx.util import Inches, Pt


def _parse_rgb(hex_color: str) -> RGBColor:
    cleaned = hex_color.lstrip("#")
    return RGBColor(int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))


def _style_tufte_chart(
    slide,
    chart_type: XL_CHART_TYPE,
    categories: Sequence[str],
    values: Sequence[float],
    *,
    series_name: str = "Valeur",
    left_in: float = 0.8,
    top_in: float = 1.8,
    width_in: float = 11.7,
    height_in: float = 4.6,
    highlight_index: int | None = None,
    accent_hex: str = "00A1FF",
    neutral_hex: str = "A8B1C7",
    text_hex: str = "454E63",
    value_format: str = "#,##0",
):
    """Construit et stylise un graphique natif python-pptx selon le ratio Data-Ink de Tufte."""
    if len(categories) != len(values) or not categories:
        raise ValueError("categories et values doivent avoir la même taille non nulle.")

    chart_data = CategoryChartData()
    chart_data.categories = list(categories)
    chart_data.add_series(series_name, tuple(values))

    graphic_frame = slide.shapes.add_chart(
        chart_type,
        Inches(left_in),
        Inches(top_in),
        Inches(width_in),
        Inches(height_in),
        chart_data,
    )
    chart = graphic_frame.chart
    chart.has_legend = False
    chart.has_title = False

    plot = chart.plots[0]
    plot.gap_width = 85
    plot.has_data_labels = True
    data_labels = plot.data_labels
    data_labels.position = XL_DATA_LABEL_POSITION.OUTSIDE_END
    data_labels.number_format = value_format
    data_labels.font.name = "Arial"
    data_labels.font.size = Pt(12)
    data_labels.font.color.rgb = _parse_rgb(text_hex)

    # Suppression du quadrillage et des axes superflus pour maximiser le Data-Ink Ratio
    val_axis = chart.value_axis
    val_axis.has_major_gridlines = False
    val_axis.has_minor_gridlines = False
    val_axis.visible = False

    cat_axis = chart.category_axis
    cat_axis.has_major_gridlines = False
    cat_axis.tick_labels.font.name = "Arial"
    cat_axis.tick_labels.font.size = Pt(12)
    cat_axis.tick_labels.font.color.rgb = _parse_rgb(text_hex)

    # Si aucun index mis en avant n'est précisé, accentuer automatiquement la valeur maximale
    target_idx = highlight_index if highlight_index is not None else max(range(len(values)), key=lambda i: values[i])

    accent_rgb = _parse_rgb(accent_hex)
    neutral_rgb = _parse_rgb(neutral_hex)
    series = plot.series[0]
    for idx, point in enumerate(series.points):
        fill = point.format.fill
        fill.solid()
        fill.fore_color.rgb = accent_rgb if idx == target_idx else neutral_rgb
        point.format.line.fill.background()

    return graphic_frame


def add_tufte_column_chart(
    slide,
    categories: Sequence[str],
    values: Sequence[float],
    **kwargs,
):
    """Ajoute un histogramme vertical (COLUMN_CLUSTERED) épuré Tufte sur une slide."""
    return _style_tufte_chart(
        slide,
        XL_CHART_TYPE.COLUMN_CLUSTERED,
        categories,
        values,
        **kwargs,
    )


def add_tufte_bar_chart(
    slide,
    categories: Sequence[str],
    values: Sequence[float],
    **kwargs,
):
    """Ajoute un graphique en barres horizontales (BAR_CLUSTERED) épuré Tufte sur une slide."""
    return _style_tufte_chart(
        slide,
        XL_CHART_TYPE.BAR_CLUSTERED,
        categories,
        values,
        **kwargs,
    )
