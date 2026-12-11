import random
import unittest
from rooms import assign_rooms


class RoomAssignmentTests(unittest.TestCase):

    def test_empty_sections(self):
        sections = []
        self.assertEqual(assign_rooms(sections), [])

    def test_single_section(self):
        sections = [(9, 11)]
        self.assertEqual(assign_rooms(sections), [1])

    def test_non_overlapping_sections(self):
        sections = [(8, 9), (10, 11), (12, 13)]
        self.assertEqual(assign_rooms(sections), [1, 1, 1])

    def test_fully_overlapping_sections(self):
        sections = [(9, 12), (9, 12), (9, 12)]
        assignments = assign_rooms(sections)
        self.assertEqual(len(set(assignments)), 3)

    def test_back_to_back_sections(self):
        sections = [(8, 9), (9, 10), (10, 11)]
        self.assertEqual(assign_rooms(sections), [1, 1, 1])

    def test_partially_overlapping_sections(self):
        sections = [(9, 11), (10, 12), (11, 13)]
        self.assertEqual(assign_rooms(sections), [1, 2, 1])
    
    def test_large_non_overlapping_dataset(self):
        sections = [(i, i + 1) for i in range(1000)]
        assignments = assign_rooms(sections)

        self.assertEqual(len(assignments), 1000)
        self.assertEqual(len(set(assignments)), 1)

    def test_large_overlapping_dataset(self):
        sections = [(9, 12)] * 1000
        assignments = assign_rooms(sections)

        self.assertEqual(len(assignments), 1000)
        self.assertEqual(len(set(assignments)), 1000)

    def test_unsorted_sections(self):
        sections = [(11, 13), (9, 11), (10, 12)]
        assignments = assign_rooms(sections)

        self.assertEqual(len(assignments), 3)
        self.assertEqual(len(set(assignments)), 2)

    def test_nested_sections(self):
        sections = [(8, 16), (9, 15), (10, 14), (11, 13)]
        assignments = assign_rooms(sections)

        self.assertEqual(len(assignments), 4)
        self.assertEqual(len(set(assignments)), 4)

    def test_no_room_conflicts(self):
        sections = [(8, 11), (9, 12), (10, 13),
                    (11, 14), (12, 15)]

        assignments = assign_rooms(sections)

        self.assertEqual(len(assignments), len(sections))

        for i in range(len(sections)):
            for j in range(i + 1, len(sections)):
                start1, end1 = sections[i]
                start2, end2 = sections[j]

                if start1 < end2 and start2 < end1:
                    self.assertNotEqual(
                        assignments[i], assignments[j]
                    )

    def test_optimal_room_count(self):
        sections = [(8, 11), (9, 12), (10, 13),
                    (11, 14), (12, 15)]

        assignments = assign_rooms(sections)

        max_overlap = 0

        for start, end in sections:
            overlap = 0

            for s, e in sections:
                if s <= start < e:
                    overlap += 1

            max_overlap = max(max_overlap, overlap)

        self.assertEqual(len(set(assignments)), max_overlap)
    
    def test_randomized_feasibility(self):
        rng = random.Random(42)

        for trial in range(100):
            sections = []

            for _ in range(rng.randint(1, 100)):
                start = rng.randint(0, 100)
                end = start + rng.randint(1, 20)
                sections.append((start, end))

            assignments = assign_rooms(sections)

            with self.subTest(trial=trial):
                self.assertEqual(
                    len(assignments), len(sections)
                )

                for i in range(len(sections)):
                    for j in range(i + 1, len(sections)):
                        start1, end1 = sections[i]
                        start2, end2 = sections[j]

                        if start1 < end2 and start2 < end1:
                            self.assertNotEqual(
                                assignments[i],
                                assignments[j]
                            )

    def test_randomized_optimality(self):
        rng = random.Random(42)

        for trial in range(100):
            sections = []

            for _ in range(rng.randint(1, 100)):
                start = rng.randint(0, 100)
                end = start + rng.randint(1, 20)
                sections.append((start, end))

            assignments = assign_rooms(sections)

            max_overlap = 0

            for start, end in sections:
                overlap = sum(
                    1 for s, e in sections
                    if s <= start < e
                )

                max_overlap = max(max_overlap, overlap)

            with self.subTest(trial=trial):
                self.assertEqual(
                    len(set(assignments)),
                    max_overlap
                )

    def test_input_unchanged(self):
        sections = [(11, 13), (8, 10), (9, 12)]
        original = sections.copy()

        assign_rooms(sections)

        self.assertEqual(sections, original)




if __name__ == "__main__":
    unittest.main()
