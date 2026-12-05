# AI Assistance Log

## AI Tool Used

- ChatGPT (GPT-6)

## Areas of Assistance

- Debugging and reviewing implementation issues.
- Designing unit and concurrency tests.
- Reviewing audit-chain integrity and defensive-copy behaviour.
- Analysing profiling and benchmark results.
- Improving technical documentation.

## Example of a Flawed Suggestion

An initial suggestion involved sorting conversation events during replay. This could have hidden event-ordering violations by changing the original event sequence.

The approach was corrected to preserve the original event order, allowing the invariant engine to identify invalid ordering.

## Developer Verification

Suggested changes were reviewed and executed in the local project. Automated tests, lint checks and benchmark commands were run to verify the implementation.

Final implementation decisions and verification results were checked against the project code and test outputs.
