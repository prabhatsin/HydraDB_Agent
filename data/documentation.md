# payment-service — Engineering Documentation

## Overview
`payment-service` is the core microservice that processes customer payments,
handles retries on transient failures, and writes reconciliation records to
the ledger database. It is owned by the Payments team (manager: Marcus Reyes;
engineers: Ada Chen, Sofia Petrov).

## Architecture
As of the July 2026 migration, `payment-service` writes to a sharded
Postgres cluster (previously a single instance). Sharding was the pilot
rollout of the broader `database-scaling-initiative` led by Devon Blake.

## Retry Queue
The retry queue (built by Sofia Petrov, shipped 2026-08-10) re-attempts
charges that fail due to transient network errors. Each retry is supposed
to be deduplicated via an idempotency key. A bug in the idempotency key
generator — it treats "timed out" the same as "failed" — can cause a
successful-but-slow charge to be retried and double-charged. This is the
root cause of GitHub issue #421.

## On-call / Escalation
Customer-reported payment issues are triaged by Tomas Weber (Support) and
Leila Haddad (Product). P1 bugs get filed directly to the Payments team
and paged to Marcus Reyes for deploy approval.

## Related Projects
- `database-scaling-initiative` (Devon Blake): sharding strategy this
  service pilots.
- `orders-service` (Sofia Petrov): downstream consumer, scheduled to
  migrate onto the shared cluster in Q4 2026.
