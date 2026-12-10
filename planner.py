# fixed 7-course pilot, saved for this project -> not a live catalog check
# lecture/lab pairs stay together as 1 course ID, such as COMP 380/L
# each course takes 1 semester and is assumed offered every semester
# no unit cap -> units are descriptive only and are never added up or limited
# prerequisite choices are fixed -> no "course A or course B" options
# not a degree audit -> full GE and elective requirements are not checked
COURSES = {
    "COMP 282": {
        "units": 3,
        "requires_admission": False,
        "prereqs": ["COMP 182/L", "MATH 150A"],
    },
    "COMP 310": {
        "units": 3,
        "requires_admission": True,
        "prereqs": ["COMP 256/L"],
    },
    "COMP 333": {
        "units": 3,
        "requires_admission": True,
        "prereqs": ["COMP 282"],
    },
    "COMP 380/L": {
        "units": 3,
        "requires_admission": True,
        "prereqs": ["COMP 282", "PHIL 230", "GE ORAL"],
    },
    "COMP 482": {
        "units": 3,
        "requires_admission": True,
        "prereqs": ["COMP 282", "COMP 256/L"],
    },
    "COMP 490/L": {
        "units": 3,
        "requires_admission": True,
        "prereqs": ["COMP 380/L"],
    },
    "COMP 491/L": {
        "units": 3,
        "requires_admission": True,
        "prereqs": ["COMP 490/L"],
    },
}

# outside prerequisites -> the student confirms them, the planner never schedules them
# GE ORAL = placeholder for 1 oral communication prerequisite, not a full GE check
EXTERNAL_IDS = {
    "COMP 182/L", "MATH 150A", "COMP 256/L", "PHIL 230", "GE ORAL"
}


# purpose = find the unfinished courses needed to reach the targets
# steps = start at the targets -> follow prerequisites backward with a stack
# returns = set of needed local course IDs
# errors = ValueError when a needed course is missing admission or an outside prerequisite
# V = local courses, E = prerequisite entries
# expected time = O(V + E), extra space = O(V)
def collect_needed_courses(courses, completed, confirmed_external,
                           admission_confirmed, targets=None):
    # None = every local course, empty set = no courses
    if targets is None:
        targets = courses

    needed = set()
    stack = list(targets)
    queued = set(stack)

    while stack:
        course_id = stack.pop()

        # completed course -> stop here, its earlier prerequisites already count as met
        if course_id in completed or course_id in needed:
            continue

        needed.add(course_id)
        record = courses[course_id]

        if record["requires_admission"] and not admission_confirmed:
            raise ValueError(f"Course {course_id} requires confirmed CS-major admission.")

        for prereq in record["prereqs"]:
            if prereq in courses:
                # queued -> a shared prerequisite enters the stack only once
                if prereq not in completed and prereq not in queued:
                    queued.add(prereq)
                    stack.append(prereq)

            elif prereq not in confirmed_external:
                raise ValueError(
                    f"Course {course_id} needs outside prerequisite {prereq} to be confirmed."
                )

    return needed


# purpose = place every needed course in its earliest possible semester
# inputs = course_order must list every local course with prerequisites first
# steps = collect needed courses -> latest prerequisite semester + 1 -> group
# returns = list of semester lists, or [] when nothing is needed
# errors = ValueError from collect_needed_courses
# V = local courses, E = prerequisite entries
# expected time = O(V + E), extra space = O(V)
def plan_semesters(courses, course_order, completed,
                   confirmed_external, admission_confirmed,
                   targets=None):
    needed = collect_needed_courses(
        courses, completed, confirmed_external, admission_confirmed, targets
    )
    semester = {}
    groups = []

    for course_id in course_order:
        if course_id not in needed:
            continue

        # latest semester among needed prerequisites, 0 when there are none
        latest = 0

        for prereq in courses[course_id]["prereqs"]:
            if prereq in needed:
                latest = max(latest, semester[prereq])

        semester[course_id] = latest + 1

        # latest + 1 is at most 1 past the last group -> add at most 1 new group
        if len(groups) < semester[course_id]:
            groups.append([])

        groups[semester[course_id] - 1].append(course_id)

    return groups


