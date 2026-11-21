from copy import deepcopy
import unittest

from algorithms import _validate_course_data, validate_inputs, find_course_order


class CourseDataTests(unittest.TestCase):

    # make fresh records for each test -> 1 outside prerequisite and 1 local link
    def setUp(self):
        self.courses = {
            "A": {"prereqs": ["X"], "requires_admission": False},
            "B": {"prereqs": ["A"], "requires_admission": True},
        }
        self.external = {"X"}


    # valid local and outside links -> return None without requiring units
    def test_valid_course_data(self):
        self.assertIsNone(_validate_course_data(self.courses, self.external))
        self.courses["A"]["units"] = 3
        self.assertIsNone(_validate_course_data(self.courses, self.external))


    # empty declarations are valid -> unused outside IDs are also allowed
    def test_empty_courses(self):
        self.assertIsNone(_validate_course_data({}, set()))
        self.assertIsNone(_validate_course_data({}, {"X"}))


    # reject wrong outer containers before trying dictionary or set operations
    def test_invalid_containers(self):
        for courses in (None, [], "A", 1):
            with self.subTest(courses=courses):
                with self.assertRaisesRegex(ValueError, "courses"):
                    _validate_course_data(courses, self.external)

        for external in (None, [], {}, "X"):
            with self.subTest(external=external):
                with self.assertRaisesRegex(ValueError, "known_external"):
                    _validate_course_data(self.courses, external)


    # reject blank and nonstring local keys -> report a local ID error
    def test_invalid_local_ids(self):
        for course_id in ("", " ", "\t", 1, None, ("A",)):
            with self.subTest(course_id=course_id):
                courses = {course_id: {"prereqs": [], "requires_admission": False}}
                with self.assertRaisesRegex(ValueError, "Local course IDs"):
                    _validate_course_data(courses, set())


    # reject blank and nonstring outside IDs before checking overlap
    def test_invalid_external_ids(self):
        for external_id in ("", " ", "\t", 1, None, ("X",)):
            with self.subTest(external_id=external_id):
                with self.assertRaisesRegex(ValueError, "External IDs"):
                    _validate_course_data({}, {external_id})


    # a local ID cannot also be outside -> reject overlap even when unused
    def test_overlapping_ids(self):
        with self.assertRaisesRegex(ValueError, "B.*local and external"):
            _validate_course_data(self.courses, {"X", "B"})


    # each course needs a dictionary record -> reject other record types
    def test_invalid_records(self):
        for record in (None, [], "record", 1):
            with self.subTest(record=record):
                with self.assertRaisesRegex(ValueError, "A.*dictionary"):
                    _validate_course_data({"A": record}, set())


    # remove 1 required field at a time -> report the missing field
    def test_missing_fields(self):
        for field in ("prereqs", "requires_admission"):
            with self.subTest(field=field):
                courses = deepcopy(self.courses)
                del courses["A"][field]
                with self.assertRaisesRegex(ValueError, field):
                    _validate_course_data(courses, self.external)


    # prerequisites must be a list -> strings and other containers are invalid
    def test_invalid_prerequisite_lists(self):
        for prereqs in (None, "X", ("X",), {"X"}, {}):
            with self.subTest(prereqs=prereqs):
                courses = deepcopy(self.courses)
                courses["A"]["prereqs"] = prereqs
                with self.assertRaisesRegex(ValueError, "A.*prereqs"):
                    _validate_course_data(courses, self.external)


    # bad entries must raise ValueError -> lists and dictionaries must not crash lookup
    def test_invalid_prerequisite_ids(self):
        for prereq in ("", " ", "\t", 1, None, [], {}):
            with self.subTest(prereq=prereq):
                courses = deepcopy(self.courses)
                courses["A"]["prereqs"] = [prereq]
                with self.assertRaisesRegex(ValueError, "A.*prerequisite IDs"):
                    _validate_course_data(courses, self.external)


    # require a bool -> 0 and 1 must not pass as False and True
    def test_invalid_admission_flags(self):
        for flag in (0, 1, "yes", None, [], {}):
            with self.subTest(flag=flag):
                courses = deepcopy(self.courses)
                courses["A"]["requires_admission"] = flag
                with self.assertRaisesRegex(ValueError, "A.*requires_admission"):
                    _validate_course_data(courses, self.external)


    # an undeclared prerequisite must name its course and missing ID in the error
    def test_unknown_prerequisite(self):
        self.courses["B"]["prereqs"] = ["MISSING"]
        with self.assertRaisesRegex(ValueError, "B.*MISSING"):
            _validate_course_data(self.courses, self.external)


    # declarations may repeat valid IDs or contain a cycle -> DFS checks cycles later
    def test_declared_cycles_and_repeated_prerequisites(self):
        self.courses["B"]["prereqs"] = ["B", "B"]
        self.assertIsNone(_validate_course_data(self.courses, self.external))


    # keep original records and sets unchanged after successful validation
    def test_inputs_unchanged_on_success(self):
        courses_before = deepcopy(self.courses)
        external_before = self.external.copy()

        _validate_course_data(self.courses, self.external)

        self.assertEqual(self.courses, courses_before)
        self.assertEqual(self.external, external_before)


    # keep the invalid input unchanged too -> errors must not repair or delete data
    def test_inputs_unchanged_on_error(self):
        self.courses["B"]["prereqs"].append("MISSING")
        courses_before = deepcopy(self.courses)
        external_before = self.external.copy()

        with self.assertRaises(ValueError):
            _validate_course_data(self.courses, self.external)

        self.assertEqual(self.courses, courses_before)
        self.assertEqual(self.external, external_before)



