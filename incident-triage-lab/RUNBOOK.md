# L1 runbook: BLR ticketing alerts

1. **Acknowledge and scope.** Open an incident record. Capture the UTC first/last timestamps, site, service, unique signals, and affected users if known. Treat the HYD alert as separate unless later evidence supports a common dependency.
2. **Validate by layer.** Compare the monitoring view with your approved service dashboard and check existing incident and maintenance records. Confirm whether the configured resolver is returning answers, whether approved probes can reach the expected TCP port, and whether the application health check is reporting 5xx. Use approved read-only checks; do not restart services or alter DNS based on this lab.
3. **Escalate with evidence.** Follow the local incident policy. Share the known scope, timeline, log excerpts with sensitive fields removed, what you checked, and what is still unknown. Ask the relevant team to verify dependencies rather than declaring a root cause.
4. **Monitor and close.** Verify recovery with independent evidence, confirm the affected workflow works again, and document the resolution, owner, and follow-up per local procedure.

Example handoff:

> P1 candidate: BLR ticketing. From 04:30 to 04:34 UTC, monitoring recorded DNS timeout, TCP failure, and HTTP 5xx signals. Three unique events, two critical. User impact and root cause are not confirmed. Please compare resolver and application health with the maintenance record. HYD ticketing has a separate TCP failure; no shared cause confirmed.
