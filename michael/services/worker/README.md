# Worker

Worker execution is intentionally not enabled until durable claim/lease semantics,
retry policy, idempotency keys and a dead-letter strategy are implemented. Do not
poll and execute arbitrary jobs with a service-role key without those safeguards.
