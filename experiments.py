import argparse
import csv
import hashlib
from pathlib import Path
import platform
from statistics import median
import subprocess
from time import perf_counter

from algorithms import find_course_order, validate_inputs


# purpose = build 1 repeatable graph without using the pilot course data
# steps = create local IDs -> add the selected prerequisite pattern
# returns = course dictionary with no outside or admission requirements
# V = courses, E = prerequisite entries, width of each layer = 10
# expected time = O(V + E), extra space = O(V + E)

def make_courses(family, count):
    if family not in ("chain", "independent", "layered"):
        raise ValueError("Unknown graph family.")

    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise ValueError("Course count must be a nonnegative integer.")

    courses = {}

    for index in range(count):
        prereqs = []

        if family == "chain" and index > 0:
            prereqs.append(f"C{index - 1}")

        elif family == "layered" and index >= 10:
            previous_start = (index // 10 - 1) * 10

            for previous in range(previous_start, previous_start + 10):
                prereqs.append(f"C{previous}")

        courses[f"C{index}"] = {
            "prereqs": prereqs,
            "requires_admission": False,
        }

    return courses


# purpose = check real output before accepting a timing sample
# steps = check shape and coverage -> compare prerequisite positions
# returns = None; raises ValueError when an output breaks the contract
# core mode checks order; planner mode also checks groups and minimum count
# expected time = O(V + E), extra space = O(V), with average hash lookups

def check_output(courses, family, result, core_only):
    positions = {}

    if core_only:
        if not isinstance(result, list):
            raise ValueError("Core output must be a list of course IDs.")

        groups = [[course_id] for course_id in result]

    else:
        if not isinstance(result, tuple) or len(result) != 3:
            raise ValueError("Planner output must be (next_semester, groups, count).")

        next_semester, groups, semester_count = result

        if not isinstance(groups, list):
            raise ValueError("Planner groups must be a list.")

        expected_next = groups[0] if groups else []

        if not isinstance(next_semester, list) or next_semester != expected_next:
            raise ValueError("Next-semester output does not match the first group.")

        if type(semester_count) is not int or semester_count != len(groups):
            raise ValueError("Semester count does not match the groups.")

        if not courses:
            expected_count = 0
        elif family == "chain":
            expected_count = len(courses)
        elif family == "independent":
            expected_count = 1
        else:
            expected_count = (len(courses) + 9) // 10

        if semester_count != expected_count:
            raise ValueError("Planner returned an incorrect minimum semester count.")

    for position, group in enumerate(groups):
        if not isinstance(group, list) or not group:
            raise ValueError("Every returned group must be a nonempty list.")

        for course_id in group:
            if not isinstance(course_id, str) or course_id not in courses:
                raise ValueError("Output contains an unknown course ID.")

            if course_id in positions:
                raise ValueError("Output repeats a course ID.")

            positions[course_id] = position

    if len(positions) != len(courses):
        raise ValueError("Output does not contain every requested course.")

    for course_id, record in courses.items():
        for prereq in record["prereqs"]:
            if positions[prereq] >= positions[course_id]:
                raise ValueError("A prerequisite is not before its dependent course.")


# purpose = identify the code and environment used for the measurements
# steps = read Git status -> hash measured source files -> record versions
# returns = metadata dictionary; unavailable Git data is marked unknown
# B = source bytes, G = Git status work; time = O(B + G), extra space = O(B + G)
# metadata collection stays outside every timed interval

def collect_metadata(core_only):
    repository = Path(__file__).resolve().parent
    filenames = ["algorithms.py", "experiments.py"]

    if not core_only:
        filenames.append("planner.py")

    revision = "unknown"
    dirty = "unknown"

    try:
        revision = subprocess.run(
            ["git", "-C", str(repository), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "-C", str(repository), "status", "--porcelain",
             "--untracked-files=all", "--"] + filenames,
            check=True, capture_output=True, text=True,
        ).stdout
        dirty = bool(status.strip())

    except (OSError, subprocess.CalledProcessError):
        pass

    metadata = {
        "mode": "core_only" if core_only else "full_planner",
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "revision": revision,
        "implementation_dirty": dirty,
        "algorithms_sha256": "",
        "experiments_sha256": "",
        "planner_sha256": "",
    }

    for filename in filenames:
        source = (repository / filename).read_bytes()
        metadata[Path(filename).stem + "_sha256"] = hashlib.sha256(source).hexdigest()

    return metadata


# purpose = measure the real core or full planner on 1 graph
# steps = check 1 warmup -> time 5 samples of 10 calls -> check each last result
# returns = 5 per-call timings in milliseconds; no file writing is timed
# K = total calls, expected time = O(K * (V + E)), extra space = O(V + E)
# expected bounds assume the agreed linear algorithms and average hash lookups

def measure_case(courses, family, core_only, planner_function):
    completed = set()
    known_external = set()
    confirmed_external = set()

    # warmup also verifies the generated course declarations and real output
    if core_only:
        validate_inputs(courses, completed, known_external, confirmed_external)
        result = find_course_order(courses)
    else:
        result = planner_function(
            courses, completed, known_external, confirmed_external, True, None
        )

    check_output(courses, family, result, core_only)
    samples = []

    for sample in range(5):
        if core_only:
            start = perf_counter()

            for call in range(10):
                validate_inputs(courses, completed, known_external, confirmed_external)
                result = find_course_order(courses)

        else:
            start = perf_counter()

            for call in range(10):
                result = planner_function(
                    courses, completed, known_external, confirmed_external, True, None
                )

        elapsed = perf_counter() - start
        check_output(courses, family, result, core_only)
        samples.append(elapsed * 1000 / 10)

    return samples


# purpose = run the fixed experiment matrix and save its measured samples
# steps = choose mode -> measure 12 graphs -> print medians -> write a new CSV
# returns = None; invalid output or unavailable dependencies stop the run
# M = matrix cases, K = calls/case; time = O(sum(K * (V + E))) plus metadata/I/O
# extra space = O(max(V + E) + M * samples), excluding source metadata bytes

def main():
    parser = argparse.ArgumentParser(
        description="Measure the real planner, or explicitly measure only validation and DFS."
    )
    parser.add_argument("--output", required=True, type=Path, help="new CSV path; never overwritten")
    parser.add_argument(
        "--core-only", action="store_true",
        help="measure validation and DFS only; does not measure semester planning",
    )
    args = parser.parse_args()

    if args.output.exists():
        parser.error("Output already exists. Choose a new filename to preserve earlier results.")

    if not args.output.parent.is_dir():
        parser.error("The output folder must already exist.")

    planner_function = None

    if not args.core_only:
        try:
            from planner import build_degree_plan
        except ModuleNotFoundError as error:
            if error.name == "planner":
                parser.error(
                    "Full-planner timing needs Adrian's real planner.py. Integrate it first, "
                    "or use --core-only to measure only validation and DFS."
                )
            raise

        planner_function = build_degree_plan

    if args.core_only:
        print("Mode: core_only = validation + DFS; semester planning is not measured.")
    else:
        print("Mode: full_planner = the real build_degree_plan function.")

    try:
        metadata = collect_metadata(args.core_only)
        rows = []

        for family in ("chain", "independent", "layered"):
            for count in (100, 500, 1000, 5000):
                courses = make_courses(family, count)
                edges = sum(len(record["prereqs"]) for record in courses.values())
                samples = measure_case(courses, family, args.core_only, planner_function)

                for number, milliseconds in enumerate(samples, start=1):
                    row = dict(metadata)
                    row.update({
                        "family": family, "V": count, "E": edges,
                        "sample": number, "calls_per_sample": 10,
                        "milliseconds_per_call": milliseconds,
                    })
                    rows.append(row)

                print(f"{family:11} V={count:5} E={edges:6} median={median(samples):.6f} ms/call")

        # detect source changes during the run before saving a misleading result
        if collect_metadata(args.core_only) != metadata:
            raise ValueError("Source files or Git metadata changed during the run; rerun it.")

        with args.output.open("x", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(f"Saved {len(rows)} measured samples to {args.output}")


if __name__ == "__main__":
    main()
