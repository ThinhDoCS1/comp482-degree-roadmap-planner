
import heapq


def assign_rooms(sections):
    """Assign sections using the minimum number of rooms."""

    ordered = sorted(
        enumerate(sections),
        key=lambda item: item[1][0]
    )

    rooms = []
    assignments = [None] * len(sections)
    room_count = 0

    for index, (start, end) in ordered:
        if rooms and rooms[0][0] <= start:
            _, room = heapq.heappop(rooms)
        else:
            room_count += 1
            room = room_count

        assignments[index] = room
        heapq.heappush(rooms, (end, room))

    return assignments
