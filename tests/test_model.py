import csv

import numpy as np
import pytest

from napari_grid_witness import measure, parse_nodes, save_csv
from napari_grid_witness.demo import demo

P = [(2, 1), (2, 9), (10, 9), (10, 1)]


def test_projective_truth_and_offset():
    # Project analytic planar coordinates, independently of the fitted transform.
    r, c = np.indices((6, 9))
    truth = np.stack((30 + 8*r - 2*c, 18 - 2*r + 6*c), axis=-1)
    truth = truth / (1 + r[..., None]*0.03 + c[..., None]*0.04)
    controls = truth[[0, 0, -1, -1], [0, -1, -1, 0]]
    test = measure(controls, 5, 8, [(2, 0), (3, 5)], [truth[2, 0], truth[3, 5]+[-3, 4]])
    np.testing.assert_allclose(test.grid, truth, atol=1e-10)
    np.testing.assert_allclose(test.distances, [0, 5], atol=1e-10)
    assert test.lines.shape == (15, 2, 2)
    assert "1 above 2 px" in test.summary(2)


def test_preview_is_not_a_pass(tmp_path):
    result = measure(P, 8, 8)
    assert "Preview only" in result.summary(2)
    with pytest.raises(ValueError):
        save_csv(result, tmp_path / "empty.csv", 2)
    assert not (tmp_path / "empty.csv").exists()


def test_bent_grid_and_export(tmp_path):
    _, c, p = demo()
    nodes = parse_nodes("1,1 1,7 4,4 7,1 7,7")
    result = measure(c[0], 8, 8, nodes, p[0])
    assert np.isclose(result.distances.max(), 6.)
    assert "1 above 3 px" in result.summary(3)
    path = tmp_path / "out.csv"
    save_csv(result, path, 3)
    with pytest.raises(FileExistsError):
        save_csv(result, path, 3)
    with path.open() as stream:
        values = list(csv.DictReader(stream))
    assert len(values) == 9
    assert [r["above"] for r in values[4:]] == list("00100")
    assert float(values[6]["dy"]) == pytest.approx(6)
    assert all(r["distance_px"] == "" for r in values[:4])


@pytest.mark.parametrize("bad", [P[:3], P + P[:1], P[:3]+[P[0]], [P[0], P[2], P[1], P[3]],
                                 [(0, 0), (0, 8), (2, 1), (8, 0)], P[1:]+[(np.nan, 0)]])
def test_bad_marks(bad):
    with pytest.raises(ValueError):
        measure(bad, 8, 8)


@pytest.mark.parametrize("nodes,obs", [
    ([(0, 0)], [(4, 2)]), ([(1, 1), (1, 1)], [(4, 2), (5, 3)]),
    ([(9, 1)], [(7, 9)]), ([(-1, 1)], [(7, 9)]), ([(2.7, 1)], [(5, 8)]),
    ([(2, 1)], [(np.inf, 9)]), ([(2, 1)], [P[1]]), ([(4, 4)], [])])
def test_invalid_checks(nodes, obs):
    with pytest.raises(ValueError):
        measure(P, 8, 8, nodes, obs)


def test_parser_and_axis_order():
    with pytest.raises(ValueError):
        parse_nodes("r1,c2")
    with pytest.raises(ValueError):
        measure(P, 0, 1)
    np.testing.assert_allclose(measure(P, 4, 8).grid[3, 1], (8, 2))
    np.testing.assert_allclose(measure(P[::-1], 4, 8).grid[1, 1], (8, 2))
