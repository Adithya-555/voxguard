"""Low-overhead sequential benchmark for the in-memory audit engine."""

import argparse
import math
import statistics
import time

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
        parser.error("Invalid write or warmup count.")

    service = AuditService()
    details = {"source": "audit-benchmark", "passed": True}

    for _ in range(args.warmup):
        service.append("benchmark-conversation", "warmup", details)

    latencies_ns = []
    start_all = time.perf_counter()

    for _ in range(args.writes):
        start = time.perf_counter_ns()
        service.append("benchmark-conversation", "benchmark_write", details)
        latencies_ns.append(time.perf_counter_ns() - start)

    elapsed = time.perf_counter() - start_all
    integrity_ok = service.verify_integrity()

    print("\nVOXGUARD LOW-OVERHEAD AUDIT BENCHMARK")
    print("--------------------------------------")
    print(f"Writes:              {args.writes:,}")
    print(f"Throughput:          {args.writes / elapsed:,.2f} writes/sec")
    print(f"P50 latency:         {percentile(latencies_ns, 0.50):.4f} ms")
    print(f"P95 latency:         {percentile(latencies_ns, 0.95):.4f} ms")
    print(f"P99 latency:         {percentile(latencies_ns, 0.99):.4f} ms")
    print(f"Mean latency:        {statistics.mean(latencies_ns) / 1_000_000:.4f} ms")
    print(f"Integrity:           {'PASS' if integrity_ok else 'FAIL'}")
    print("--------------------------------------")

    if not integrity_ok:
        raise SystemExit("Audit integrity verification failed.")


if __name__ == "__main__":
    main()
