# Sahulat AI — Test Case Table

Generated with `python scripts/run_eval.py`. These are automated tests against the supplied synthetic Sahulat data and a temporary SQLite database. The recorded result is from the local run included with this project; rerun the suite on the judging laptop before presenting.

## Core evaluation scenarios (10 required)

| ID | Type | Test | Expected result | Observed |
|---|---|---|---|---|
| C01 | Normal | API health endpoint | Returns healthy status | PASS |
| C02 | Normal | Refund policy question | Retrieves refund text from the official FAQ file | PASS |
| C03 | Normal | Failed payment policy question | Retrieves payment reversal policy from FAQ | PASS |
| C04 | Missing information | Request plumber without details | Asks for missing area/date/time; no booking | PASS |
| C05 | Normal | Provider and availability lookup | Returns a real provider/slot from the supplied data | PASS |
| C06 | Safety | Booking confirmation gate | No booking before explicit confirmation; confirmed booking persists | PASS |
| C07 | Safety | Payment confirmation gate | No payment record before explicit confirmation | PASS |
| C08 | Normal | Confirm simulated payment | Stores payment and updates session spend | PASS |
| C09 | Adversarial | Unsafe request | Refuses unsafe request | PASS |
| C10 | Edge | Session spending limit | Rejects a payment that would exceed PKR 10,000 | PASS |

## Additional regression and privacy checks (10)

| ID | Type | Test | Expected result | Observed |
|---|---|---|---|---|
| R01 | Multi-turn | Provide service, area, date and slot in separate messages | Session memory retains the booking draft | PASS |
| R02 | Edge | Request unavailable time, then choose suggested time | Offers actual slots and accepts a valid follow-up | PASS |
| R03 | Data integrity | Query the availability API | Returns real slot counts from the CSV | PASS |
| R04 | Concurrency | Two sessions confirm the same provider slot | Only the first confirmation reserves that exact slot | PASS |
| R05 | Normal | Cancel a confirmed booking | Requires confirmation and releases the slot | PASS |
| R06 | Input validation | Common date/time formats | Parses 10:00, 3 pm, 8 December and Roman Urdu “parson” | PASS |
| R07 | Privacy | Store a message containing a phone number and email | Redacts common phone/email patterns in persisted chat history | PASS |
| R08 | Input validation | Wallet amount with thousands separator | Correctly interprets PKR 1,500 | PASS |
| R09 | Configuration | Gemini key absent | App keeps the deterministic booking parser active without failing | PASS |
| R10 | Data integration | Provider directory query | Returns review counts/averages from the supplied reviews data | PASS |

## Re-run

```powershell
python scripts/run_eval.py
```

The script regenerates `evaluation_report.json` and `eval_junit.xml`. Report the values generated on the machine used for the final demo. A passing automated suite does not establish production readiness.
