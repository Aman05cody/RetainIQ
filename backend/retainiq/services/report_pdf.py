"""Branded PDF rendering for the report worker. Headless and bounded."""

from io import BytesIO
from textwrap import wrap

from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure

PAGE_ROWS = 21
PALETTE = {"text": "#182138", "muted": "#485878", "accent": "#513DAD", "line": "#E9E5F4"}


def display(value, limit=92):
    if isinstance(value, float):
        return f"{value:,.5g}"
    if value is None:
        return "Unavailable"
    return str(value).replace("\n", " ").replace("\r", " ")[:limit]


def export_pdf(title, metadata, rows, columns, chart=None):
    """Write a provenance page and one or more readable table pages."""
    buffer = BytesIO()
    with PdfPages(buffer, metadata={"Title": title, "Author": "RetainIQ"}) as pdf:
        chunks = [rows[i : i + PAGE_ROWS] for i in range(0, len(rows), PAGE_ROWS)] or [[]]
        pages = 1 + len(chunks)

        def page(heading, number):
            figure = Figure(figsize=(8.27, 11.69), facecolor="white")
            figure.text(.08, .94, "RetainIQ", color=PALETTE["accent"], fontsize=14, weight="bold")
            figure.text(.08, .89, heading, color=PALETTE["text"], fontsize=21, weight="bold")
            figure.text(.08, .055, "Authorized workspace export", color=PALETTE["muted"], fontsize=9)
            figure.text(.92, .055, f"{number} / {pages}", ha="right", color=PALETTE["muted"], fontsize=9)
            return figure

        cover = page(title, 1)
        y = .83
        for label, value in metadata.items():
            cover.text(.08, y, label, color=PALETTE["accent"], fontsize=9, weight="bold")
            for line in wrap(display(value, 850), 90):
                y -= .021
                cover.text(.08, y, line, color=PALETTE["text"], fontsize=10, parse_math=False)
            y -= .045
        if chart and y > .41:
            ax = cover.add_axes([.25, .13, .66, .21])
            labels, values, unit = chart
            ax.barh(list(reversed(labels)), list(reversed(values)), color=PALETTE["accent"])
            ax.set_xlabel(unit, color=PALETTE["muted"], fontsize=8)
            ax.tick_params(labelsize=8)
            ax.spines[["top", "right"]].set_visible(False)
        pdf.savefig(cover)

        for idx, chunk in enumerate(chunks, 2):
            figure = page("Report detail", idx)
            if not chunk:
                figure.text(.08, .82, "No records matched this report scope.", color=PALETTE["muted"])
            else:
                count = max(len(columns), 1)
                width = .84 / count
                for j, field in enumerate(columns):
                    x = .08 + j * width
                    name = field.replace("_", " ").capitalize()
                    figure.text(x, .83, name[:max(11, 40 // count)], color=PALETTE["accent"], fontsize=8, weight="bold")
                    for i, row in enumerate(chunk):
                        cell = display(row.get(field), max(13, 108 // count))
                        figure.text(x, .80 - i * .033, cell, fontsize=7.5, color=PALETTE["text"], parse_math=False)
            pdf.savefig(figure)
    return buffer.getvalue()
