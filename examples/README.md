# When four correct corners are not enough

This exercise separates the fit from the observations used to judge it. The source photographs come from the [OpenCV 4.12.0 sample collection](https://github.com/opencv/opencv/tree/4.12.0/samples/data). They are not bundled. You can work entirely from the small coordinate reports in this folder.

## Inspect the evidence

![Maps for left01, left02, left03 and left06. The largest displacement is near the centre of left03. Two further photographs had no complete detection.](offsets.svg)

Each panel is in detector order. C marks the corner controls, whose offsets are excluded. Rows are counted from zero at the first returned corner. A grid can be rotated in the original photograph. The map shows node order rather than the physical orientation of the camera.

| Frame | Complete detection | Median px | RMS px | Maximum px | More than 2 px |
|---|---|---:|---:|---:|---:|
| [left01](reference/left01.csv) | Yes | 1.80 | 1.98 | 3.25 | 19 of 50 |
| [left02](reference/left02.csv) | Yes | 2.13 | 2.26 | 3.22 | 29 of 50 |
| [left03](reference/left03.csv) | Yes | 3.33 | 3.79 | 6.09 | 44 of 50 |
| left04 | No | — | — | — | — |
| left05 | No | — | — | — | — |
| [left06](reference/left06.csv) | Yes | 2.79 | 3.13 | 5.20 | 32 of 50 |

Four frames supplied 200 check observations. No complete grid was detected for two frames in this run. Assigning zero distance to either failure would make performance look better. The results describe these six frames and one detector configuration. There is no ground-truth camera calibration here. Detector features from the same image may share systematic errors.

**Question.** How could the four corners agree while a check in the middle misses by six pixels? The fitted transform is constrained to pass through the controls. Try the [synthetic case](reference/bent.csv). You know the pattern is bent because you can inspect the function that generated it. On a photograph the same residual might have a very different cause.

## Reproduce the calculation without the photos

From the checkout root, after installation, run the replay and optional map generator.

```sh
python examples/replay.py examples/reference/*.csv
python examples/map_errors.py
```

The replay uses only the controls, interval counts, check indices and observed positions to recompute the predictions. It compares all resulting numeric fields and flags to the reference. It checks consistency, with no claim of authenticating the input. The map generator rewrites examples/offsets.svg from the four photo reports.

To repeat the detection stage, obtain left01.jpg through left06.jpg from the collection linked above. Keep the filenames and respect the [upstream licence](https://github.com/opencv/opencv/blob/4.12.0/LICENSE). Save the files in an empty local folder. The script compares the six source files against [the recorded hashes](images.sha256). Install the headless binding in an isolated environment, avoiding other OpenCV wheels in that environment.

```sh
python -m pip install opencv-python-headless==5.1.0.95
python examples/check_photos.py /path/to/your/folder rerun-01
```

Use a new output directory. The script reads grayscale images, runs OpenCV's [findChessboardCornersSB](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html) on nine by six inner corners, converts (x,y) to (y,x) and holds out every node except the four extremes. Each complete grid therefore spans five row intervals and eight column intervals. Numerical results, ordering and even detection success may differ across builds. The recorded run used OpenCV 5.1.0 and NumPy 2.6.0 on macOS.

## A lab exercise on correspondence

1. In napari open the synthetic sample. Use the original five checks with `1,1 1,7 4,4 7,1 7,7`. The largest distance is 6 px.
2. Swap only the last two pairs. The largest distance jumps to about 192 px, with the marks still in precisely the same places. A large residual warrants checking the annotation order first.
3. Restore the original order, record the result and clear the guides. Ask a second person to mark the same five intersections without seeing your placement. Compare the signed offsets and discuss which errors repeat.

To transfer the exercise to a real tabletop, sketch a position from the [Chess Moment mate lesson](https://boardgammon.com/chess/learn/check-mate-stalemate/) on an 8 by 8 grid. Before photographing it, label the top-left corner and write down which way the files run. Rotating the board can preserve every geometric distance while changing the interpretation of a square.

Now replace the square board with the two sets of triangular points in [Boardgammon’s rules](https://boardgammon.com/backgammon/rules/). A standard backgammon layout has a central bar. A single uniform lattice across the bar will put coordinates in the wrong places. Fit one rectangular half at a time using equally spaced boundary marks drawn on a removable paper strip. Compare the resulting errors with a single full-width fit. Explain the effect of the wider gap. This is a proposed classroom comparison, separate from the six measured photographs.

Poyesh Software is associated with both teaching sites. They supply optional examples of board geometry. All measurements above can be reproduced without visiting either site.
