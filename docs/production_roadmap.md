# From FemHack prototype to a real Sahulat service

The current app is a functional hackathon prototype, not a live marketplace. The supplied customer/provider/booking/payment data is synthetic, and the availability file covers only 6–12 December 2026. The wallet is simulated. The roadmap below describes what must change before real households rely on it.

## Current prototype capabilities

- Tool-using specialist agents for home services, health appointments, policy support and wallet safety.
- Provider matching and slot search against the supplied synthetic data.
- Multi-turn session context and SQLite booking/payment history.
- Atomic provider-slot reservation and release on cancellation.
- Explicit confirmation for booking, cancellation and simulated payment.
- Per-session PKR 10,000 simulated spend cap.
- Policy answers grounded in the supplied FAQ, activity traces and redaction of common phone/email/CNIC patterns.

## Required before a public pilot

1. **Real identity and access:** verified sign-in, customer/provider roles, secure session ownership, passwordless or MFA options, and server-side authorization on every booking/payment endpoint.
2. **Live provider operations:** provider onboarding and verification workflow, provider app/portal, live availability synchronization, provider acceptance/decline, rescheduling and notifications.
3. **Real payment integration:** select a licensed payment partner, use hosted/tokenized payment flows, verify signed webhooks, implement idempotency, refunds, reconciliation and fraud monitoring. Never store raw card credentials.
4. **Production data platform:** managed PostgreSQL, backups, migrations, encryption at rest/in transit, retention policies and disaster recovery. Keep synthetic hackathon records separate from live data.
5. **Privacy and security:** consent, data minimization, access controls, audit trails, secret management, rate limiting, abuse detection, vulnerability testing and a documented incident-response process.
6. **Human support:** ticketing and escalation console for complaints, urgent safety issues, disputes and unresolved booking conflicts.
7. **AI reliability:** LLM language understanding with schema-validated tool calls, policy-grounded retrieval, prompt-injection defenses, confidence thresholds, human escalation and continuous evaluation in English and Urdu/Roman Urdu.
8. **Operations:** deploy behind HTTPS, monitoring/alerts, structured logs without PII, latency/cost tracking, uptime checks and support runbooks.

## Production release gates

Do not enable real payments or claim a live booking until identity, authorization, provider acceptance, payment reconciliation, privacy review, security testing, monitoring and support escalation have passed an independent review.
