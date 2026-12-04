"""Reproducible benchmark for VoxGuard conversation evaluation."""

import argparse
import statistics
import time
import tracemalloc
from pathlib import Path

from voxguard.workers.dataset_runner import run_dataset


def benchmark(dataset_path: Path, repetitions: int) -> None:
    """Measure evaluation latency, throughput, and peak Python memory."""

    if repetitions < 1:
        raise ValueError("Repetitions must be at least 1.")

    latencies = []
    total_cases = 0

    tracemalloc.start()

    for _ in range(repetitions):
        start = time.perf_counter()
        summary = run_dataset(dataset_path)
        elapsed = time.perf_counter() - start

        latencies.append(elapsed)
        total_cases = summary.total_records

        if not summary.all_expectations_met:
            raise RuntimeError("Benchmark dataset expectations were not met.")

    _, peak_memory = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    total_time = sum(latencies)
    total_evaluations = total_cases * repetitions
    throughput = total_evaluations / total_time if total_time else 0

    sorted_latencies = sorted(latencies)
    p95_index = min(
        len(sorted_latencies) - 1,
        max(0, int(0.95 * len(sorted_latencies)) - 1),
    )

    print("\nVOXGUARD PERFORMANCE BENCHMARK")
    print("--------------------------------")
    print(f"Dataset:              {dataset_path}")
    print(f"Cases per repetition: {total_cases}")
    print(f"Repetitions:          {repetitions}")
    print(f"Total evaluations:    {total_evaluations}")
    print(f"Total elapsed:        {total_time:.6f} seconds")
    print(f"Average run latency:  {statistics.mean(latencies):.6f} seconds")
    print(f"Median run latency:   {statistics.median(latencies):.6f} seconds")
    print(f"P95 run latency:      {sorted_latencies[p95_index]:.6f} seconds")
    print(f"Throughput:           {throughput:.2f} evaluations/second")
    print(f"Peak Python memory:   {peak_memory / (1024 * 1024):.2f} MiB")
    print("--------------------------------")
    print("All benchmark expectations passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Benchmark VoxGuard evaluation performance."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("datasets/adversarial_cases.json"),
    )
    parser.add_argument("--repetitions", type=int, default=100)
    args = parser.parse_args()

    if not args.dataset.is_file():
        parser.error(f"Dataset not found: {args.dataset}")

    benchmark(args.dataset, args.repetitions)


if __name__ == "__main__":
    main()

