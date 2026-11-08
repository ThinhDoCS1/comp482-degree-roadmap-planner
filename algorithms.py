# check the course dictionary and outside IDs
# check each record -> admission flag and prerequisite list
# return None when valid -> raise ValueError when a declaration is invalid
def _validate_course_data(courses, known_external):
    if not isinstance(courses, dict):
        raise ValueError("courses must be a dictionary.")

    if not isinstance(known_external, set):
        raise ValueError("known_external must be a set.")

    # check IDs before looking up any prerequisite
    for course_id in courses:
        if not isinstance(course_id, str) or not course_id.strip():
            raise ValueError("Local course IDs must be nonblank strings.")

    for external_id in known_external:
        if not isinstance(external_id, str) or not external_id.strip():
            raise ValueError("External IDs must be nonblank strings.")

        if external_id in courses:
            raise ValueError(f"ID {external_id} cannot be both local and external.")

    for course_id, record in courses.items():
        if not isinstance(record, dict):
            raise ValueError(f"Course {course_id}: record must be a dictionary.")

        prereqs = record.get("prereqs")

        if not isinstance(prereqs, list):
            raise ValueError(f"Course {course_id}: prereqs must be a list.")

        if not isinstance(record.get("requires_admission"), bool):
            raise ValueError(
                f"Course {course_id}: requires_admission must be True or False."
            )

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
