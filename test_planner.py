from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import unittest

import planner


# small diamond: A -> B and C -> D; X is an outside prerequisite of A
def make_diamond():
    return {
        "A": {"prereqs": ["X"], "requires_admission": False},
        "B": {"prereqs": ["A"], "requires_admission": False},
        "C": {"prereqs": ["A"], "requires_admission": False},
        "D": {"prereqs": ["B", "C"], "requires_admission": True},
    }


# chain: C0 -> C1 -> C2 ...; no outside prerequisites or admission
def make_chain(count):
    courses = {}

    for index in range(count):
        prereqs = [f"C{index - 1}"] if index > 0 else []
        courses[f"C{index}"] = {"prereqs": prereqs, "requires_admission": False}

    return courses


ORDER = ["A", "B", "C", "D"]


# semester order matters, order inside 1 semester does not
def as_sets(groups):
    return [set(group) for group in groups]


class PilotDataTests(unittest.TestCase):
    def test_local_ids(self):
        self.assertEqual(set(planner.COURSES), {
            "COMP 282", "COMP 310", "COMP 333", "COMP 380/L",
            "COMP 482", "COMP 490/L", "COMP 491/L",
        })

    def test_external_ids(self):
        self.assertEqual(planner.EXTERNAL_IDS, {
            "COMP 182/L", "MATH 150A", "COMP 256/L", "PHIL 230", "GE ORAL",
        })
        self.assertTrue(planner.EXTERNAL_IDS.isdisjoint(planner.COURSES))

    def test_prerequisites_are_declared(self):
        known = set(planner.COURSES) | planner.EXTERNAL_IDS

        for course_id, record in planner.COURSES.items():
            with self.subTest(course=course_id):
                self.assertLessEqual(set(record["prereqs"]), known)

    def test_record_types(self):
        for course_id, record in planner.COURSES.items():
            with self.subTest(course=course_id):
                self.assertIs(type(record["units"]), int)
                self.assertIs(type(record["requires_admission"]), bool)
                self.assertIsInstance(record["prereqs"], list)


class CollectionTests(unittest.TestCase):
    def collect(self, completed, confirmed, admission, targets):
        return planner.collect_needed_courses(
            make_diamond(), completed, confirmed, admission, targets
        )

    def test_all_courses(self):
        self.assertEqual(self.collect(set(), {"X"}, True, None), {"A", "B", "C", "D"})

    def test_target_adds_prerequisites(self):
        self.assertEqual(self.collect(set(), {"X"}, True, {"D"}), {"A", "B", "C", "D"})

    def test_completed_course_stops_branch(self):
        # X is not confirmed -> it must not be asked for behind a completed course
        self.assertEqual(self.collect({"A"}, set(), True, {"D"}), {"B", "C", "D"})
        self.assertEqual(self.collect({"B", "C"}, set(), True, {"D"}), {"D"})

    def test_empty_and_completed_targets(self):
        self.assertEqual(self.collect(set(), set(), False, set()), set())
        self.assertEqual(self.collect({"D"}, set(), False, {"D"}), set())

    def test_unrelated_admission_ignored(self):
        self.assertEqual(self.collect(set(), {"X"}, False, {"B"}), {"A", "B"})

    def test_unrelated_external_ignored(self):
        courses = make_diamond()
        courses["E"] = {"prereqs": ["Y"], "requires_admission": False}
        result = planner.collect_needed_courses(courses, set(), {"X"}, False, {"B"})
        self.assertEqual(result, {"A", "B"})

    def test_missing_external(self):
        with self.assertRaisesRegex(ValueError, "outside prerequisite X"):
            self.collect(set(), set(), True, {"D"})

    def test_missing_admission(self):
        with self.assertRaisesRegex(ValueError, "admission"):
            self.collect({"A"}, set(), False, {"D"})

    def test_inputs_unchanged(self):
        # 1 success and 1 error
        for confirmed in ({"X"}, set()):
            with self.subTest(confirmed=confirmed):
                inputs = [make_diamond(), {"B"}, confirmed, True, {"D"}]
                before = deepcopy(inputs)

                try:
                    planner.collect_needed_courses(*inputs)
                except ValueError:
                    self.assertEqual(confirmed, set())

                self.assertEqual(inputs, before)


