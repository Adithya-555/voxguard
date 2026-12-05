# VoxGuard — Technical Submission

**Candidate:** Adithya Mohanan
**College Roll Number:** 23BCE7300
**Problem:** Problem 4 — AI Voice Agent Safety & Invariant Verification
**GitHub Repository:** https://github.com/Adithya-555/voxguard
**Frozen Commit SHA:** [ADD FINAL COMMIT SHA BEFORE SUBMISSION]

## 1. Problem Definition

Autonomous voice agents can interact with external tools, execute actions and handle sensitive information. These capabilities introduce risks such as unauthorized actions, incorrect tool execution sequences, missing human approvals and exposure of personally identifiable information.

VoxGuard addresses the need for a repeatable validation and auditing framework that checks these interactions against defined policies and execution invariants.

## 2. Solution Approach and Use Case

VoxGuard accepts conversation data and evaluates it through a modular pipeline.

The invariant engine checks authorization, event ordering, tool-call/result consistency, duplicate identifiers and human approval requirements. The policy engine evaluates actions against configurable YAML rules. Additional detectors identify potential PII exposure and other policy violations.

The resulting evaluation contains the detected violations and their associated information. This allows an application to inspect potentially unsafe agent behaviour rather than relying entirely on manual conversation review.

## 3. UI and Interface

VoxGuard currently exposes a REST API rather than a separate graphical dashboard.

- `GET /health` checks service health.
- `POST /v1/evaluate` submits a conversation for evaluation.

FastAPI provides the HTTP interface, while the request and response models are maintained separately in the API schema module.

## 4. System Architecture and Technical Approach

The implementation is divided into API, domain, engine, detector, audit, infrastructure and worker modules.

The evaluation engine coordinates policy evaluation and invariant verification. YAML files provide configurable policy definitions. Pydantic models represent the domain objects and validate structured inputs.

SQLAlchemy is used for persistence. The audit service maintains SHA-256 hash-linked records, with each record referencing the previous record. Integrity verification recomputes the hashes and checks the sequence.

## 5. Invariants, Concurrency and Edge Conditions

The invariant checks cover:

- Protected actions without valid prior authorization.
- Tool results without matching calls.
- Invalid event ordering.
- Duplicate tool-call identifiers.
- Tool calls without matching results.
- High-risk actions without separate human approval.
- Duplicate authorization and human-approval evidence identifiers.

Audit appends use a re-entrant lock to protect sequence assignment and hash-chain updates within a process. Defensive copies prevent callers from modifying stored audit details through external references.

The audit service was tested with concurrent writes, and integrity verification passed across repeated stress tests.

## 6. Empirical Benchmarks

The current automated test suite reports 120 passing tests.

The bundled sample dataset achieved 2/2 expected outcomes, and the adversarial dataset achieved 4/4 expected outcomes.

A separate in-memory audit benchmark with 20,000 writes produced:

| Metric | Result |
|---|---:|
| Throughput | 10,373.68 writes/sec |
| P50 latency | 0.0766 ms |
| P95 latency | 0.1810 ms |
| P99 latency | 0.2820 ms |

Integrity verification passed after the benchmark. These measurements represent a local, single-process in-memory test, not persistent database performance.

## 7. Trade-offs and Scalability

The implementation prioritises deterministic checks, modularity and reproducible evaluation. YAML policies make rule changes easier without embedding every policy directly in application code.

The current audit lock protects threads within one process; distributed coordination would require additional mechanisms. The hash chain is tamper-evident but requires an external trusted anchor or write-once storage for stronger immutability guarantees.

Authorization evidence currently relies on trusted application inputs rather than independent cryptographic identity verification. PII detection is pattern-based and is not exhaustive.

The evaluation datasets and benchmarks provide an initial performance baseline, but production-scale operation at 100,000 daily calls requires further load testing and database benchmarking.

## 8. AI Assistance Audit Log

ChatGPT (GPT-6) was used as an assistance tool during development for debugging, code review, test design, performance analysis and documentation refinement.

The developer reviewed and executed suggested changes, ran the test suite and checked benchmark results.

One flawed suggestion involved sorting conversation events during replay. This could have hidden event-ordering violations. The approach was corrected to preserve the original event sequence so that the invariant engine could detect ordering problems.

Final implementation decisions and verification results were checked against the project code and test outputs.
