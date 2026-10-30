
# Runbook: Database Connection Pool Exhaustion

## Symptoms
Applications may return HTTP 500 errors, database connection
timeouts, and increased request latency. Metrics may show that
all available database connections are in use.

## Investigation
Check active connections, connection acquisition timeouts,
pool maximum size, request volume, and database response time.
Inspect recent deployments for changes to pool configuration.
Confirm whether database connections are being released correctly.

## Remediation
Follow the service's approved operational procedure. If a recent
deployment is strongly implicated, compare the current configuration
with the last known good version and request approval before rollback.
Do not increase pool size without checking database capacity.

## Verification
After an approved change, monitor error rate, request latency,
active connections, and connection acquisition timeouts.
Declare recovery only when the relevant metrics return to acceptable
levels for the required observation period.
