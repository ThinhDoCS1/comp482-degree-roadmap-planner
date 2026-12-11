# COMP 482 Project

Degree Roadmap Planner with a 7-course pilot.

Python 3.11 or later. The planner, tests, and experiments use the standard library.
Only graph generation needs `matplotlib`.

## Run

```sh
python planner.py
```

Run all 115 tests, including the separate room-assignment tests:

```sh
python -m unittest discover -v
```

Run the 7 pilot scenarios:

```sh
python experiments_pilot.py
```

## Experiments

Measure validation and DFS, then the full planner:

```sh
python experiments.py --core-only --output core-rerun.csv
python experiments.py --output planner-rerun.csv
```

Each command saves 5 samples per graph and prints median milliseconds per call.
Choose a new output filename on each rerun; existing results are never overwritten.
The committed `planner-results.csv` contains the saved full-planner measurements.

The separate room experiment writes `room-results.csv` in its current directory.
Run it in a new folder to preserve the committed measurements:

```sh
mkdir room-rerun
cd room-rerun
python ../experiments_rooms.py
cd ..
```

Use a different folder name for later room runs.

## Graphs

Install the plotting dependency and regenerate the 5 graphs from the committed
`planner-results.csv` and `room-results.csv`:

```sh
python -m pip install matplotlib
python plot_results.py
```

This replaces the images in `graphs/`: 2 planner charts and 3 room charts.
The plotting script reads those exact CSV filenames. A new benchmark saved as
`planner-rerun.csv` or inside `room-rerun/` does not change the saved graphs.

## Scope

The pilot assumes every course is offered every semester, each takes 1 semester,
and there is no unit limit. It does not check full GE or elective requirements,
actual offerings, seats, or timetable conflicts.

`rooms.py` is a separate supplemental interval-scheduling algorithm. It assigns
the minimum number of rooms to supplied class times and is not connected to the
degree planner's command-line flow.
