# Sahulat AI — Intelligent Multi-Agent Services Concierge

<p align="center">
  <strong>One Platform. Every Household Service. One Intelligent Assistant.</strong>
</p>

<p align="center">
  An AI-powered multi-agent concierge designed to simplify everyday services for Pakistani households through intelligent conversations, verified dataset-based provider discovery, appointment booking, policy assistance, and secure simulated payments.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Project-FemHack%202026-16A36A?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Track-AI%20%26%20Data%20Science-2563EB?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Framework-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
</p>

---

## Overview

Sahulat AI is a multi-agent everyday services concierge developed for the **Saylani IT × FemHack 2026** Final-Year AI & Data Science challenge.

The project addresses a common problem faced by households: finding reliable service providers, scheduling appointments, understanding service policies, and managing everyday service requests across different platforms.

Instead of navigating multiple applications, users can interact with one intelligent assistant.

Sahulat AI brings together:

- Home service discovery and booking.
- Healthcare appointment assistance.
- Policy and customer support.
- Simulated wallet transactions.
- Persistent booking history.
- Context-aware conversational interactions.
- Agent activity tracking and evaluation.

The application uses the synthetic Sahulat Data Pack provided for the FemHack challenge.

## Product Vision

**Making everyday services simpler, safer, and more accessible for everyone.**

Sahulat AI aims to evolve into a unified digital services platform for Pakistani households, with support for English and Roman Urdu interactions and a foundation for future integrations.

## Key Features

### 1. Multi-Agent AI Architecture

A central orchestrator coordinates specialised agents according to the user's request.

| Agent | Responsibility |
|---|---|
| Orchestrator | Understands requests and routes tasks |
| Home Services Agent | Provider discovery, availability and booking |
| Health Appointments Agent | Healthcare appointment assistance |
| Policy & Support Agent | Retrieves answers from the supplied policy FAQ |
| Wallet Safety Agent | Handles simulated payment requests safely |

### 2. Intelligent Home Service Booking

- Search providers using the supplied dataset.
- Filter by service and location.
- Check actual provider availability.
- Review provider ratings and price ranges.
- Collect missing booking information across conversations.
- Request explicit confirmation before creating a booking.
- Cancel bookings and release reserved slots.

### 3. Healthcare Appointment Assistance

The Health Appointments Agent handles healthcare-related appointment requests and routes them through the supported booking workflow.

### 4. Grounded Policy Retrieval

The Policy & Support Agent retrieves information from the supplied `sahulat_policies_faq.md` file.

It supports policy-related questions without inventing unsupported policy answers.

### 5. Secure Simulated Wallet

- Simulated PKR wallet transactions.
- Explicit confirmation before payments.
- PKR 10,000 per-session spending limit.
- Persistent payment records.
- No real money is transferred.

### 6. Conversational Memory

Sahulat AI maintains conversational context and stores relevant session information.

Users can continue multi-step booking conversations without repeatedly entering every detail.

### 7. Persistent Storage

SQLite provides persistent storage for:

- Sessions and conversation context.
- Booking records.
- Payment records.
- Redacted messages.
- Agent execution traces.

Confirmed bookings reserve provider availability slots, while cancellations release them.

### 8. Agent Activity & Monitoring

Inspect agent activity and tool execution through the application's activity interface.

The system records execution events, errors and relevant tool activity to support debugging and evaluation.

### 9. Modern User Interface

- Premium dark and light themes.
- Emerald-green visual identity.
- Responsive dashboard.
- AI concierge interface.
- Provider directory.
- Booking management.
- Wallet overview.
- Agent activity monitoring.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Programming Language | Python |
| Backend | FastAPI |
| Agent Orchestration | LangGraph (optional installation with fallback) |
| AI Integration | Google Gemini (optional) |
| Database | SQLite |
| Data Processing | Pandas |
| Interface | Responsive web UI |
| Logging | Python Logging |
| Testing | Pytest |
| Data Source | Synthetic Sahulat Data Pack |

### AI Implementation

