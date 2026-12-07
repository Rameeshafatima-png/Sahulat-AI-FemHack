# Sahulat AI — Multi-Agent Everyday Services Concierge

A FemHack 2026 prototype for the Saylani IT × Sahulat task paper (Option 4). It brings home services, health appointments, policy support and safe simulated wallet requests into one conversation.

## Features
- LangGraph orchestrator with separate tool-using specialist classes: Home Services, Health Appointments, Policy & Support, and Wallet Safety.
- Provider search and availability lookup against the supplied synthetic CSV files.
- Grounded policy retrieval from `sahulat_policies_faq.md`.
- Booking creation, cancellation and wallet payment are staged and require a separate `CONFIRM` message.
- PKR 10,000 simulated wallet spend cap per session.
- SQLite persistence for sessions, context, booking history, payments, redacted messages and traces. Confirmed bookings reserve provider/date/time slots atomically; cancellations release them.
- Responsive dark/light emerald UI with a guided booking form that loads real available slots: overview, AI concierge, provider directory, bookings, wallet and agent activity.
- Ten core evaluation scenarios plus ten regression/security checks (20 automated checks total) in `tests/test_app.py`.
- No API key is required for the deterministic local demo. If `GEMINI_API_KEY` is configured, Gemini can optionally extract booking fields from natural language; extracted values are validated against the local service/area/date/slot data and the model cannot execute tools or authorize actions. LangGraph routing is enabled when installed, with a deterministic fallback.

## Dataset used
The app uses the `clean/` files from the provided Sahulat Data Pack:
- `customers.csv` (1,200), `providers.csv` (180), `services.csv` (17)
- `provider_availability.csv` (3,166), `bookings.csv` (8,073)
- `payments.csv` (5,088), `reviews.csv` (2,274; used for provider review counts/averages)
- `sahulat_policies_faq.md`

The data pack README says all records are synthetic. Availability dates are 6–12 December 2026. The app only offers slots present in the file. It does not import or use the messy CSV variants.

## Requirements
- Python 3.10+
- Windows, macOS or Linux

## Run on Windows
1. Extract the project ZIP.
2. Open PowerShell in the extracted `Sahulat_AI_Project` folder.
3. Run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
# Optional: open .env and add GEMINI_API_KEY
python -m uvicorn app.main:app --reload
```

4. Open `http://127.0.0.1:8000`.
5. API docs: `http://127.0.0.1:8000/docs`.

The app works without a Gemini key. When configured, Gemini only extracts candidate booking fields; it does not execute tools or confirm actions. Messages containing likely precise addresses or contact details are not sent to Gemini. Never commit `.env`.

You can also double-click `run.bat` on Windows.

## Demo flow
1. Open **Find providers**, choose a service, click **Book with Sahulat**, then select Clifton, 8 December 2026 and 11:00. The form loads available slots from the actual supplied CSV. Alternatively, ask AI Concierge: `Book a plumber in Clifton on 2026-12-08 at 11:00`.
2. The agent checks the actual provider and availability rows. If that exact slot is unavailable, it will tell you and suggest actual slots where possible.
3. Review the provider, rating, area and dataset price range. Reply `CONFIRM` to create a booking or `NO` to discard it.
4. Ask `What is the refund policy?` to see text retrieved from the policy file.
5. Ask `Pay 500 PKR from my wallet`; the app stages the payment. Reply `CONFIRM` to record a simulated payment. No real money moves.
6. Open **Agent activity** to inspect the trace, and **My bookings** / **Wallet** to inspect persisted records.

Use the customer profile `C00001` as the default demo household. This is a synthetic customer ID from the provided dataset.

## Evaluation and tests
Run:

```powershell
python scripts/run_eval.py
```

The report records all 20 automated checks: the 10 required core scenarios plus regression checks for multi-turn booking memory, alternate time selection, real slot reservation, cancellation release, common date/time formats, PII redaction, comma-formatted wallet amounts, provider review aggregation, and optional-LLM fallback.

The script runs all 20 automated checks and writes `docs/evaluation_report.json` plus `docs/eval_junit.xml`. The suite includes the 10 required core scenarios and ten regression/security checks. The pass rate is the observed result for the environment where the script was run; do not claim a 100% pass rate unless the report shows it.

The ten core scenarios cover API health, grounded refund policy, payment-failure policy, missing booking information, real provider availability lookup, confirmation-gated booking, confirmation-gated payment, payment persistence, unsafe request refusal and session spending limit. See `docs/test_cases.md` for all 20 cases and observed outcomes.

## Persistence proof
SQLite is created at `app/sahulat.db` on first run. To verify persistence, create a confirmed booking, stop the server, restart it and revisit **My bookings**. The booking remains because it is stored in SQLite. Do not delete `app/sahulat.db` between runs if you want to preserve the demo history.

## Architecture
See [`docs/architecture.md`](docs/architecture.md) for the data-flow diagram and request lifecycle, [`docs/test_cases.md`](docs/test_cases.md) for the observed test table, [`docs/production_roadmap.md`](docs/production_roadmap.md) for the path to a real service, and [`docs/synopsis.md`](docs/synopsis.md) for the one-page synopsis.

## AI tool declaration
AI coding assistance was used to draft and review parts of the code and documentation. The submitted implementation should be reviewed, run and understood by the participant. Be prepared to explain the orchestrator, specialist routing, confirmation gate, SQLite persistence, policy retrieval and tests.

## Limitations and honest reporting
- This is a hackathon prototype using synthetic data, not a production service marketplace.
- The wallet is simulated; there is no real payment integration.
- The data pack only contains provider availability for 6–12 December 2026.
- The specialist tool execution is deterministic and safety-first. LangGraph routes requests to dedicated bounded agents. Gemini is optional and only extracts candidate booking fields; without a key, the local parser remains active. This is not represented as a free-form autonomous general-purpose LLM.
- Human support handoff and real provider notifications are not integrated.
- Provider prices are dataset ranges; a provider must confirm the final quote before work starts, as stated in the policy file.

## License
For educational hackathon use. Respect the original FemHack/Sahulat task-paper and data-pack terms.
