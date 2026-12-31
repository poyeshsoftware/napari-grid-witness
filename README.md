# Grid Witness for napari

You digitize a printed grid and click its four corners. The projected frame appears to fit perfectly. Halfway down the sheet, the predicted intersections drift across the marks. How large is the error, and is it concentrated along one edge?

Grid Witness fits a planar projective transformation to four control points and draws a guide over your image. A separate set of check points measures the displacement at known intersections. Only the controls enter the fit. Save the original coordinates and the residuals in one CSV so another person can reproduce your result without the image.

Use it for photographing calibration targets, checking a scanned data sheet or teaching planar registration. The synthetic example and [six-photo exercise](https://github.com/poyeshsoftware/napari-grid-witness/tree/main/examples) include a deliberately warped target, real checkerboard observations, two failed detections and a way to replay each successful report.

## Install from source

The release targets a desktop Python environment with a working napari Qt backend. The test environment used Python 3.12, napari 0.10.1 and PyQt6. Start with a new virtual environment if your existing napari installation uses another Qt binding. There is no need to change a working installation just to run the numerical examples.

```sh
git clone --branch v0.1.0 --depth 1 https://github.com/poyeshsoftware/napari-grid-witness.git
cd napari-grid-witness
python -m venv .venv
. .venv/bin/activate
python -m pip install "napari[pyqt6]" .
napari
```

On Windows use the activation script under .venv/Scripts. If you already have napari and Qt, activate the environment containing napari and install the checkout with `python -m pip install .`. Restart the viewer after installation. Run `npe2 validate napari-grid-witness` in the same environment if the menu entry is missing.

## Start with a known answer

1. Under **File → Open Sample**, choose **Grid Witness** and **Bent grid with five check marks**. Open **Plugins → Grid Witness → Check a projected grid**. Menus can group a single entry under the plugin name directly.
2. Select **Four controls**, set both interval counts to 8, leave the check selector on **Preview only** and leave the pair field empty. If you opened the plugin first, press **Refresh point layers**.
3. Choose **Draw and measure**. The cyan boundary hits all four corners. At the horizontal centre the printed pattern curves away from the straight guides. A preview has no error score.
4. Choose **Five checks** and enter `1,1 1,7 4,4 7,1 7,7` in the pair field. Set **Flag above** to 3 px and draw again.
5. Expect a median of **2.30 px**, RMS of **3.38 px** and a maximum of **6.00 px** at node **4,4**. One point exceeds 3 px. Zoom into the middle to inspect its orange segment. The others have shorter white segments.
6. Save a new CSV. Four control rows have blank error fields. The five check rows have signed differences. Use **Clear guides** to remove this panel's overlays while keeping the source image and marks.

The analytic displacement is six times the sine of π multiplied by the fractional column position. At one eighth of the width the expected displacement is about 2.296 px. At half width it is exactly 6 px. The sample contains continuous coordinates over a rasterized drawing. A person clicking pixel centres will get slightly different answers.

## Use your own image

Use a single flat two-dimensional image in unscaled pixel coordinates. Do not mix in a volume, a physically scaled image or layers with different transforms. The plugin checks the point layers. You must check the underlying image. A pixel here is one unit in napari data coordinates, irrespective of zoom or monitor density.

1. Make a **Points** layer. Click four distinct intersections in perimeter order. The first is (0,0), the second is (0,C), the third is (R,C) and the last is (R,0). The first edge defines increasing columns. Both winding directions work. A crossed or concave frame is rejected.
2. Enter the number of **intervals** between intersections. A target with six marked rows and nine marked columns has 5 by 8 intervals. For a full 8 by 8 board framed at its outer border use 8 and 8.
3. Before looking at the guide, mark several other intersections in a second Points layer. Include both edges and interior features. Record their known row and column in click order. Keeping these marks independent makes the comparison more informative.
4. Refresh the selectors, choose your layers and enter the matching pairs. The units are integer node indices, starting at zero. Separate pairs by spaces. No control may appear again as a check. A wrong correspondence can look like an enormous image error.
5. Draw, inspect each discrepancy and save under a fresh name. The display is a snapshot. Redraw after edits. Saving recomputes from the current layers and refuses to replace an existing report.

Use a consistent orientation and retain the original image, annotation procedure and capture conditions privately. Put the tolerance in your protocol before comparing samples. The default 3 px is only a teaching example.

## What the numbers say

Grid Witness maps a unit rectangle to the four observed corners using eight fitted coefficients. It recentres and scales the observed coordinates for the linear solve, projects the lattice and subtracts each prediction from the observed point. The signed differences are positive down and right on an ordinary unrotated image. Distance is the Euclidean length of that difference. RMS is the square root of the mean squared distance over the check points.

The offset overlay is drawn at actual length. Values up to the tolerance use white and larger values use orange. Zero-length or numerically negligible segments at or below 0.0000001 px are omitted from the drawing. The CSV retains full floating-point values, with an above flag for a strict greater-than test. Near zero, allow for numerical precision.

Limits cover 1 to 64 intervals per axis, up to 4096 checks and finite input coordinates within 100 million units of zero. The converter rejects nearly singular arrangements. A numerically acceptable result can still be a poor model of a bent sheet or a wide-angle lens. This diagnostic cannot distinguish lens distortion, print distortion, parallax, imprecise clicks or a bad node assignment by itself. It does not estimate a camera model or provide physical units.

## Use the same calculation in Python

```python
from napari_grid_witness import measure, save_csv

controls = [(0, 0), (0, 240), (120, 240), (120, 0)]
observed = [(33, 36), (90, 200)]
result = measure(controls, rows=4, columns=6,
                 nodes=[(1, 1), (3, 5)], observations=observed)
print(result.summary(limit=2))
save_csv(result, "first-run.csv", limit=2)
```

At the first mark the predicted location is (30,40). The offset is (3,−4) and its length is 5 pixels. The second mark is on the predicted intersection. The median is 2.50 pixels. Running the save line twice with the same name raises FileExistsError.

## Privacy and support

The plugin reads only coordinates and viewer geometry for its measurement. It sends nothing over the network. A report contains all annotation coordinates, dimensions, tolerance and the computed results. It omits filenames and image pixels. Consider whether coordinates themselves are sensitive before sharing them. Keep reports together with a record of the software version. Check for an incomplete file if your storage fills during export.

Install the test extra with `python -m pip install ".[test]"` and run `python -m pytest -q`. The numerical tests can run separately with `python -m pytest tests/test_model.py -q`. The Qt tests use a genuine napari viewer, plugin discovery, the sample, repeated redraws, missing layers and file protection. Run them with a working Qt display. The release was exercised on macOS using a hidden viewer. No multi-platform or human observer study is claimed.

Report a minimal case to the [issue tracker](https://github.com/poyeshsoftware/napari-grid-witness/issues) with your napari and Qt versions, the four controls and two synthetic check points. Avoid uploading identifiable images.

Poyesh Software maintains this MIT-licensed project. AI tools assisted with implementation, documentation and testing.
