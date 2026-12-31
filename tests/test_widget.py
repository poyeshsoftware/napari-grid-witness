import napari
import pytest
from qtpy.QtWidgets import QFileDialog

from napari_grid_witness.widget import GridWidget


@pytest.fixture
def study(qtbot):
    v = napari.Viewer(show=False)
    try:
        v.open_sample("napari-grid-witness", "bent")
        w = GridWidget(v)
        qtbot.addWidget(w)
        yield w, v
    finally:
        v.close()


def test_repeated_draw_and_save(study, monkeypatch, tmp_path):
    w, v = study
    assert len(w.draw().nodes) == 0
    assert len(v.layers) == 4
    w.checks.setCurrentText("Five checks")
    w.nodes.setText("1,1 1,7 4,4 7,1 7,7")
    result = w.draw()
    assert len(result.nodes) == 5
    assert len(v.layers) == 5
    assert "6.00 px" in w.status.text()
    assert "1 above 3 px" in w.status.text()
    name = tmp_path / "demo.csv"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(name), "csv"))
    w.export()
    assert name.is_file()
    w.export()
    assert "already exists" in w.status.text()
    assert len(v.layers) == 5
    w.clear()
    assert len(v.layers) == 3


def test_transformed_and_removed(study):
    w, v = study
    v.layers["Four controls"].scale = (2, 2)
    assert w.draw() is None
    assert "default pixel scale" in w.status.text()
    v.layers.remove(v.layers["Four controls"])
    assert w.draw() is None
    assert "removed" in w.status.text()


def test_registered_widget(study):
    _, v = study
    _, widget = v.window.add_plugin_dock_widget("napari-grid-witness", "Check a projected grid")
    assert isinstance(widget, GridWidget)
    assert widget.viewer.layers["Four controls"].name == v.layers["Four controls"].name
    assert widget.draw() is not None
