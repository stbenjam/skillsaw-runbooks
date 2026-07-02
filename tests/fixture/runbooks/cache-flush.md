---
title: Flush the Redis cache
---

# Cache flush

Flush the payments Redis cache after a bad deploy poisons cached rates.

## Steps

1. Confirm the bad keys: `redis-cli --scan --pattern 'rates:*' | head`.
2. Flush the rates namespace: `redis-cli --scan --pattern 'rates:*' | xargs redis-cli del`.
3. Watch the cache-hit dashboard until the hit rate recovers above 90%.
