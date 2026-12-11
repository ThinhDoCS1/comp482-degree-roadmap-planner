# COMP 482 Project

Degree Roadmap Planner.

Python 3, standard library only. Tested with Python 3.11.

Run the current validation and DFS tests:

```sh
python -m unittest -v test_algorithms
```

Measure validation and DFS on the chain, independent, and layered graph matrix:

```sh
python experiments.py --core-only --output core-results.csv
```

This measures the implemented core only. It saves 5 samples per graph and prints
the median milliseconds per call. Use a new output filename for each run;
existing results are never overwritten.

After integrating the real `planner.py` and `test_planner.py`, verify and run:

```sh
python -m unittest -v test_algorithms test_planner
python planner.py
python experiments.py --output planner-results.csv
```

These full-planner commands are pending integration. The experiment runner
requires the real planner and does not substitute missing code.

The planned 7-course pilot assumes every course is offered every semester,
each takes 1 semester, and there is no unit limit. It does not check full GE or
elective requirements, actual offerings, timetable conflicts, or classroom assignment.