# purpose = run every check and build the student's full plan
# steps = check inputs -> order the whole graph -> plan semesters
# returns = (next semester, all semester groups, semester count)
# errors = ValueError for invalid input, a cycle, or a missing confirmation
# X = known outside IDs, I = completed, target, and confirmation IDs supplied
# expected time = O(V + E + X + I), extra space = O(V + E)
def build_degree_plan(courses, completed, known_external,
                      confirmed_external, admission_confirmed,
                      targets=None):
    if not isinstance(admission_confirmed, bool):
        raise ValueError("admission_confirmed must be True or False.")

    # imported here so the semester functions can be tested without algorithms.py
    from algorithms import validate_inputs, find_course_order

    validate_inputs(courses, completed, known_external, confirmed_external, targets)

    # order the whole graph first -> a cycle is an error even for an empty request
    course_order = find_course_order(courses)
    groups = plan_semesters(
        courses, course_order, completed, confirmed_external,
        admission_confirmed, targets
    )

    next_semester = groups[0] if groups else []
    return next_semester, groups, len(groups)


# purpose = turn typed, comma-separated IDs into a set of uppercase IDs
# returns = set of IDs; for target input, blank = None (all) and NONE = empty set
# errors = ValueError for an empty entry such as A,,B
# unknown IDs are kept -> validate_inputs reports them
def parse_ids(text, target_input=False):
    text = text.strip().upper()

    if not text:
        return None if target_input else set()

    if target_input and text == "NONE":
        return set()

    ids = set()

    for entry in text.split(","):
        entry = entry.strip()

        if not entry:
            raise ValueError("Empty entry found. Separate IDs with single commas.")

        ids.add(entry)

    return ids


# purpose = turn a typed yes/no answer into a real bool
# returns = True for y/yes, False for n/no
# errors = ValueError for any other answer
def parse_admission(text):
    answer = text.strip().lower()

    if answer in ("y", "yes"):
        return True

    if answer in ("n", "no"):
        return False

    raise ValueError("Please answer y/yes or n/no.")


# purpose = show the planner's limits and the IDs the student can type
# returns = None
def print_scope():
    print("Degree Roadmap Planner: 7-course prerequisite pilot")
    print()
    print("Assumptions and limits:")
    print("- Each course takes 1 semester.")
    print("- All courses are assumed offered every semester.")
    print("- There is no unit limit.")
    print("- Completed courses and selected targets are used in the plan.")
    print("- This does not check all GE requirements, choose electives,")
    print("  or verify graduation eligibility.")
    print("- Outside confirmations cover only the listed prerequisites. GE ORAL is")
    print("  1 oral communication prerequisite, not complete GE fulfillment.")
    print()
    print("Local courses:", ", ".join(COURSES))
    print("Outside prerequisites:", ", ".join(sorted(EXTERNAL_IDS)))
    print()


# purpose = print the next semester, every semester group, and the count
# returns = None
def print_plan(next_semester, groups, semester_count):
    print()

    if not groups:
        print("No courses remain for this request.")
    else:
        print("Next semester:", ", ".join(next_semester))
        print()
        print("Full plan:")

        for number, group in enumerate(groups, start=1):
            print(f"Semester {number}: {', '.join(group)}")

        print()

    print(f"Minimum remaining semesters under the stated assumptions: {semester_count}")


# purpose = ask for the student's inputs, then print a plan or 1 clear error
# returns = None
def main():
    print_scope()

    try:
        completed = parse_ids(input(
            "Completed local courses, separated by commas (blank = none): "
        ))
        targets = parse_ids(input(
            "Target courses, separated by commas (blank = all local courses, NONE = no targets): "
        ), target_input=True)
        confirmed_external = parse_ids(input(
            "Confirmed outside prerequisites, separated by commas (blank = none): "
        ))

        # ask again until the admission answer is clear
        while True:
            try:
                admission_confirmed = parse_admission(input(
                    "Is CS-major admission confirmed? (y/n): "
                ))
                break
            except ValueError as error:
                print(error)

        plan = build_degree_plan(
            COURSES, completed, EXTERNAL_IDS, confirmed_external,
            admission_confirmed, targets
        )

    except ValueError as error:
        print()
        print(f"Cannot build a plan: {error}")
        return

    print_plan(*plan)


if __name__ == "__main__":
    main()
