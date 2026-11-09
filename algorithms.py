# check course data before using it in the planner
# check IDs -> check each course record -> check prerequisite IDs
# return None when valid -> raise ValueError when a check fails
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
