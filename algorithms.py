# purpose = check course data before using it in the planner
# inputs = course dictionary and set of known outside IDs
# steps = check IDs -> check each course record -> check prerequisite IDs
# returns = None when the course data is valid
# errors = ValueError when a declaration is invalid
# V = local courses, E = prerequisite entries, X = outside IDs
# expected time = O(V + E + X), extra space = O(1)
# assumes bounded ID lengths and average O(1) dictionary/set lookups
def _validate_course_data(courses, known_external):
    # courses = dictionary, known_external = set of outside IDs
    if not isinstance(courses, dict):
        raise ValueError("courses must be a dictionary.")

    if not isinstance(known_external, set):
        raise ValueError("known_external must be a set.")

    # local IDs -> strings with at least 1 non-space character
    for course_id in courses:
        if not isinstance(course_id, str) or not course_id.strip():
            raise ValueError("Local course IDs must be nonblank strings.")

    # outside IDs -> valid strings that are not local course IDs
    for external_id in known_external:
        if not isinstance(external_id, str) or not external_id.strip():
            raise ValueError("External IDs must be nonblank strings.")

        if external_id in courses:
            raise ValueError(f"ID {external_id} cannot be both local and external.")

    # each course -> dictionary with a prerequisite list and admission flag
    for course_id, record in courses.items():
        if not isinstance(record, dict):
            raise ValueError(f"Course {course_id}: record must be a dictionary.")

        prereqs = record.get("prereqs")

        if not isinstance(prereqs, list):
            raise ValueError(f"Course {course_id}: prereqs must be a list.")

        # admission flag must be True or False -> reject 0, 1, and strings
        if not isinstance(record.get("requires_admission"), bool):
            raise ValueError(
                f"Course {course_id}: requires_admission must be True or False."
            )

        # each prerequisite -> valid ID declared locally or outside
        for prereq in prereqs:
            if not isinstance(prereq, str) or not prereq.strip():
                raise ValueError(
                    f"Course {course_id}: prerequisite IDs must be nonblank strings."
                )

            if prereq not in courses and prereq not in known_external:
                raise ValueError(
                    f"Course {course_id}: unknown prerequisite {prereq}."
                )

    return None


# purpose = check the course data and the student's planning inputs
# inputs = courses, completed, known_external, confirmed_external, and targets
# steps = check declarations -> check set types -> check supplied IDs
# targets = None for all courses, empty set for no courses
# returns = None when all inputs are valid
# errors = ValueError for invalid containers, IDs, or course data
# V = local courses, E = prerequisite entries, X = outside IDs
# I = total IDs supplied in completed, confirmed_external, and targets
# expected time = O(V + E + X + I), extra space = O(1)
# assumes bounded ID lengths and average O(1) dictionary/set lookups
def validate_inputs(courses, completed, known_external,
                    confirmed_external, targets=None):
    _validate_course_data(courses, known_external)

    # check containers before looping through the supplied IDs
    if not isinstance(completed, set):
        raise ValueError("completed must be a set.")

    if not isinstance(confirmed_external, set):
        raise ValueError("confirmed_external must be a set.")

    if targets is not None and not isinstance(targets, set):
        raise ValueError("targets must be None or a set.")

    # completed courses must belong to the local course dictionary
    for course_id in completed:
        if not isinstance(course_id, str) or not course_id.strip():
            raise ValueError("completed IDs must be nonblank strings.")

        if course_id not in courses:
            raise ValueError(f"completed contains unknown local course {course_id}.")

    # confirmations may cover some outside IDs -> not every ID is required here
    for external_id in confirmed_external:
        if not isinstance(external_id, str) or not external_id.strip():
            raise ValueError("confirmed_external IDs must be nonblank strings.")

        if external_id not in known_external:
            raise ValueError(
                f"confirmed_external contains unknown outside ID {external_id}."
            )

    # leave None and an empty set unchanged -> the planner handles their meaning
    if targets is not None:
        for course_id in targets:
            if not isinstance(course_id, str) or not course_id.strip():
                raise ValueError("targets IDs must be nonblank strings.")

            if course_id not in courses:
                raise ValueError(f"targets contains unknown local course {course_id}.")

    return None


# purpose = put every local prerequisite before the course that needs it
# inputs = course dictionary already checked by validate_inputs
# steps = build dependent lists -> visit with a stack -> reverse finished IDs
# returns = list containing every local course ID once
# errors = ValueError when a prerequisite cycle is found anywhere in the graph
# V = local courses, E = prerequisite entries
# expected time = O(V + E), extra space = O(V + E)
# assumes bounded ID lengths and average O(1) dictionary lookups
def find_course_order(courses):
    dependents = {}
    state = {}

    # 0 = unvisited, 1 = active on the stack, 2 = finished
    for course_id in courses:
        dependents[course_id] = []
        state[course_id] = 0

    # local prerequisite -> course that needs it; outside IDs stay out of the graph
    for course_id, record in courses.items():
        for prereq in record["prereqs"]:
            if prereq in courses:
                dependents[prereq].append(course_id)

    finished = []

    # start again at each unvisited course -> include disconnected groups
    for start in courses:
        if state[start] != 0:
            continue

        state[start] = 1
        stack = [(start, 0)]

        while stack:
            course_id, next_index = stack[-1]
            neighbors = dependents[course_id]

            if next_index < len(neighbors):
                next_course = neighbors[next_index]

                # save the next position before visiting this neighbor
                stack[-1] = (course_id, next_index + 1)

                if state[next_course] == 1:
                    raise ValueError(
                        f"Prerequisite cycle detected between {course_id} and {next_course}."
                    )

                if state[next_course] == 0:
                    state[next_course] = 1
                    stack.append((next_course, 0))

            else:
                # all dependents finished -> finish this course and leave its stack frame
                state[course_id] = 2
                finished.append(course_id)
                stack.pop()

    finished.reverse()
    return finished
