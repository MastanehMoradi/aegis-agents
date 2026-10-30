
# Runbook: Errors After Deployment

## Symptoms
HTTP 5xx errors or elevated latency begin shortly after a release.

## Investigation
Compare the incident start time with deployment events. Inspect
application logs, health checks, configuration changes, and dependency
failures. Compare the current version with the last known good version.

## Remediation
If evidence links the regression to a release, follow the approved
rollback process and obtain required authorization. Do not roll back
solely because a deployment happened near the incident start time.

## Verification
Check service health, error rates, latency, and dependency metrics.
Record the deployment version and observed outcome in the incident report.
