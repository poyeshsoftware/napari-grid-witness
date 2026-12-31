"""Draw the per-node residual magnitude maps in a dependency-free SVG."""
import csv
from pathlib import Path


def gallery():
    items = ['<svg xmlns="http://www.w3.org/2000/svg" width="886" height="598" viewBox="0 0 886 598">',
             '<title>Landmark offsets on six calibration photographs</title>',
             '<desc>Four 6 by 9 maps show the distance in pixels for each check. '
             'C marks the fitted nodes. Two photographs gave no complete detection.</desc>',
             '<rect width="100%" height="100%" fill="#f3f5f2"/>',
             '<g font-family="system-ui, sans-serif" fill="#192d3d">',
             '<text x="21" y="35" font-size="21" font-weight="600">Where does the grid drift?</text>',
             '<text x="21" y="57" font-size="13">Offset in pixels · C = fitted control · detector order · each panel spans 5 × 8 intervals</text>']
    for i, index in enumerate([1, 2, 3, 6]):
        x, y = 20 + 430 * (i % 2), 80 + 228 * (i // 2)
        file = Path(__file__).parent / "reference" / f"left{index:02}.csv"
        items.append(f'<text x="{x}" y="{y+12}" font-size="15" font-weight="600">{file.stem}</text>')
        with file.open(encoding="utf-8") as fh:
            for d in csv.DictReader(fh):
                row, col = int(d["row"]), int(d["column"])
                xx, yy = x + 45 * col, y + 23 + 30 * row
                value = d["distance_px"]
                width = 43
                if not value:
                    color, label, ink = "#d5dadd", "C", "#344357"
                else:
                    v = float(value)
                    label = f"{v:.1f}"
                    color, ink = (("#cbe7df", "#173942") if v <= 2 else
                                  ("#f7cf8e", "#472d12") if v <= 4 else ("#884125", "#ffffff"))
                items.append(f'<rect x="{xx}" y="{yy}" width="{width}" height="28" rx="3" fill="{color}"/>')
                items.append(f'<text x="{xx+21}" y="{yy+19}" text-anchor="middle" fill="{ink}" font-size="13">{label}</text>')
    items += ['<text x="21" y="555" font-size="14">left04 and left05 · no complete detection. No residual assigned.</text>',
              '<text x="21" y="578" font-size="12">Labels rounded to 0.1 px. Colours use unrounded distances at 2 and 4 px.</text>',
              '</g></svg>']
    return "\n".join(items)


if __name__ == "__main__":
    Path(__file__).with_name("offsets.svg").write_text(gallery(), encoding="utf-8")