class SemesterTests(unittest.TestCase):
    # run the planner, then check the rules every valid plan must follow
    def plan(self, courses, order, completed, confirmed, admission, targets=None):
        groups = planner.plan_semesters(
            courses, order, completed, confirmed, admission, targets
        )
        position = {}

        for number, group in enumerate(groups):
            self.assertTrue(group)

            for course_id in group:
                self.assertIn(course_id, courses)
                self.assertNotIn(course_id, completed)
                self.assertNotIn(course_id, position)
                position[course_id] = number

        for course_id in position:
            for prereq in courses[course_id]["prereqs"]:
                if prereq in courses and prereq not in completed:
                    self.assertLess(position[prereq], position[course_id])

        return as_sets(groups)

    def diamond(self, completed, confirmed, admission, targets):
        return self.plan(make_diamond(), ORDER, completed, confirmed, admission, targets)

    def test_all_courses(self):
        self.assertEqual(self.diamond(set(), {"X"}, True, None), [{"A"}, {"B", "C"}, {"D"}])

    def test_target(self):
        self.assertEqual(self.diamond(set(), {"X"}, True, {"D"}), [{"A"}, {"B", "C"}, {"D"}])

    def test_completed_prerequisite(self):
        self.assertEqual(self.diamond({"A"}, set(), True, {"D"}), [{"B", "C"}, {"D"}])
        self.assertEqual(self.diamond({"A"}, set(), True, None), [{"B", "C"}, {"D"}])

    def test_completed_branch(self):
        self.assertEqual(self.diamond({"B", "C"}, set(), True, {"D"}), [{"D"}])

    def test_unrelated_admission_ignored(self):
        self.assertEqual(self.diamond(set(), {"X"}, False, {"B"}), [{"A"}, {"B"}])

    def test_empty_targets(self):
        self.assertEqual(self.diamond({"A"}, set(), False, set()), [])

    def test_completed_target(self):
        self.assertEqual(self.diamond({"D"}, set(), False, {"D"}), [])

    def test_empty_courses(self):
        self.assertEqual(self.plan({}, [], set(), set(), True), [])

    def test_shared_prerequisite_scheduled_once(self):
        # plan() fails if A appears twice
        self.assertEqual(self.diamond(set(), {"X"}, False, {"B", "C"}), [{"A"}, {"B", "C"}])

    def test_other_valid_order(self):
        groups = self.plan(make_diamond(), ["A", "C", "B", "D"], set(), {"X"}, True)
        self.assertEqual(groups, [{"A"}, {"B", "C"}, {"D"}])

    def test_uneven_branches_use_latest_prerequisite(self):
        # D needs A (semester 1) and C (semester 3) -> D waits until semester 4
        courses = {
            "A": {"prereqs": [], "requires_admission": False},
            "B": {"prereqs": ["A"], "requires_admission": False},
            "C": {"prereqs": ["B"], "requires_admission": False},
            "D": {"prereqs": ["C", "A"], "requires_admission": False},
        }
        self.assertEqual(
            self.plan(courses, ORDER, set(), set(), False), [{"A"}, {"B"}, {"C"}, {"D"}]
        )

    def test_chain_with_completed_course(self):
        courses = make_chain(3)
        order = ["C0", "C1", "C2"]
        self.assertEqual(
            self.plan(courses, order, set(), set(), True, {"C2"}), [{"C0"}, {"C1"}, {"C2"}]
        )
        self.assertEqual(
            self.plan(courses, order, {"C0"}, set(), True, {"C2"}), [{"C1"}, {"C2"}]
        )

    def test_independent_courses_share_semester(self):
        # 30 courses in 1 semester -> no hidden unit or course limit
        order = [f"I{index}" for index in range(30)]
        courses = {
            course_id: {"units": 3, "prereqs": [], "requires_admission": False}
            for course_id in order
        }
        self.assertEqual(self.plan(courses, order, set(), set(), False), [set(order)])

    def test_missing_external(self):
        with self.assertRaisesRegex(ValueError, "outside prerequisite X"):
            self.diamond(set(), set(), True, {"D"})

    def test_missing_admission(self):
        with self.assertRaisesRegex(ValueError, "admission"):
            self.diamond({"A"}, set(), False, {"D"})

    def test_unrelated_external_ignored(self):
        courses = make_diamond()
        courses["E"] = {"prereqs": ["Y"], "requires_admission": False}
        groups = self.plan(courses, ORDER + ["E"], set(), {"X"}, False, {"B"})
        self.assertEqual(groups, [{"A"}, {"B"}])

    def test_inputs_unchanged(self):
        # 1 success and 1 error
        for confirmed in ({"X"}, set()):
            with self.subTest(confirmed=confirmed):
                inputs = [make_diamond(), list(ORDER), {"B"}, confirmed, True, {"D"}]
                before = deepcopy(inputs)

                try:
                    planner.plan_semesters(*inputs)
                except ValueError:
                    self.assertEqual(confirmed, set())

                self.assertEqual(inputs, before)


# the bool check runs before algorithms.py is imported
class WrapperContractTests(unittest.TestCase):
    def test_admission_must_be_bool(self):
        for value in ("yes", 1, 0, None):
            for targets in (None, set()):
                with self.subTest(value=value, targets=targets):
                    with self.assertRaisesRegex(ValueError, "admission_confirmed"):
                        planner.build_degree_plan(
                            make_diamond(), set(), {"X"}, {"X"}, value, targets
                        )


