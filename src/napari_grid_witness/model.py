"""Planar projection in (row, column) coordinates. Only the four controls enter the fit."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
import re

import numpy as np


def parse_nodes(text: str) -> list[tuple[int, int]]:
    """Parse row,column pairs in the same order as a points layer."""
    parts = text.split()
    if any(not re.fullmatch(r"[0-9]{1,2},[0-9]{1,2}", s) for s in parts):
        raise ValueError("Use row,column pairs separated by spaces, e.g. 1,1 2,3.")
    return [tuple(map(int, s.split(","))) for s in parts]


@dataclass(frozen=True)
class Measurement:
    grid: np.ndarray
    controls: np.ndarray
    nodes: np.ndarray
    observations: np.ndarray
    predictions: np.ndarray

    @property
    def distances(self):
        return np.linalg.norm(self.observations - self.predictions, axis=1)

    @property
    def lines(self):
        """Straight segments for every grid line, two endpoints each."""
        return np.concatenate([self.grid[:, [0, -1]], self.grid[[0, -1]].swapaxes(0, 1)])

    def summary(self, limit: float) -> str:
        if not np.isfinite(limit) or limit < 0:
            raise ValueError("Use a finite nonnegative tolerance.")
        d = self.distances
        if not len(d):
            return "Preview only. Add independent points to measure offsets."
        i = int(d.argmax())
        r, c = self.nodes[i]
        return (
            f"{len(d)} checks · median {np.median(d):.2f} px · "
            f"RMS {np.sqrt(np.mean(d**2)):.2f} px\n"
            f"Largest {d[i]:.2f} px at {r},{c}. "
            f"{int((d > limit).sum())} above {limit:g} px."
        )


def _points(data, n, label):
    a = np.array(data, dtype=float, copy=True)
    if n == 0 and a.shape == (0,):
        a = a.reshape(0, 2)
    if a.shape != (n, 2) or not np.isfinite(a).all() or np.max(np.abs(a), initial=0) > 1e8:
        raise ValueError(f"{label} needs {n} finite 2D marks within ±100 million pixels.")
    return a


def _project(controls, rows, columns):
    origin = controls.mean(axis=0)
    scale = np.max(np.abs(controls - origin))
    if scale < 1e-6:
        raise ValueError("Move the four corners apart.")
    q = (controls - origin) / scale
    edge = np.roll(q, -1, axis=0) - q
    a, b = edge.T
    turn = a * np.roll(b, -1) - b * np.roll(a, -1)
    if not ((turn > 1e-6).all() or (turn < -1e-6).all()):
        raise ValueError("Mark four distinct corners around a convex perimeter in order.")
    unit = np.array([[0, 0], [0, 1], [1, 1], [1, 0]], dtype=float)
    matrix, target = [], []
    for (r, c), (y, x) in zip(unit, q):
        matrix.extend([[r, c, 1., 0., 0., 0., -r*y, -c*y],
                       [0., 0., 0., r, c, 1., -r*x, -c*x]])
        target.extend([y, x])
    if np.linalg.cond(matrix) > 1e8:
        raise ValueError("Unstable projection. Choose better separated corners.")
    transform = np.append(np.linalg.solve(matrix, target), 1.).reshape(3, 3)
    y, x = np.indices((rows + 1, columns + 1))
    projected = np.stack((y / rows, x / columns, np.ones_like(y)), axis=-1) @ transform.T
    if projected[..., 2].min() < 1e-6:
        raise ValueError("Unstable perspective. Choose a less oblique view.")
    return origin + scale * projected[..., :2] / projected[..., 2:]


def measure(controls, rows: int, columns: int, nodes=(), observations=()) -> Measurement:
    """Map controls to a grid with rows × columns intervals and measure independent marks."""
    for size in (rows, columns):
        if type(size) is not int or not 1 <= size <= 64:
            raise ValueError("Use 1 to 64 whole intervals on each axis.")
    corners = _points(controls, 4, "Control layer")
    indexes = np.asarray(nodes)
    if indexes.shape == (0,):
        indexes = np.empty((0, 2), dtype=int)
    if (indexes.ndim != 2 or indexes.shape[1] != 2 or len(indexes) > 4096
            or indexes.dtype.kind not in "iu" or (indexes < 0).any()
            or (indexes > [rows, columns]).any()):
        raise ValueError("Use up to 4096 integer pairs inside the grid, starting at zero.")
    indexes = indexes.astype(int)
    coords = set(map(tuple, indexes))
    if len(coords) != len(indexes) or coords & {(0, 0), (0, columns), (rows, columns), (rows, 0)}:
        raise ValueError("Each check needs a unique grid node distinct from the four controls.")
    obs = _points(observations, len(indexes), "Check layer")
    if len(np.unique(np.vstack([corners, obs]), axis=0)) < 4 + len(obs):
        raise ValueError("Duplicate pixel positions. Use a separate mark for each check.")
    grid = _project(corners, rows, columns)
    predictions = grid[indexes[:, 0], indexes[:, 1]]
    for arr in [grid, corners, indexes, obs, predictions]:
        arr.flags.writeable = False
    return Measurement(grid, corners, indexes, obs, predictions)


def save_csv(result: Measurement, filename: str | Path, limit: float) -> None:
    """Write all controls and observations. Never overwrite an existing report."""
    result.summary(limit)
    path = Path(filename)
    if not len(result.nodes):
        raise ValueError("A preview without check points cannot be exported.")
    if path.suffix.lower() != ".csv":
        raise ValueError("Use a new file name ending in .csv.")
    rows, cols = (n - 1 for n in result.grid.shape[:2])
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["kind", "interval_rows", "interval_columns", "row", "column", "y", "x",
                         "pred_y", "pred_x", "dy", "dx", "distance_px", "limit_px", "above"])
        corners = [(0, 0), (0, cols), (rows, cols), (rows, 0)]
        for node, pos in zip(corners, result.controls):
            writer.writerow(["control", rows, cols, *node, *pos, "", "", "", "", "", limit, ""])
        for node, pos, pred, d in zip(result.nodes, result.observations, result.predictions, result.distances):
            writer.writerow(["check", rows, cols, *node, *pos, *pred, *(pos - pred), d, limit, int(d > limit)])
