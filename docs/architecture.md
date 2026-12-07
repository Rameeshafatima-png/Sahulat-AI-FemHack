# Sahulat AI — Architecture

```mermaid
flowchart TD
    U[Household user] --> UI[Responsive Sahulat web UI]
    UI --> API[FastAPI REST API]
    API --> ORCH[Orchestrator / LangGraph router]
    ORCH --> HOME[Home Services Agent]
    ORCH --> HEALTH[Health Appointments Agent]
    ORCH --> POLICY[Policy & Support Agent]
    ORCH --> WALLET[Wallet Safety Agent]
    HOME --> SEARCH[Provider + availability lookup tool]
    HEALTH --> SEARCH
    POLICY --> FAQ[Policy FAQ retrieval]
    WALLET --> LIMIT[Session spend guardrail]
    SEARCH --> DB[(SQLite: providers, services, slots)]
    FAQ --> DOC[Official synthetic policy markdown]
    LIMIT --> CONF[Explicit confirmation gate]
    CONF --> DB2[(SQLite: bookings, payments, sessions, slot reservations)]
    ORCH --> TRACE[Agent trace + application logs]
    TRACE --> DB2
    UI --> HISTORY[Bookings, wallet, trace views]
    HISTORY --> DB2
```

## Specialist implementation

`app/specialists.py` contains separate bounded agent classes: `HomeServicesAgent`, `HealthAppointmentsAgent`, `PolicySupportAgent` and `WalletSafetyAgent`. Each owns its permitted tools. `app/graph.py` provides LangGraph orchestration and a deterministic fallback router. Optional Gemini extraction in `app/llm.py` can normalize booking fields; it cannot execute tools or commit actions, and every extracted field is checked against local data. `app/agents.py` coordinates conversation memory and confirmation state.

The provider directory includes a guided booking dialog. It queries `/api/availability` and displays only unreserved slots found in the source CSV. Booking confirmation atomically reserves the provider/date/time tuple in SQLite; cancellation releases it. Wallet confirmation uses an atomic session-limit update.

## Request lifecycle
1. The UI sends a session ID and message to FastAPI.
2. The orchestrator classifies the request and hands it to a specialist route.
3. The specialist retrieves data from the supplied synthetic dataset or policy document.
4. Any booking, cancellation or simulated wallet charge is staged as a pending action.
5. Only a separate explicit `CONFIRM` message commits the action.
6. Session state, bookings, payments, messages and trace events are persisted in SQLite.

## Guardrails
- PKR 10,000 maximum simulated wallet spend per session.
- Explicit confirmation before booking creation, cancellation and payment.
- No real payment gateway is connected.
- Traces store event summaries, not message bodies, phone numbers, emails or customer names. Persisted chat messages redact common phone, email and CNIC patterns.
- Unsafe and out-of-scope requests are refused.
- Provider availability is read from the supplied 6–12 December 2026 availability file; the app does not fabricate slots.

## Framework note
The project uses LangGraph for routing when installed and retains a deterministic fallback. Optional Gemini extraction can normalize candidate booking fields; it is disabled without an API key, does not execute tools, validates values against local data, and skips messages that appear to contain precise addresses or contact details. The core product remains usable without an external model.
