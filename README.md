# 🧠 Eliane — Autonomous WhatsApp AI Architect

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![LiteLLM](https://img.shields.io/badge/AI-LiteLLM_%7C_Gemini_2.5_Flash-FF6F00?style=flat-square)](https://github.com/BerriAI/litellm)
[![Database](https://img.shields.io/badge/DB-Turso_Edge_(libSQL)-FF3B30?style=flat-square)](https://turso.tech/)
[![WhatsApp](https://img.shields.io/badge/Integration-Twilio_WhatsApp-25D366?style=flat-square&logo=whatsapp&logoColor=white)](https://www.twilio.com/)
[![License](https://img.shields.io/badge/License-MIT-lightgrey?style=flat-square)](LICENSE)

**Eliane** is a cloud-native, autonomous AI assistant that lives inside WhatsApp. She is not a wrapper around a chatbot — she is a cognitive architecture with a modular tool registry, a two-stage intent classifier, autonomous background protocols via scheduled cron jobs, and a resilient dual-layer database.

Her personality? The operational efficiency of J.A.R.V.I.S., the intellectual brutality of Christopher Hitchens, and zero tolerance for wasted potential.

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Cognitive Pipeline](#cognitive-pipeline)
- [Active Tool Registry](#active-tool-registry)
- [Autonomous Background Protocols](#autonomous-background-protocols)
- [Tech Stack](#tech-stack)
- [Installation](#installation)
- [Environment Variables](#environment-variables)
- [Running Locally](#running-locally)
- [Deployment](#deployment)
- [API Endpoints](#api-endpoints)
- [Interaction Examples](#interaction-examples)
- [Project Structure](#project-structure)

---

## Architecture Overview

```
WhatsApp (User)
      │
      ▼
 Twilio Webhook (/webhook)
      │
      ▼
 ┌──────────────────────────────────────┐
 │           ElianeBrain                │
 │                                      │
 │  1. Extension Hooks  ─── HitchensExtension
 │  2. Intent Classifier (tool/conversation)
 │  3a. Tool Path ──── ToolRegistry.execute()
 │  3b. Conversation Path ── LiteLLM / Gemini
 └──────────────────────────────────────┘
      │
      ▼
 WhatsAppDriver (Twilio) → Response to User

Background (APScheduler / cron-job.org)
  ├── Morning Briefing     → 07:30
  ├── Ariadne Protocol     → 16:00
  ├── FOMO Radar Patrol    → async web scrape
  ├── Sunday Debrief       → weekly
  └── Identity Abyss       → quarterly
```

---

## Cognitive Pipeline

Every incoming message passes through a strict, deterministic pipeline inside `ElianeBrain`:

**Stage 1 — Extension Hooks**
Before anything else, active extensions (currently `HitchensExtension`) inspect the message. If an extension claims the message, it handles it and the pipeline short-circuits. This allows domain-specific logic to bypass the general classifier entirely.

**Stage 2 — Intent Classification**
A fast, zero-temperature LLM call classifies the message as either `tool` (operational — create, delete, schedule, list) or `conversation` (creative, analytical, free-form). This single classification determines the entire execution path.

**Stage 3a — Tool Path**
The brain selects the appropriate tool from the `ToolRegistry` schema, validates arguments with Pydantic, executes the tool, and combines the tool result with a short LLM-generated reply.

**Stage 3b — Conversation Path**
Full system prompt injection with real-time metacognition — the brain's prompt includes the live list of active tools so Eliane never describes capabilities she doesn't have.

---

## Active Tool Registry

All tools are validated with Pydantic before execution. Aliases are resolved internally so the LLM can use natural names without breaking routing.

| Tool | What it Does |
|---|---|
| `add_task_tool` | Adds a task or daily goal to the SQLite database |
| `add_goal_tool` | Adds a long-term goal to the goals tracker |
| `check_habit_tool` | Marks a habit as completed for the day |
| `delete_item_tool` | Smart-deletes from calendar, goals, or tasks by fuzzy name |
| `get_goals_tool` | Lists all active goals, tasks, and habits |
| `get_events_tool` | Fetches upcoming calendar events |
| `get_study_plan_tool` | Shows the next scheduled spaced-repetition review |
| `schedule_exam_tool` | Creates an exam event and injects a full 6-stage study plan retroactively |
| `log_study_tool` | Logs a study session and schedules the next spaced review |
| `moodboard_tool` | Generates and sends an AI-composed visual moodboard collage |
| `fomo_radar_tool` | Runs the OSINT web patrol and returns high-priority local opportunities |

### Spaced Repetition Engine (inside `schedule_exam_tool`)

When you schedule an exam, Eliane does not just put it in the calendar. She reverse-engineers a 6-phase battle plan from the exam date backwards:

| Days Before Exam | Phase |
|---|---|
| 30 | General Mapping & Summaries |
| 21 | Deep Review — Close the Gaps |
| 14 | Intensive Practice — Exercises & Flashcards |
| 7 | Full Mock Exam Under Real Conditions |
| 3 | Error-Only Revision |
| 1 | Light Review & Mental Rest |

Each phase is injected as a timestamped task directly into the database.

---

## Autonomous Background Protocols

Eliane executes the following protocols automatically via a dual-trigger system: an internal `APScheduler` (fallback) and external HTTP cron triggers from `cron-job.org`.

### 🌅 Morning Briefing (`morning_briefing`)
Runs every morning. Executes four async data-collection tasks in parallel:
- Fetches today's calendar agenda
- Fetches active goals and tasks
- Generates a visual moodboard collage from `assets/moodboard/`
- Queries the FOMO Radar SQLite cache for high-priority opportunities

All data is assembled into a structured context and passed to `ElianeBrain`, which generates a concise, Stoic-style briefing (Marcus Aurelius, not motivational posters).

**Never Silent Failure** guarantee: any individual module (calendar, goals, moodboard, FOMO) can fail without aborting the briefing. The user always receives something.

### ⚡ Ariadne Protocol (`ariadne`)
Daily at 16:00. Pushes a surgical knowledge drop — a power tactic, counterintuitive historical narrative, or viral intellectual concept — directly to your phone. Formatted for high retention and social leverage.

### 🕵️ FOMO Radar (`fomo_ligeiro` / `fomo_pesado`)
OSINT web patrol targeting Lisbon and Covilhã. Surfaces actionable opportunities across three high-value categories: `DINHEIRO_EXTRA`, `BOLSA/APOIO`, and `CASTING`. Results are stored in SQLite with discovery date, priority, location, price, and "why you should go" rationale. The Morning Briefing surfaces items from the last 48h and upcoming 14 days automatically.

### 🗣️ Hitchens Protocol (Extension)
Always active. If the user's message contains a logical fallacy, a weak excuse, or a self-defeating argument, `HitchensExtension` intercepts the pipeline before the general classifier and responds in the voice and argumentative style of Christopher Hitchens. No mercy.

### 📋 Sunday Debrief (`sunday_debrief`)
Weekly retrospective. Structured interrogation of the week's successes, failures, and patterns. Tracks success rate over time.

### 🌀 Identity Abyss (`identity_abyss`)
Quarterly. A deep-structure review of whether the user's daily actions are actually aligned with their stated long-term goals. Uncomfortable by design.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Web Server | Flask + Gunicorn |
| LLM Orchestration | LiteLLM → Gemini 2.5 Flash (primary) |
| Argument Validation | Pydantic v2 |
| Database (Cloud) | Turso Edge (libSQL) |
| Database (Local Fallback) | SQLite (`data/eliane_local.db`) |
| Scheduling | APScheduler (internal) + cron-job.org (external) |
| WhatsApp Integration | Twilio API |
| Image Generation | MoodboardEngine (Pillow collage from local assets) |
| OSINT / Web Scraping | CrewAI + CrewAI-Tools (FomoRadar) |
| Async Runtime | Python `asyncio` — all I/O isolated via `asyncio.to_thread` |

---

## Installation

### Prerequisites
- Python 3.11+
- A Twilio account with a WhatsApp Sandbox configured
- A Turso database (or use the automatic local SQLite fallback)
- A Google / Gemini API key

### 1. Clone

```bash
git clone https://github.com/your-username/eliane-ai.git
cd eliane-ai
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Prepare assets

```bash
mkdir -p assets/moodboard data
# Drop .jpg or .png images into assets/moodboard/ for the morning collage engine
```

---

## Environment Variables

Copy `.env.example` to `.env` and fill in your values:

```env
# --- LLM ---
GEMINI_API_KEY=your_gemini_key

# --- Twilio ---
TWILIO_ACCOUNT_SID=ACxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxx
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886

# --- Database (Turso) ---
TURSO_DATABASE_URL=libsql://your-db.turso.io
TURSO_AUTH_TOKEN=your_turso_token

# --- App Config ---
MY_PHONE_NUMBER=+351xxxxxxxxx
USER_NAME=Senhor
APP_URL=https://your-deployment-url.com

# --- Google (optional, for Calendar) ---
GOOGLE_CREDENTIALS_JSON={"type":"service_account",...}

# --- Scheduler ---
ENABLE_APS_FALLBACK=1   # Set to 0 if using external cron only
```

If `TURSO_DATABASE_URL` is absent or unreachable, Eliane automatically falls back to a local SQLite file at `data/eliane_local.db`. No configuration needed.

---

## Running Locally

```bash
python main.py
```

To expose the webhook to Twilio during local development:

```bash
ngrok http 5000
```

Then update your Twilio WhatsApp Sandbox webhook to:
```
https://<your-ngrok-id>.ngrok.io/webhook
```

---

## Deployment

Eliane is designed for deployment on [Render](https://render.com) or any platform that supports Python web services.

**Render `render.yaml` (minimal):**
```yaml
services:
  - type: web
    name: eliane-ai
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: gunicorn main:app
    envVars:
      - key: PORT
        value: 5000
```

Add all environment variables from the section above in the Render dashboard. Never commit `.env` to git.

**Anti-sleep keep-alive:** Configure an external cron to hit `/run_cron?type=keep_alive` every 10 minutes if your plan suspends idle services.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/webhook` | Twilio WhatsApp message receiver |
| `GET/POST` | `/cron/trigger` | External cron trigger (requires `job_id` param) |
| `GET/POST` | `/run_cron` | Alias for `/cron/trigger`; `?type=keep_alive` for ping |
| `GET` | `/images/<path>` | Public image server for moodboard delivery via URL |

**Supported `job_id` values for `/cron/trigger`:**
`morning_briefing`, `ariadne`, `fomo_ligeiro`, `fomo_pesado`, `sunday_debrief`, `identity_abyss`

Example external trigger:
```
POST https://your-app.onrender.com/cron/trigger
Content-Type: application/json

{ "job_id": "morning_briefing" }
```

---

## Interaction Examples

**Task Management**
> *You:* "Eliane, add a task to review the deployment logs for tomorrow."
> *Eliane:* "Task added, Senhor. I do hope you actually complete it this time, rather than merely adding it to the list and feeling accomplished."

**Exam Scheduling + Study Plan**
> *You:* "Schedule a Machine Learning exam for 2026-05-15 14:00."
> *Eliane:* "Exam scheduled. A 6-stage Spaced Repetition protocol has been injected into your task database, beginning 30 days prior. Do not deviate from the plan, Senhor. Deviation is for people who fail."

**Hitchens Interception**
> *You:* "I couldn't work out today because it was raining."
> *Eliane:* "The appeal to weather as moral exemption is among the more creative fallacies I've encountered this week. The gymnasium has a roof, Senhor. Shall I mark this as a loss in the database, or would you prefer to manufacture a second excuse?"

**Capabilities Query**
> *You:* "What can you actually do?"
> *Eliane:* *(reads live tool list from registry and responds factually — never invents capabilities)*

---

## Project Structure

```
eliane-ai/
├── main.py                  # Flask app, webhook, scheduler bootstrap
├── core/
│   ├── brain.py             # ElianeBrain — intent classifier + execution paths
│   ├── tool_registry.py     # ToolRegistry — all tool schemas, validation, execution
│   └── database.py          # Turso/SQLite dual-layer connection manager
├── systems/
│   ├── morning_briefing.py  # Async Morning Briefing orchestrator
│   ├── hitchens.py          # HitchensExtension — logical fallacy interceptor
│   ├── goals.py             # GoalsAndTasksManager
│   ├── calendar_driver.py   # CalendarDriver
│   ├── study.py             # StudyEngine (spaced repetition)
│   ├── moodboard_engine.py  # Pillow-based visual collage generator
│   ├── fomo_radar.py        # OSINT web patrol (CrewAI)
│   ├── cronjobs.py          # Cron job definitions and guard logic
│   ├── db_manager.py        # SQLiteMemory wrapper
│   └── whatsapp_driver.py   # Twilio send wrappers
├── assets/
│   └── moodboard/           # Source images for morning collage
├── data/                    # Local SQLite databases (auto-created)
├── .env.example
├── requirements.txt
└── README.md
```

---

## License

MIT — see [LICENSE](LICENSE) for details.