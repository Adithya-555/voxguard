# VoxGuard
### AI Voice Agent Safety & Invariant Verification

## About

VoxGuard is a project focused on checking the safety and correctness of AI voice-agent interactions.

Voice agents can call external tools, perform actions and handle information during conversations. This creates situations where an agent might perform an action without authorization, expose sensitive information or execute tool operations in an incorrect order.

VoxGuard evaluates these interactions against configurable policies and execution invariants. It identifies potential violations and maintains an audit trail that can be verified later.

## Core Features

- **Policy evaluation:** Evaluates agent actions against configurable YAML policies.
- **Invariant verification:** Checks authorization, tool-call/result consistency, event ordering and duplicate identifiers.
- **Human approval checks:** Verifies approval requirements for high-risk actions.
- **PII detection:** Identifies potential exposure of sensitive information in agent messages.
- **Audit trail:** Maintains SHA-256 hash-linked audit records.
- **Concurrency safety:** Uses a re-entrant lock to protect concurrent audit appends within one process.
- **Integrity verification:** Checks the sequence and hashes of stored audit records.
- **REST API:** Provides endpoints for conversation evaluation and service health checks.
- **Automated testing:** Includes unit, integration and adversarial test cases.

## Architecture

```text
             Conversation Input
                     |
                     v
                  API Layer
                     |
                     v
             Evaluation Engine
                     |
          +----------+----------+
          |          |          |
          v          v          v
      Invariant   Policy     Safety
       Engine     Engine    Detectors
          |          |          |
          +----------+----------+
                     |
                     v
              Evaluation Result
                     |
          +----------+----------+
          |                     |
          v                     v
      Persistence          Audit Service
                                |
                                v
                         SHA-256 Hash Chain
                                |
                                v
                       Integrity Verification
```

## Project Structure

```text
voxguard/
├── datasets/
├── policies/
├── scripts/
├── src/
│   └── voxguard/
│       ├── api/
│       ├── audit/
│       ├── core/
│       ├── detectors/
│       ├── domain/
│       ├── engine/
│       ├── infrastructure/
│       ├── monitoring/
│       └── workers/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── adversarial/
├── Dockerfile
├── docker-compose.yml
├── requirements-lock.txt
└── pyproject.toml
```

## Running the Project

### Requirements

- Python 3.11
- Docker Desktop
- Docker Compose

### Run the evaluation dataset

From the project root:

```bash
docker compose run --build --rm voxguard python -m voxguard.workers.dataset_runner
```

This builds the container and runs the bundled evaluation dataset.

### Start the API

```bash
docker compose up --build -d
```

Check the service:

```bash
curl http://localhost:8000/health
```

Stop the service:

```bash
docker compose down
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks service health |
| POST | `/v1/evaluate` | Evaluates a conversation |

Request and response models are defined in `src/voxguard/api/schemas.py`.

## Tests

Install the pinned dependencies:

```bash
pip install -r requirements-lock.txt
```

Run the tests:

```bash
pytest -q
```

Run code-quality checks:

```bash
ruff check src tests scripts
```

The current test suite contains 120 passing tests. It includes checks for policy evaluation, invariant verification, audit integrity, concurrent appends and defensive-copy behavior.

## Audit Benchmark

The in-memory audit service was benchmarked with 20,000 writes.

| Metric | Result |
|---|---:|
| Throughput | 10,373.68 writes/sec |
| P50 latency | 0.0766 ms |
| P95 latency | 0.1810 ms |
| P99 latency | 0.2820 ms |
| Integrity verification | PASS |

These are local, single-process in-memory measurements. They do not represent persistent database performance or establish production capacity.

## Limitations

- The hash chain is tamper-evident, not independently immutable. External hash anchoring or write-once storage would provide stronger guarantees.
- The audit lock protects concurrent operations within one process. Multi-process and distributed coordination require additional mechanisms.
- Authorization and human-approval evidence rely on trusted application inputs; independent cryptographic identity verification is not implemented.
- PII detection uses defined patterns and does not cover every possible form of sensitive information.
- Production-scale performance at 100,000 daily calls has not yet been established through deployment testing.

## Reproducibility

Dependencies are pinned in `requirements-lock.txt`. Docker Compose provides a repeatable way to build and run the evaluation pipeline.
