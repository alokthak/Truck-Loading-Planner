"""Render median exact-search expansions as a dependency-free SVG."""

from html import escape
from math import ceil, log10


def write_plot(path, rows):
    colors = {"ucs": "#ac5521", "astar-release": "#5b537f", "astar-slots": "#2467a4"}
    series = [row for row in rows if row["algorithm"] in colors]
    labels = tuple(dict.fromkeys(row["scenario"] for row in series))
    limit = max(1, ceil(log10(max(float(row["median_expanded"]) for row in series))))

    def x(value):
        return 190 + 475 * log10(value) / limit

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 415" role="img">',
        '<title>Median nodes expanded by exact planners</title>',
        '<rect width="760" height="415" fill="#fff"/>',
        '<g font-family="sans-serif" font-size="14" fill="#243348">',
        '<text x="380" y="28" text-anchor="middle" font-size="18">Median nodes expanded by exact planners</text>',
    ]
    for power in range(limit + 1):
        position = x(10**power)
        parts.append(f'<path d="M{position},56 V326" stroke="#d9e1e8"/>')
        parts.append(f'<text x="{position}" y="350" text-anchor="middle">{10**power:,}</text>')
    for index, label in enumerate(labels):
        middle = 76 + 38 * index
        parts.append(f'<text x="175" y="{middle + 4}" text-anchor="end">{escape(label)}</text>')
        for offset, row in enumerate(row for row in series if row["scenario"] == label):
            count = float(row["median_expanded"])
            color = colors[row["algorithm"]]
            end, y = x(count), middle - 10 + 10 * offset
            parts.append(f'<path d="M190,{y} H{end}" stroke="{color}" stroke-width="6"/>')
            parts.append(f'<circle cx="{end}" cy="{y}" r="3.5" fill="{color}"><title>{count:g}</title></circle>')
    parts.append('<text x="415" y="372" text-anchor="middle">Nodes expanded (log scale)</text>')
    for index, (algorithm, color) in enumerate(colors.items()):
        x_legend = 245 + 123 * index
        parts.append(f'<circle cx="{x_legend}" cy="394" r="4" fill="{color}"/>')
        parts.append(f'<text x="{x_legend + 10}" y="399">{algorithm}</text>')
    parts.append("</g></svg>")
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")
