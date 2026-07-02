---
title: Database failover to the replica
owner: storage-team
---

# Database failover

Promote the PostgreSQL replica when the primary is unrecoverable.

## When to use

The primary has been down for more than 5 minutes and
`pg_isready -h db-primary` still fails.

## Steps

1. Freeze writes: `kubectl scale deploy payments-api --replicas=0`.
2. Promote the replica: `patronictl failover --candidate db-replica-1`.
3. Point the service at the new primary: `kubectl apply -f k8s/db-endpoints.yaml`.
4. Unfreeze writes: `kubectl scale deploy payments-api --replicas=6`.
5. Verify: `curl -fsS https://payments.internal/healthz` returns 200.

## Rollback

If the promoted replica misbehaves, repeat the steps with the old primary
as the candidate once it is healthy again. Data written after the failover
must be reconciled first — see the replication lag dashboard.
