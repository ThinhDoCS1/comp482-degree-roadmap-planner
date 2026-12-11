
from planner import COURSES, EXTERNAL_IDS, build_degree_plan


def run_scenario(name, completed, external, admission,
                 targets=None):

    print(f"\n{name}")
    print("-" * 50)

    try:
        next_semester, groups, count = build_degree_plan(
            COURSES,
            completed,
            EXTERNAL_IDS,
            external,
            admission,
            targets
        )

        print("Completed courses:", sorted(completed))

        for semester, courses in enumerate(groups, start=1):
            print(f"Semester {semester}: {', '.join(courses)}")

        print(f"Minimum remaining semesters: {count}")

    except ValueError as error:
        print(f"Rejected: {error}")


def main():

    run_scenario(
        "Scenario 1: Starting student",
        set(),
        EXTERNAL_IDS,
        True
    )

    run_scenario(
        "Scenario 2: Junior student",
        {"COMP 282", "COMP 310"},
        EXTERNAL_IDS,
        True
    )

    run_scenario(
        "Scenario 3: Senior student",
        {
            "COMP 282", "COMP 310", "COMP 333",
            "COMP 380/L", "COMP 482"
        },
        EXTERNAL_IDS,
        True
    )
    run_scenario(
        "Scenario 4: Target COMP 482",
        set(),
        EXTERNAL_IDS,
        True,
        {"COMP 482"}
    )

    run_scenario(
        "Scenario 5: Missing GE ORAL",
        set(),
        EXTERNAL_IDS - {"GE ORAL"},
        True
    )

    run_scenario(
        "Scenario 6: Admission not confirmed",
        set(),
        EXTERNAL_IDS,
        False
    )

    run_scenario(
        "Scenario 7: All pilot courses completed",
        set(COURSES),
        EXTERNAL_IDS,
        True
    )


if __name__ == "__main__":
    main()
