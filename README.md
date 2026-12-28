# OpsPilot AI

An IT support assistant that answers from real Microsoft troubleshooting documentation with citations,
manages support tickets and escalates problems. It runs locally with a free model.

**Status:** learning project in progress. Not production ready.

## Features

- Semantic search over Outlook, Teams and Windows client articles (ChromaDB)
- Cited answers from a local LLM (Ollama, `qwen3.5:4b`)
- Ticket REST API (FastAPI, SQLite) with rule-based category and priority
- Command-line agent that searches, asks, creates, reads and escalates tickets
- Ticket creation needs confirmation; users can read only their own tickets through the agent

## Requirements

Windows with PowerShell, Python 3.12, Git, [Ollama](https://ollama.com), about 16 GB RAM (tested setup).

## Installation

```powershell
git clone https://github.com/Nithiyashree-13/opspilot-ai.git
cd opspilot-ai
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-ml.txt
copy .env.example .env
ollama pull qwen3.5:4b
```

## Get the documentation and build the index

```powershell
git clone --filter=blob:none --sparse -c core.longpaths=true https://github.com/MicrosoftDocs/SupportArticles-docs.git data\raw\support-docs
git -C data\raw\support-docs sparse-checkout set Outlook Teams support/windows-client
git -C data\raw\support-docs checkout a9d6ca237771d3c7c609cfebc5c153e8b0b60bd4
python -m app.rag.ingest
python -m app.rag.index
```

## Run

```powershell
python -m app.agent.chat alice        # chat with the agent
python -m uvicorn app.main:app        # REST API, docs at http://127.0.0.1:8000/docs
python -m app.rag.answer "question"   # single cited answer
```

## Test and evaluate

```powershell
python -m pytest -q
python -m evaluation.retrieval
```

Retrieval baseline (27 December 2026): **Recall@5 1.00, MRR@5 0.87** on 15 questions.
The set is small and mostly derived from article titles, so it is likely easier than real user questions.
Answer faithfulness and tool selection have not been measured yet.

## Limitations

- The `x-user-id` header and the chat username are **not authentication**. Do not deploy as is.
- The model can ignore prompt rules; see `evaluation/known_issues.md`.
- The citation check confirms source numbers exist, not that the sources support the claims.
- Security escalation uses keywords, so it can over- or under-trigger.

## Data attribution

Documentation from [MicrosoftDocs/SupportArticles-docs](https://github.com/MicrosoftDocs/SupportArticles-docs),
licensed CC BY 4.0. The text is cleaned and split into chunks. The data is not included in this repository.