class InputValidationTests(unittest.TestCase):

    # make 2 local courses and 2 known outside IDs for each test
    def setUp(self):
        self.courses = {
            "A": {"prereqs": ["X"], "requires_admission": False},
            "B": {"prereqs": ["A"], "requires_admission": True},
        }
        self.external = {"X", "Y"}


    # valid completed courses, confirmations, and explicit targets -> return None
    def test_valid_inputs(self):
        result = validate_inputs(self.courses, {"A"}, self.external, {"X"}, {"B"})
        self.assertIsNone(result)


    # None and an empty target set are valid -> leave the supplied set empty
    def test_none_and_empty_targets(self):
        self.assertIsNone(validate_inputs(self.courses, set(), self.external, set()))
        targets = set()
        result = validate_inputs(self.courses, set(), self.external, set(), targets)
        self.assertIsNone(result)
        self.assertEqual(targets, set())


    # empty local data accepts empty student sets and unused known outside IDs
    def test_empty_course_data(self):
        self.assertIsNone(validate_inputs({}, set(), set(), set()))
        self.assertIsNone(validate_inputs({}, set(), {"X"}, {"X"}, set()))


    # missing outside confirmation is checked by the planner, not this validator
    def test_missing_external_confirmation_allowed(self):
        result = validate_inputs(self.courses, set(), self.external, set(), {"A"})
        self.assertIsNone(result)


    # targets may already be completed -> validation does not schedule courses
    def test_completed_targets_allowed(self):
        result = validate_inputs(self.courses, {"B"}, self.external, set(), {"B"})
        self.assertIsNone(result)


    # each supplied collection must be a set -> only targets may be None
    def test_invalid_set_containers(self):
        for field in ("completed", "confirmed_external", "targets"):
            for value in ([], {}, "A", ("A",), frozenset({"A"}), 1):
                with self.subTest(field=field, value=value):
                    inputs = {"completed": set(), "confirmed_external": set(), "targets": None}
                    inputs[field] = value
                    with self.assertRaisesRegex(ValueError, field):
                        validate_inputs(self.courses, known_external=self.external, **inputs)

        for field in ("completed", "confirmed_external"):
            with self.subTest(field=field, value=None):
                inputs = {"completed": set(), "confirmed_external": set(), "targets": None}
                inputs[field] = None
                with self.assertRaisesRegex(ValueError, field):
                    validate_inputs(self.courses, known_external=self.external, **inputs)


    # reject blank and nonstring IDs before looking them up in course data
    def test_invalid_supplied_ids(self):
        for field in ("completed", "confirmed_external", "targets"):
            for course_id in ("", " ", "\t", 1, None, ("A",)):
                with self.subTest(field=field, course_id=course_id):
                    inputs = {"completed": set(), "confirmed_external": set(), "targets": None}
                    inputs[field] = {course_id}
                    with self.assertRaises(ValueError):
                        validate_inputs(self.courses, known_external=self.external, **inputs)


    # an ID in the wrong collection is invalid, even if declared somewhere else
    def test_wrong_or_unknown_ids(self):
        for field, course_id in (("completed", "X"), ("targets", "X"),
                                 ("confirmed_external", "A"), ("completed", "MISSING"),
                                 ("targets", "MISSING"), ("confirmed_external", "MISSING")):
            with self.subTest(field=field, course_id=course_id):
                inputs = {"completed": set(), "confirmed_external": set(), "targets": None}
                inputs[field] = {course_id}
                with self.assertRaisesRegex(ValueError, course_id):
                    validate_inputs(self.courses, known_external=self.external, **inputs)


    # the public validator must check declarations even when no targets are requested
    def test_invalid_declarations_with_empty_targets(self):
        self.courses["A"]["prereqs"] = ["MISSING"]
        with self.assertRaisesRegex(ValueError, "MISSING"):
            validate_inputs(self.courses, set(), self.external, set(), set())


    # validation accepts declared cycles -> the ordering function rejects them later
    def test_cycle_is_not_a_validation_error(self):
        self.courses["A"]["prereqs"] = ["B"]
        self.assertIsNone(validate_inputs(self.courses, set(), self.external, set()))


    # keep every record and input set unchanged after a successful call
    def test_inputs_unchanged_on_success(self):
        inputs = (self.courses, {"A"}, self.external, {"X"}, {"B"})
        before = deepcopy(inputs)
        validate_inputs(*inputs)
        self.assertEqual(inputs, before)


    # invalid IDs must raise an error without changing any caller data
    def test_inputs_unchanged_on_error(self):
        inputs = (self.courses, {"A"}, self.external, {"MISSING"}, {"B"})
        before = deepcopy(inputs)
        with self.assertRaises(ValueError):
            validate_inputs(*inputs)
        self.assertEqual(inputs, before)



if __name__ == "__main__":
    unittest.main()
