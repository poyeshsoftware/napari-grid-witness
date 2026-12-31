"""Replay a CSV report. Use only inputs from the four controls and check marks."""
import csv
from pathlib import Path
from argparse import ArgumentParser

import numpy as np

from napari_grid_witness import measure


def replay(path):
    with path.open(encoding="utf-8", newline="") as stream:
        entries = list(csv.DictReader(stream))
    if len(entries) < 5 or any(row["kind"] != ("control" if i < 4 else "check")
                               for i, row in enumerate(entries)):
        raise ValueError("Expected four controls followed by checks.")
    settings = {(int(r["interval_rows"]), int(r["interval_columns"]), float(r["limit_px"])) for r in entries}
    if len(settings) != 1:
        raise ValueError("Inconsistent settings.")
    rows, columns, limit = settings.pop()
    points = [(float(r["y"]), float(r["x"])) for r in entries]
    ids = [(int(r["row"]), int(r["column"])) for r in entries]
    if ids[:4] != [(0, 0), (0, columns), (rows, columns), (rows, 0)]:
        raise ValueError("Wrong control order.")
    report = measure(points[:4], rows, columns, ids[4:], points[4:])
    for name, actual in [("pred_y", report.predictions[:, 0]), ("pred_x", report.predictions[:, 1]),
                         ("dy", (report.observations - report.predictions)[:, 0]),
                         ("dx", (report.observations - report.predictions)[:, 1]),
                         ("distance_px", report.distances)]:
        np.testing.assert_allclose(actual, [float(r[name]) for r in entries[4:]], atol=1e-8, rtol=1e-10)
    np.testing.assert_array_equal(report.distances > limit, [int(r["above"]) for r in entries[4:]])
    print(path.name, report.summary(limit))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    for path in parser.parse_args().files:
        replay(path)
