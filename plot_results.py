
import csv
import math
import statistics
import matplotlib.pyplot as plt

from collections import defaultdict
from pathlib import Path

OUTPUT_DIR = Path("graphs")
OUTPUT_DIR.mkdir(exist_ok=True)

def load_planner_results():
    results = defaultdict(list)

    with open("planner-results.csv", "r") as file:
        reader = csv.DictReader(file)

        for row in reader:
            family = row["family"]
            vertices = int(row["V"])
            edges = int(row["E"])
            runtime = float(row["milliseconds_per_call"])

            results[(family, vertices, edges)].append(runtime)

    return results

def load_room_results():
    results = defaultdict(list)
    room_counts = {}

    with open("room-results.csv", "r") as file:
        reader = csv.DictReader(file)

        for row in reader:
            dataset = row["dataset"]
            sections = int(row["sections"])
            rooms = int(row["rooms_used"])
            runtime = float(row["runtime_ms"])

            results[(dataset, sections)].append(runtime)
            room_counts[(dataset, sections)] = rooms

    return results, room_counts

def save_graph(filename):
    plt.grid(True, alpha=0.25)
    plt.legend()
    plt.tight_layout()

    plt.savefig(OUTPUT_DIR / filename, dpi=300)
    plt.close()

    print(f"Saved graphs/{filename}")

def plot_planner_runtime(results):
    plt.figure(figsize=(10, 6))

    families = sorted(set(key[0] for key in results))

    for family in families:
        points = sorted([
            (vertices, statistics.median(times))
            for (name, vertices, edges), times in results.items()
            if name == family
        ])

        x = [point[0] for point in points]
        y = [point[1] for point in points]

        plt.plot(x, y, marker="o", label=family.title())

    plt.title("Degree Roadmap Planner Runtime")
    plt.xlabel("Number of Courses (V)")
    plt.ylabel("Median Runtime (ms)")

    save_graph("planner_runtime.png")

def plot_planner_complexity(results):
    plt.figure(figsize=(10, 6))

    families = sorted(set(key[0] for key in results))

    for family in families:
        points = sorted([
            (vertices + edges, statistics.median(times))
            for (name, vertices, edges), times in results.items()
            if name == family
        ])

        x = [point[0] for point in points]
        y = [point[1] for point in points]

        plt.plot(x, y, marker="o", label=family.title())

    plt.title("Planner Runtime Relative to V + E")
    plt.xlabel("Combined Input Size (V + E)")
    plt.ylabel("Median Runtime (ms)")

    save_graph("planner_complexity.png")

def plot_room_runtime(results):
    plt.figure(figsize=(10, 6))

    datasets = sorted(set(key[0] for key in results))

    for dataset in datasets:
        points = sorted([
            (sections, statistics.median(times))
            for (name, sections), times in results.items()
            if name == dataset
        ])

        x = [point[0] for point in points]
        y = [point[1] for point in points]

        label = dataset.replace("_", " ").title()

        plt.plot(x, y, marker="o", label=label)

    plt.title("Classroom Assignment Runtime")
    plt.xlabel("Number of Class Sections (n)")
    plt.ylabel("Median Runtime (ms)")

    save_graph("room_runtime.png")

def plot_room_complexity(results):
    plt.figure(figsize=(10, 6))

    datasets = sorted(set(key[0] for key in results))

    for dataset in datasets:
        points = sorted([
            (sections, statistics.median(times))
            for (name, sections), times in results.items()
            if name == dataset
        ])

        sizes = [point[0] for point in points]
        runtimes = [point[1] for point in points]

        baseline = runtimes[0]

        normalized = [
            runtime / baseline for runtime in runtimes
        ]

        label = dataset.replace("_", " ").title()

        plt.plot(
            sizes,
            normalized,
            marker="o",
            label=label
        )

    sizes = sorted(set(key[1] for key in results))
    baseline_n = sizes[0]

    linear = [
        n / baseline_n for n in sizes
    ]

    linearithmic = [
        (n * math.log2(n)) /
        (baseline_n * math.log2(baseline_n))
        for n in sizes
    ]

    plt.plot(
        sizes,
        linear,
        linestyle="--",
        label="Linear Reference: n"
    )

    plt.plot(
        sizes,
        linearithmic,
        linestyle="--",
        label="Linearithmic Reference: n log n"
    )

    plt.title("Classroom Runtime Growth vs. Theoretical References")
    plt.xlabel("Number of Class Sections (n)")
    plt.ylabel("Runtime Growth Relative to Smallest Input")

    save_graph("room_complexity.png")

def plot_room_utilization(room_counts):
    plt.figure(figsize=(10, 6))

    datasets = sorted(set(key[0] for key in room_counts))

    for dataset in datasets:
        points = sorted([
            (sections, rooms)
            for (name, sections), rooms in room_counts.items()
            if name == dataset
        ])

        x = [point[0] for point in points]
        y = [point[1] for point in points]

        label = dataset.replace("_", " ").title()

        plt.plot(x, y, marker="o", label=label)

    plt.title("Classroom Demand by Scheduling Scenario")
    plt.xlabel("Number of Class Sections (n)")
    plt.ylabel("Number of Classrooms Used")

    # Logarithmic scale makes small room counts visible
    plt.yscale("log")

    save_graph("room_utilization.png")

def main():
    planner_results = load_planner_results()
    room_results, room_counts = load_room_results()

    plot_planner_runtime(planner_results)
    plot_planner_complexity(planner_results)

    plot_room_runtime(room_results)
    plot_room_complexity(room_results)
    plot_room_utilization(room_counts)

    print("\nAll graphs generated successfully.")


if __name__ == "__main__":
    main()