class CliTests(unittest.TestCase):
    def test_blank_ids(self):
        self.assertEqual(planner.parse_ids("   "), set())
        self.assertIsNone(planner.parse_ids("   ", target_input=True))

    def test_none_targets(self):
        self.assertEqual(planner.parse_ids(" none ", target_input=True), set())

    def test_none_is_ordinary_id_elsewhere(self):
        self.assertEqual(planner.parse_ids("NONE"), {"NONE"})
        self.assertEqual(
            planner.parse_ids("NONE, COMP 282", target_input=True), {"NONE", "COMP 282"}
        )

    def test_ids_are_normalized(self):
        self.assertEqual(
            planner.parse_ids(" comp 282 , Comp 380/l,COMP 282 "), {"COMP 282", "COMP 380/L"}
        )

    def test_unknown_ids_kept(self):
        self.assertEqual(planner.parse_ids("comp 999"), {"COMP 999"})

    def test_empty_entries_rejected(self):
        for text in ("A,,B", "A,", ",A", ","):
            for target_input in (False, True):
                with self.subTest(text=text, target_input=target_input):
                    with self.assertRaises(ValueError):
                        planner.parse_ids(text, target_input)

    def test_admission_answers(self):
        for text in ("y", "YES", " Yes "):
            self.assertIs(planner.parse_admission(text), True)

        for text in ("n", "NO", " No "):
            self.assertIs(planner.parse_admission(text), False)

    def test_invalid_admission_answers(self):
        for text in ("", "maybe", "true", "1"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    planner.parse_admission(text)


# these tests need Tim's real algorithms.py and the real planner.py program
class IntegrationTests(unittest.TestCase):
    def build_diamond(self, courses=None, completed=None, confirmed=None, targets=None):
        return planner.build_degree_plan(
            make_diamond() if courses is None else courses,
            set() if completed is None else completed,
            {"X"},
            {"X"} if confirmed is None else confirmed,
            True,
            targets,
        )

    def build_pilot(self, completed, confirmed, admission, targets=None):
        next_semester, groups, count = planner.build_degree_plan(
            planner.COURSES, completed, planner.EXTERNAL_IDS, confirmed, admission, targets
        )
        self.assertEqual(next_semester, groups[0] if groups else [])
        self.assertEqual(count, len(groups))
        self.assertEqual(sum(len(group) for group in groups), len(set().union(*groups)))
        return as_sets(groups)

    # answers = completed, targets, outside, admission
    def run_cli(self, *answers):
        program = Path(planner.__file__).resolve()
        result = subprocess.run(
            [sys.executable, str(program)], input="\n".join(answers) + "\n",
            cwd=program.parent, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def assert_no_plan(self, output):
        self.assertIn("Cannot build a plan", output)
        self.assertNotIn("Semester 1:", output)
        self.assertNotIn("Next semester:", output)
        self.assertNotIn("Minimum remaining semesters", output)

    def test_return_values(self):
        next_semester, groups, count = self.build_diamond()
        self.assertEqual(next_semester, groups[0])
        self.assertEqual(as_sets(groups), [{"A"}, {"B", "C"}, {"D"}])
        self.assertEqual(count, 3)

    def test_nothing_remaining(self):
        self.assertEqual(self.build_diamond(targets=set()), ([], [], 0))
        self.assertEqual(self.build_diamond(completed=set(ORDER)), ([], [], 0))

    def test_completed_course_example(self):
        # professor feedback: A -> B -> C with A completed and target C
        courses = {
            "A": {"prereqs": [], "requires_admission": False},
            "B": {"prereqs": ["A"], "requires_admission": False},
            "C": {"prereqs": ["B"], "requires_admission": False},
        }
        self.assertEqual(
            planner.build_degree_plan(courses, {"A"}, set(), set(), True, {"C"}),
            (["B"], [["B"], ["C"]], 2),
        )
        self.assertEqual(
            planner.build_degree_plan(courses, set(), set(), set(), True, {"C"}),
            (["A"], [["A"], ["B"], ["C"]], 3),
        )

    def test_invalid_inputs(self):
        bad_record = make_diamond()
        bad_record["B"] = []
        unknown_prereq = make_diamond()
        unknown_prereq["B"]["prereqs"] = ["Q"]
        overlap = make_diamond()
        overlap["X"] = {"prereqs": [], "requires_admission": False}

        cases = {
            "unknown completed": {"completed": {"Q"}},
            "unknown target": {"targets": {"Q"}},
            "unknown confirmation": {"confirmed": {"Q"}},
            "bad record": {"courses": bad_record},
            "unknown prerequisite": {"courses": unknown_prereq},
            "overlapping IDs": {"courses": overlap},
            # the whole dataset is checked even when nothing is requested
            "bad record, empty targets": {"courses": bad_record, "targets": set()},
            "unknown prerequisite, empty targets": {
                "courses": unknown_prereq, "targets": set()
            },
        }

        for name, inputs in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(ValueError):
                    self.build_diamond(**inputs)

    def test_cycle_rejected_for_every_request(self):
        courses = make_diamond()
        courses["A"]["prereqs"].append("D")

        for inputs in ({}, {"targets": {"B"}}, {"targets": set()}, {"completed": set(ORDER)}):
            with self.subTest(inputs=inputs):
                with self.assertRaisesRegex(ValueError, "cycle"):
                    self.build_diamond(courses=courses, **inputs)

    def test_unrelated_cycle_rejected(self):
        courses = make_diamond()
        courses["Z"] = {"prereqs": ["Z"], "requires_admission": False}

        with self.assertRaisesRegex(ValueError, "cycle"):
            self.build_diamond(courses=courses, targets={"B"})

    def test_pilot_junior(self):
        groups = self.build_pilot({"COMP 282"}, set(planner.EXTERNAL_IDS), True)
        self.assertEqual(groups, [
            {"COMP 310", "COMP 333", "COMP 380/L", "COMP 482"},
            {"COMP 490/L"},
            {"COMP 491/L"},
        ])

    def test_pilot_senior(self):
        completed = {"COMP 282", "COMP 310", "COMP 333", "COMP 380/L", "COMP 482"}
        self.assertEqual(
            self.build_pilot(completed, set(), True), [{"COMP 490/L"}, {"COMP 491/L"}]
        )

    def test_pilot_target(self):
        groups = self.build_pilot(
            {"COMP 282"}, {"PHIL 230", "GE ORAL"}, True, {"COMP 491/L"}
        )
        self.assertEqual(groups, [{"COMP 380/L"}, {"COMP 490/L"}, {"COMP 491/L"}])

    def test_pilot_all_completed(self):
        self.assertEqual(self.build_pilot(set(planner.COURSES), set(), False), [])

    def test_pilot_missing_ge_oral(self):
        with self.assertRaisesRegex(ValueError, "GE ORAL"):
            self.build_pilot({"COMP 282"}, {"PHIL 230"}, True, {"COMP 491/L"})

    def test_long_chain(self):
        # longer than Python's normal recursion limit
        groups = planner.build_degree_plan(make_chain(2000), set(), set(), set(), True)[1]
        self.assertEqual(groups, [[f"C{index}"] for index in range(2000)])

    def test_cli_junior_and_scope_notice(self):
        output = self.run_cli(
            "COMP 282", "", "COMP 182/L, MATH 150A, COMP 256/L, PHIL 230, GE ORAL", "yes"
        )
        self.assertIn("Semester 2: COMP 490/L", output)
        self.assertIn("Semester 3: COMP 491/L", output)
        self.assertIn(
            "Minimum remaining semesters under the stated assumptions: 3", output
        )

        for phrase in (
            "7-course prerequisite pilot", "takes 1 semester", "offered every semester",
            "no unit limit", "does not check all GE requirements", "choose electives",
            "graduation eligibility",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, output)

    def test_cli_target(self):
        output = self.run_cli("comp 282", "comp 491/l", "phil 230, ge oral", "y")
        self.assertIn("Next semester: COMP 380/L\n", output)
        self.assertIn("Semester 1: COMP 380/L\n", output)
        self.assertIn("Semester 3: COMP 491/L\n", output)
        self.assertIn("assumptions: 3", output)

    def test_cli_empty_request(self):
        output = self.run_cli("", "NONE", "", "no")
        self.assertIn("No courses remain", output)
        self.assertIn("assumptions: 0", output)
        self.assertNotIn("Semester 1:", output)

    def test_cli_missing_external(self):
        output = self.run_cli("", "COMP 282", "", "yes")
        self.assert_no_plan(output)
        self.assertRegex(output, "COMP 182/L to be confirmed|MATH 150A to be confirmed")

    def test_cli_unknown_course(self):
        output = self.run_cli("COMP 999", "", "", "yes")
        self.assert_no_plan(output)
        self.assertIn("unknown local course COMP 999", output)

    def test_cli_admission_reprompt(self):
        output = self.run_cli("COMP 282", "COMP 333", "", "maybe", "yes")
        self.assertIn("Please answer y/yes or n/no.", output)
        self.assertIn("Semester 1: COMP 333\n", output)
        self.assertIn("assumptions: 1", output)


if __name__ == "__main__":
    unittest.main()
