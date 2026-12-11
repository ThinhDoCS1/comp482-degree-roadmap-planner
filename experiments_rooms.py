
import csv
import random
import time
import statistics

from rooms import assign_rooms

SIZES = [100, 500, 1000, 5000, 10000]
TRIALS = 5

def generate_non_overlapping(n):
    return [(i, i + 1) for i in range(n)]

def generate_fully_overlapping(n):
    return [(0, 10) for _ in range(n)]

def generate_partially_overlapping(n):
    return [(i, i + 3) for i in range(n)]

def generate_random(n):
    rng = random.Random(42)
    sections = []

    for _ in range(n):
        start = rng.randint(0, 1000)
        duration = rng.randint(1, 60)
        end = start + duration

        sections.append((start, end))

    return sections

def benchmark(sections):
    runtimes = []

    assign_rooms(sections)

    for _ in range(TRIALS):
        start_time = time.perf_counter()

        assignments = assign_rooms(sections)

        end_time = time.perf_counter()

        elapsed_ms = (end_time - start_time) * 1000
        runtimes.append(elapsed_ms)

    rooms_used = len(set(assignments))

    return runtimes, rooms_used

def run_experiments():
    datasets = {
        "non_overlapping": generate_non_overlapping,
        "fully_overlapping": generate_fully_overlapping,
        "partially_overlapping": generate_partially_overlapping,
        "random": generate_random
    }

    results = []

    for name, generator in datasets.items():
        for n in SIZES:

            sections = generator(n)

            runtimes, rooms_used = benchmark(sections)

            median_runtime = statistics.median(runtimes)

            print(
                f"{name:24} "
                f"n={n:6} "
                f"rooms={rooms_used:6} "
                f"median={median_runtime:.6f} ms"
            )

            for trial, runtime in enumerate(runtimes, start=1):
                results.append([
                    name,
                    n,
                    trial,
                    rooms_used,
                    runtime
                ])

    with open("room-results.csv", "w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            "dataset",
            "sections",
            "trial",
            "rooms_used",
            "runtime_ms"
        ])

        writer.writerows(results)

    print(
        f"\nSaved {len(results)} measured samples "
        "to room-results.csv"
    )


if __name__ == "__main__":
    run_experiments()