The application uses a safety-first agent architecture.

LangGraph routing is enabled when its dependency is installed. A deterministic local fallback supports the application when it is unavailable.

Gemini is optional and can extract candidate booking fields from natural language. Extracted values are validated against local data before being used.

The model cannot independently authorize bookings or payments.

---

## System Architecture

```mermaid
flowchart TD
    A[User Interface] --> B[FastAPI Backend]
    B --> C[Orchestrator Agent]

    C --> D[Home Services Agent]
    C --> E[Health Appointments Agent]
    C --> F[Policy and Support Agent]
    C --> G[Wallet Safety Agent]

    D --> H[Provider Search and Availability]
    E --> I[Appointment Tools]
    F --> J[Policy FAQ Retrieval]
    G --> K[Simulated Wallet]

    H --> L[Confirmation and Safety Layer]
    I --> L
    J --> L
    K --> L

    L --> M[SQLite Database]
    M --> N[Booking History and Agent Traces]
```

## Dataset

The application uses the clean synthetic datasets provided in the Sahulat Data Pack.

| Dataset | Records | Purpose |
|---|---:|---|
| Customers | 1,200 | Customer profiles |
| Providers | 180 | Service provider information |
| Services | 17 | Service catalogue |
| Bookings | 8,073 | Booking history |
| Payments | 5,088 | Payment records |
| Availability | 3,166 | Provider time slots |
| Reviews | 2,274 | Ratings and reviews |

**Important:** The provided availability dataset covers 6–12 December 2026. The application checks the supplied availability records instead of generating fictional booking slots.

All supplied records are synthetic and intended for educational use.

---

## Installation & Setup

### Prerequisites

- Python 3.10 or higher.
- Git.
- Windows, macOS or Linux.
- Internet connection for installing dependencies.

### 1. Clone the Repository

```bash
git clone https://github.com/Rameeshafatima-png/Sahulat-AI-FemHack-2026.git
```

### 2. Navigate to the Project

```bash
cd Sahulat-AI-FemHack-2026
```

### 3. Create a Virtual Environment

**Windows:**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Configure Environment Variables

```powershell
Copy-Item .env.example .env
```

Gemini integration is optional. If enabled, configure your Gemini API key in the local `.env` file.

Never commit API keys, passwords or private credentials.

### 6. Run the Application

```bash
python -m uvicorn app.main:app --reload
```

### 7. Open the Application

| Resource | URL |
|---|---|
| Sahulat AI Dashboard | http://127.0.0.1:8000 |
| FastAPI Documentation | http://127.0.0.1:8000/docs |

---

## How to Use

### Example 1 — Book a Home Service

```text
User:
I need a plumber in Clifton.

Sahulat AI:
I'll help you find an available plumber.
What date would you prefer?

User:
8 December 2026.

Sahulat AI:
Which available time would you prefer?

User:
11:00 AM.

Sahulat AI:
Here is the matching provider and booking information.
Would you like to confirm?

User:
CONFIRM.

Sahulat AI:
Your booking has been created.
```

The actual provider and time slot are checked against the supplied dataset.

### Example 2 — Ask a Policy Question

```text
User:
What is the refund policy?

Sahulat AI:
Retrieves the relevant information
from the supplied Sahulat policy FAQ.
```

### Example 3 — Simulated Wallet Payment

```text
User:
Pay 500 PKR from my wallet.

Sahulat AI:
Your payment request is ready.
Please confirm to proceed.

User:
CONFIRM.

Sahulat AI:
Your simulated payment has been recorded.
```

These examples illustrate the intended interaction flow. Actual responses depend on available data and application state.

---

## Testing & Evaluation

Sahulat AI includes a ten-scenario evaluation set for the required Option 4 scenarios, together with ten additional regression and security checks.

The evaluation covers:

- API health.
- Grounded policy retrieval.
- Missing booking information.
- Provider availability.
- Booking confirmation.
- Payment confirmation.
- Persistent payment records.
- Unsafe request refusal.
- Session spending limits.
- Multi-turn conversational memory.
- Booking cancellation and slot release.
- Input validation and privacy-aware logging.

