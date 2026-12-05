"""Dedicated benchmark for the in-memory VoxGuard audit engine."""

import argparse
import math
import statistics
import time
import tracemalloc

from voxguard.audit.audit_service import AuditService


def percentile(values: list[int], percent: float) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(percent * len(ordered)) - 1)
    return ordered[index] / 1_000_000


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--writes", type=int, default=20000)
    parser.add_argument("--warmup", type=int, default=1000)
    args = parser.parse_args()

    if args.writes <= 0 or args.warmup < 0:
        parser.error("writes must be positive and warmup cannot be negative")

    service = AuditService()
    details = {"source": "audit-benchmark", "passed": True}

    for index in range(args.warmup):
        service.append("benchmark-conversation", "warmup", details)

    latencies_ns: list[int] = []

    tracemalloc.start()
    overall_start = time.perf_counter()

    for index in range(args.writes):
        start = time.perf_counter_ns()
        service.append("benchmark-conversation", "benchmark_write", details)
        latencies_ns.append(time.perf_counter_ns() - start)

    elapsed = time.perf_counter() - overall_start
    current_memory, peak_memory = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    integrity_start = time.perf_counter()
    integrity_ok = service.verify_integrity()
    integrity_elapsed = time.perf_counter() - integrity_start

    print("\nVOXGUARD IN-MEMORY AUDIT BENCHMARK")
    print("-----------------------------------")
    print(f"Measured writes:       {args.writes:,}")
    print(f"Warmup writes:         {args.warmup:,}")
    print(f"Total records:         {len(service.records):,}")
    print(f"Elapsed time:          {elapsed:.6f} seconds")
    print(f"Throughput:            {args.writes / elapsed:,.2f} writes/sec")
    print(f"P50 append latency:    {percentile(latencies_ns, 0.50):.4f} ms")
    print(f"P95 append latency:    {percentile(latencies_ns, 0.95):.4f} ms")
    print(f"P99 append latency:    {percentile(latencies_ns, 0.99):.4f} ms")
    print(f"Mean append latency:   {statistics.mean(latencies_ns) / 1_000_000:.4f} ms")
    print(f"Current traced memory: {current_memory / (1024 * 1024):.2f} MiB")
    print(f"Peak traced memory:    {peak_memory / (1024 * 1024):.2f} MiB")
    print(f"Integrity check:       {'PASS' if integrity_ok else 'FAIL'}")
    print(f"Integrity check time:  {integrity_elapsed:.4f} seconds")
    print("-----------------------------------")

    if not integrity_ok:
        raise SystemExit("Audit integrity verification failed.")


if __name__ == "__main__":
    main()
