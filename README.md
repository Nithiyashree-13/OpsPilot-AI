# OpsPilot AI

An agentic IT support assistant that answers questions from real Microsoft troubleshooting documentation,
cites its sources, manages support tickets and escalates security problems.
The language model and search run locally, so no paid API is needed.

> **Status:** learning project in progress. Not production ready.

![Chat: ticket creation with confirmation, then security escalation](docs/chat.png)

## Features

- **Documentation search** over Outlook, Teams and Windows client articles
- **Cited answers** from a local LLM, showing only the sources the answer cites
- **Agent actions:** search, ask a follow-up, create a ticket, read a ticket, escalate
- **REST API** to create, list, read and update tickets
- **Streamlit dashboard** with chat, tickets and the agent's decisions

### Safeguards

- The model only proposes an action; Python code validates it and decides what happens
- Tickets requested through the model need a "yes"; security incidents are escalated immediately
- Employees can read only their own tickets
- Paragraphs mentioning the registry or command line are removed from answers
- "That didn't fix it" with no earlier problem prompts a question instead of a ticket

## Screenshots

| Tickets | Agent decisions |
| --- | --- |
| ![Ticket dashboard](docs/tickets.png) | ![Agent activity log](docs/activity.png) |

## Architecture

```text
 Streamlit dashboard / command-line chat        REST client
                  |                                  |
                Agent  <--> local LLM          FastAPI routes
                |     |                              |
            RAG search \                             |
                |       +------ Ticket service ------+
             ChromaDB                 |
                                    SQLite
```

## Tech stack

Python 3.12, FastAPI, Pydantic, SQLAlchemy, SQLite, ChromaDB,
sentence-transformers (`all-MiniLM-L6-v2`), Ollama (`qwen3.5:4b`), Streamlit, pytest, GitHub Actions.

Developed on Windows with 16 GB RAM and an NVIDIA RTX 3050 (4 GB).

## Project structure

```text
app/
  main.py          FastAPI application
  core/            settings
  api/             ticket endpoints
  tickets/         database model and ticket rules
  rag/             parse, chunk, index, search, answer
  agent/           tool selection, safeguards, chat
dashboard/ui.py    Streamlit interface
evaluation/        test questions, retrieval script, baseline, known issues
tests/             automated tests
docs/              screenshots
```

## Setup (Windows PowerShell)

Install Python 3.12, Git and [Ollama](https://ollama.com), then:

```powershell
git clone https://github.com/Nithiyashree-13/opspilot-ai.git
cd opspilot-ai
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-ml.txt -r requirements-ui.txt
copy .env.example .env
ollama pull qwen3.5:4b
```

Download the documentation and build the index. Indexing can take several minutes.

```powershell
git clone --filter=blob:none --sparse -c core.longpaths=true https://github.com/MicrosoftDocs/SupportArticles-docs.git data\raw\support-docs
git -C data\raw\support-docs sparse-checkout set Outlook Teams support/windows-client
git -C data\raw\support-docs checkout a9d6ca237771d3c7c609cfebc5c153e8b0b60bd4
python -m app.rag.ingest
python -m app.rag.index
```

At this commit, ingestion produced 968 articles and 7,148 chunks.

## Usage

```powershell
python -m streamlit run dashboard/ui.py    # dashboard at http://localhost:8501
python -m app.agent.chat alice             # command-line chat
python -m uvicorn app.main:app             # API docs at http://127.0.0.1:8000/docs
```

Try: `it's not working`, then `Outlook 2019 keeps asking for my password`,
`that didn't fix it`, `yes`, and `I clicked a phishing link`.

### API

Ticket requests need an `x-user-id` header.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Service check |
| POST | `/tickets` | Create a ticket |
| GET | `/tickets` | List your tickets (`support` sees all) |
| GET | `/tickets/{id}` | Read one ticket |
| PATCH | `/tickets/{id}/status` | Employees may escalate; `support` sets any status |

### Priority rules

| Priority | Trigger (checked in this order) |
| --- | --- |
| Critical | Security words such as phishing, malware, hacked or stolen |
| High | "everyone", "whole team", "can't work", "cannot work" |
| Low | "how do I", "how to" |
| Medium | Everything else |

## Testing and evaluation

```powershell
python -m pytest -q
python -m evaluation.retrieval
```

The tests use stand-ins for the models, so they check the code, not model quality.

| Retrieval metric (27 December 2026, 15 questions) | Result |
| --- | --- |
| Recall@5 | 1.00 |
| MRR@5 | 0.87 |
| Agent metric (23 written test messages) | Result |
| --- | --- |
| Tool selection accuracy | 20/23 (0.87) |
| Median decision time | 2.2 s |

Misses: two clear problems got a follow-up question instead of a search, and one
"still the same problem" was searched again instead of offering a ticket.

The question set is small and mostly derived from article titles, so real user questions are likely harder.
Answer faithfulness and full response latency have **not** been measured.

## Known limitations

- **No real authentication.** The user name can be anything. Do not deploy as is. 
- Ticket text is the user's last few messages, so it can include an earlier, unrelated question.
- The model can ignore prompt rules or mix fixes from different problems.
- The citation check confirms that source numbers exist, not that they support the claims.
- The registry and security filters are keyword based, so they can miss or over-trigger.
- The outdated-article filter only checks Outlook versions up to 2013.
- `[!INCLUDE]` content in the documentation is not loaded.
- The agent activity log is not saved between sessions.

## Roadmap

- [x] Ingestion, search and cited answers
- [x] Ticket API
- [x] Agent with safeguards
- [x] Streamlit dashboard
- [x] Tool selection, faithfulness and latency evaluation
- [ ] Copilot Studio and Power Automate exploration
- [ ] Authentication, Docker and deployment

## Data attribution

Documentation from [MicrosoftDocs/SupportArticles-docs](https://github.com/MicrosoftDocs/SupportArticles-docs),
licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The text is cleaned and split into chunks.
The documentation is not included in this repository. This project is not affiliated with Microsoft.
