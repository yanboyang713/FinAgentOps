"""Plot the cost-only reserved-GPU/API bill break-even sensitivity."""
from __future__ import annotations

import argparse
import csv
import html
import math
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    rows = list(csv.DictReader(args.summary.open(encoding="utf-8")))
    if not rows:
        raise ValueError("summary CSV is empty")
    horizon = min(int(row["executions"]) for row in rows)
    points = sorted((row for row in rows if int(row["executions"]) == horizon),
                    key=lambda row: int(row["workflow_frequency_per_hour"]))
    frequency = [int(row["workflow_frequency_per_hour"]) for row in points]
    gpu = [float(row["reserved_gpu_cost_per_workflow_usd"]) for row in points]
    mean_api = float(points[0]["mean_api_cost_per_workflow_usd"])
    median_api = float(points[0]["median_api_cost_per_workflow_usd"])
    hourly_rate = float(points[0]["reserved_gpu_cost_per_workflow_usd"])
    mean_be = hourly_rate / mean_api
    # For a fixed instance price, the median of rate/API is rate/median(API).
    median_be = hourly_rate / median_api

    width, height = 800, 480
    left, right, top, bottom = 100, 770, 65, 390
    ymin, ymax = .0005, 1.0
    x = lambda value: left + (math.log10(value) / 3) * (right - left)
    y = lambda value: bottom - (math.log10(value / ymin) / math.log10(ymax / ymin)) * (bottom - top)
    pieces = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
              '<rect width="100%" height="100%" fill="white"/>',
              '<style>text{font-family:Arial,sans-serif;fill:#222} .grid{stroke:#bbb;stroke-width:1;opacity:.35} .axis{stroke:#333;stroke-width:1.4}</style>',
              f'<text x="{width/2}" y="28" text-anchor="middle" font-size="17">Cost-only price amortization; quality and capacity not evaluated</text>']
    for tick in (1, 10, 100, 1000):
        xx = x(tick)
        pieces.append(f'<line class="grid" x1="{xx:.1f}" y1="{top}" x2="{xx:.1f}" y2="{bottom}"/>')
        pieces.append(f'<text x="{xx:.1f}" y="{bottom+23}" text-anchor="middle" font-size="12">{tick}</text>')
    for tick in (.001, .01, .1, 1.0):
        yy = y(tick)
        pieces.append(f'<line class="grid" x1="{left}" y1="{yy:.1f}" x2="{right}" y2="{yy:.1f}"/>')
        pieces.append(f'<text x="{left-12}" y="{yy+4:.1f}" text-anchor="end" font-size="12">${tick:g}</text>')
    pieces.extend([f'<line class="axis" x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}"/>',
                   f'<line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{bottom}"/>',
                   f'<text x="{(left+right)/2}" y="{height-18}" text-anchor="middle" font-size="13">Workflows per hour (reserved instance shared across arrivals)</text>',
                   f'<text x="23" y="{(top+bottom)/2}" transform="rotate(-90 23 {(top+bottom)/2})" text-anchor="middle" font-size="13">USD per workflow (log scale)</text>'])
    for val, color, dash in ((mean_be, "#15803d", "4 4"), (median_be, "#ea580c", "2 4")):
        xx = x(val)
        pieces.append(f'<line x1="{xx:.1f}" y1="{top}" x2="{xx:.1f}" y2="{bottom}" stroke="{color}" stroke-dasharray="{dash}" opacity=".6"/>')
    gpu_points = " ".join(f"{x(f):.1f},{y(c):.1f}" for f,c in zip(frequency,gpu))
    pieces.append(f'<polyline points="{gpu_points}" fill="none" stroke="#2563eb" stroke-width="2.5"/>')
    for f,c in zip(frequency,gpu):
        pieces.append(f'<circle cx="{x(f):.1f}" cy="{y(c):.1f}" r="3.5" fill="#2563eb"/>')
    pieces.append(f'<line x1="{left}" y1="{y(mean_api):.1f}" x2="{right}" y2="{y(mean_api):.1f}" stroke="#15803d" stroke-width="2"/>')
    pieces.append(f'<line x1="{left}" y1="{y(median_api):.1f}" x2="{right}" y2="{y(median_api):.1f}" stroke="#ea580c" stroke-width="2" stroke-dasharray="7 4"/>')
    legend = [("#2563eb", "Reserved L4 cost/workflow"), ("#15803d", "Mean observed API bill"), ("#ea580c", "Median observed API bill")]
    for i,(color,label) in enumerate(legend):
        yy=top+18+i*20
        pieces.append(f'<line x1="{right-190}" y1="{yy}" x2="{right-165}" y2="{yy}" stroke="{color}" stroke-width="2.5"/>')
        pieces.append(f'<text x="{right-158}" y="{yy+4}" font-size="11">{html.escape(label)}</text>')
    pieces.append('</svg>')
    output = args.output or args.summary.with_name("cost_break_even.svg")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(pieces) + "\n", encoding="utf-8")
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
