"""A small dock for napari. Projected lines belong to this widget, never to the source layers."""
from pathlib import Path

import napari
from napari.layers import Points
import numpy as np
from qtpy.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QLabel, QLineEdit,
    QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from .model import measure, parse_nodes, save_csv


def _pixels(layer):
    if layer.ndim != 2 or not np.allclose(
        [layer.data_to_world(p) for p in [(0, 0), (1, 0), (0, 1)]],
        [(0, 0), (1, 0), (0, 1)], rtol=0, atol=1e-8,
    ):
        raise ValueError("Use 2D Points layers at default pixel scale with no transforms.")
    return layer.data


class GridWidget(QWidget):
    """Select source marks and compute a fresh measurement on each run or export."""

    def __init__(self, napari_viewer: napari.Viewer):
        super().__init__()
        self.viewer = napari_viewer
        self.overlays = []
        self.layers = []
        self.controls = QComboBox()
        self.checks = QComboBox()
        self.nodes = QLineEdit()
        self.nodes.setPlaceholderText("1,1 1,7 4,4 7,1 7,7")
        self.rows, self.columns = QSpinBox(), QSpinBox()
        for spin in (self.rows, self.columns):
            spin.setRange(1, 64)
            spin.setValue(8)
        self.limit = QDoubleSpinBox()
        self.limit.setRange(0, 100000)
        self.limit.setValue(3)
        self.limit.setSuffix(" px")
        self.status = QLabel("Choose four corner marks, then draw the grid.")
        self.status.setWordWrap(True)
        self.status.setAccessibleName("Last measurement")
        layout = QVBoxLayout(self)
        help_text = QLabel("Mark the perimeter in order. The first edge spans columns. Use unscaled 2D pixels.")
        help_text.setWordWrap(True)
        layout.addWidget(help_text)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        layout.addLayout(form)
        for label, item in [
            ("Controls", self.controls), ("Row intervals", self.rows),
            ("Column intervals", self.columns), ("Check marks", self.checks),
            ("Row,col pairs", self.nodes), ("Flag above", self.limit),
        ]:
            form.addRow(label, item)
        for title, slot in [
            ("Refresh point layers", self.refresh), ("Draw and measure", self.draw),
            ("Save new CSV", self.export), ("Clear guides", self.clear),
        ]:
            button = QPushButton(title)
            button.clicked.connect(slot)
            layout.addWidget(button)
        layout.addWidget(QLabel("Last run · redraw after edits"))
        layout.addWidget(self.status)
        layout.addStretch()
        self.refresh()

    def refresh(self):
        chosen = []
        for offset, box in enumerate([self.controls, self.checks]):
            i = box.currentIndex() - offset
            chosen.append(self.layers[i] if 0 <= i < len(self.layers) else None)
        self.layers = [layer for layer in self.viewer.layers if isinstance(layer, Points)]
        for offset, (box, old) in enumerate(zip([self.controls, self.checks], chosen)):
            box.clear()
            if offset:
                box.addItem("Preview only")
            for layer in self.layers:
                box.addItem(layer.name)
            if old in self.layers:
                box.setCurrentIndex(self.layers.index(old) + offset)

    def evaluate(self):
        if self.viewer.dims.ndim != 2 or self.viewer.dims.ndisplay != 2:
            raise ValueError("Open a 2D view without stacks for this measurement.")
        i, j = self.controls.currentIndex(), self.checks.currentIndex() - 1
        if i < 0:
            raise ValueError("Add a Points layer with four controls, then refresh.")
        if i == j:
            raise ValueError("Use a separate Points layer for check marks.")
        for k in (i, j):
            if k >= 0 and self.layers[k] not in self.viewer.layers:
                raise ValueError("A layer was removed. Refresh and reselect the two layers.")
        nodes = parse_nodes(self.nodes.text())
        if (j < 0) != (not nodes):
            raise ValueError("Supply both check marks and row,column pairs, or neither.")
        return measure(_pixels(self.layers[i]), self.rows.value(), self.columns.value(),
                       nodes, () if j < 0 else _pixels(self.layers[j]))

    def clear(self):
        for layer in self.overlays:
            if layer in self.viewer.layers:
                self.viewer.layers.remove(layer)
        self.overlays.clear()
        self.status.setText("Guides cleared.")

    def draw(self):
        self.clear()
        try:
            result = self.evaluate()
            limit = self.limit.value()
            self.overlays.append(self.viewer.add_shapes(
                result.lines, shape_type="line", name="Projected grid",
                edge_width=0.9, edge_color="cyan", opacity=0.74,
            ))
            nonzero = result.distances > 1e-7
            if np.any(nonzero):
                lines = np.stack((result.predictions, result.observations), axis=1)[nonzero]
                self.overlays.append(self.viewer.add_shapes(
                    lines, shape_type="line", name="Offsets", edge_width=2,
                    edge_color=["orange" if d > limit else "white" for d in result.distances[nonzero]],
                ))
            for layer in self.overlays:
                layer.editable = False
            self.status.setText(result.summary(limit))
        except (ValueError, np.linalg.LinAlgError) as error:
            self.clear()
            self.status.setText(str(error))
            return None
        return result

    def export(self):
        result = self.draw()
        if result is None:
            return
        if not len(result.nodes):
            self.status.setText("Add independent check points before saving.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "New measurement", "offsets.csv", "CSV files (*.csv)")
        if not path:
            return
        try:
            save_csv(result, path, self.limit.value())
            self.status.setText("Saved " + Path(path).name)
        except FileExistsError:
            self.status.setText("File already exists. Choose a new name.")
        except (ValueError, OSError) as exc:
            self.status.setText(str(exc))
