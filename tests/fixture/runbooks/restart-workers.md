---
title: Restart the payment workers
owner: payments-team
---

# Restart the payment workers

Restart the async workers when the queue depth alarm fires but the
database and Redis are healthy.

## Steps

1. Check queue depth: `rabbitmqadmin list queues name messages`.
2. Restart the workers: `kubectl rollout restart deploy payments-workers`.
3. Wait for the rollout: `kubectl rollout status deploy payments-workers`.
4. Confirm the queue is draining before closing the alert.

## Rollback

A restart has no rollback; if the queue keeps growing, escalate to the
payments-team on-call and consider scaling up with
`kubectl scale deploy payments-workers --replicas=12`.
