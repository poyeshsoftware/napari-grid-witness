"""Reproduce the six calibration runs using local files. No images are distributed or fetched."""
from pathlib import Path
from hashlib import sha256
import argparse

import cv2
import numpy as np

from napari_grid_witness import measure, save_csv


def run(folder, dest):
    expected = Path(__file__).with_name("images.sha256").read_text().splitlines()
    for entry in expected:
        digest, name = entry.split()
        path = folder / name
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{name} differs from the reference file")
        data = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        ok, corners = cv2.findChessboardCornersSB(data, (9, 6))
        if not ok:
            print(name, "No complete detection")
            continue
        # OpenCV returns x,y. Grid Witness expects y,x.
        marks = corners.reshape(6, 9, 2)[:, :, ::-1]
        control = marks[[0, 0, 5, 5], [0, 8, 8, 0]]
        nodes = [(i, j) for i in range(6) for j in range(9)
                 if i not in (0, 5) or j not in (0, 8)]
        result = measure(control, 5, 8, nodes, marks[tuple(np.array(nodes).T)])
        print(name, result.summary(2))
        save_csv(result, dest / (path.stem + ".csv"), 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=False)
    run(args.folder, args.destination)