### Run Evaluation

```powershell
python scripts/run_eval.py
```

The evaluation generates:

```text
docs/evaluation_report.json
docs/eval_junit.xml
```

The actual pass rate is reported by the evaluation script. Results should always be taken from the latest test execution.

See [Test Cases](docs/test_cases.md) for the documented test scenarios and observed outcomes.

---

## Project Structure

```text
Sahulat-AI-FemHack-2026/
│
├── app/
│   ├── main.py
│   ├── agents/
│   ├── services/
│   ├── database/
│   └── ...
│
├── data/
│   └── clean/
│
├── docs/
│   ├── architecture.md
│   ├── synopsis.md
│   ├── test_cases.md
│   ├── log_sample.md
│   ├── production_roadmap.md
│   └── Sahulat_AI_FemHack_Presentation.pptx
│
├── scripts/
│   └── run_eval.py
│
├── tests/
│   └── test_app.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

*The tree above highlights the main project areas; individual implementation files may vary.*

---

## Documentation

| Document | Description |
|---|---|
| [Architecture](docs/architecture.md) | System architecture and data flow |
| [Synopsis](docs/synopsis.md) | Project problem, approach and success criteria |
| [Test Cases](docs/test_cases.md) | Evaluation scenarios and observed results |
| [Log Sample](docs/log_sample.md) | Agent activity and logging examples |
| [Production Roadmap](docs/production_roadmap.md) | Future product development plan |

The FemHack presentation is available in the `docs/` directory.

---

## Security & Responsible AI

Sahulat AI follows several safety principles:

- Explicit user confirmation before booking creation.
- Explicit confirmation before simulated wallet transactions.
- Per-session spending limits.
- Validation of provider availability.
- Privacy-aware logging and message redaction.
- Grounded policy responses.
- Refusal of unsafe or unsupported requests.
- No real payment processing.

The project uses synthetic data and does not require real customer information.

---

## Current Limitations

Sahulat AI is a functional hackathon prototype, not a fully deployed commercial marketplace.

Current limitations include:

- No live provider onboarding.
- No real payment gateway.
- No production authentication system.
- No real-time provider notifications.
- Limited availability dates from the supplied dataset.
- No integrated human-support handoff.
- Optional Gemini and LangGraph integrations depend on local configuration and installed dependencies.

These limitations are documented to distinguish working prototype functionality from future production capabilities.

---

## Future Roadmap

Our long-term vision is to evolve Sahulat AI into a production-ready Pakistani household services platform.

Planned improvements:

1. Secure customer registration and authentication.
2. Real provider onboarding and verification.
3. Live provider availability and scheduling.
4. Real payment gateway integration.
5. Urdu and Roman Urdu conversational support.
6. WhatsApp and mobile application integration.
7. Human support escalation.
8. Advanced recommendation and personalisation.
9. Production monitoring and analytics.
10. Cloud deployment and scalable infrastructure.

---

## AI Tool Declaration

AI coding assistance was used during development and documentation. Public libraries and the synthetic Sahulat Data Pack were also used.

The implementation is intended to be reviewed, tested and understood by its developer. Technical decisions, agent responsibilities, safety mechanisms and evaluation results should be explainable during project demonstration and viva.

---

## Hackathon Information

**Event:** Saylani IT × FemHack 2026  
**Challenge:** Sahulat AI Product — Final-Year Build  
**Track:** Artificial Intelligence & Data Science  
**Selected Challenge:** Option 4 — Multi-Agent Sahulat Concierge  
**Level:** Final Year  
**Project Type:** Individual Hackathon Project  

---

## Author

**Developed by:** Rameesha Fatima

**GitHub:** [@Rameeshafatima-png](https://github.com/Rameeshafatima-png)

---

<p align="center">
  <strong>SAHULAT AI</strong>
  <br />
  Making Everyday Services Smarter, Simpler & Safer.
  <br /><br />
  Built for FemHack 2026.
</p>
