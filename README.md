---
title: Misinformation Propagation & Digital Influence Analyzer
emoji: 🛡️
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
short_description: AI-powered misinformation detection, live evidence NLI, and propagation graph analytics
---

# Misinformation Propagation & Digital Influence Analyzer

> AI-powered platform for detecting, tracking, and understanding the spread of misinformation across digital networks.

**Smart India Hackathon / Academic Major Project**

---

## Features

- **Live Evidence Verification & Transformer NLI:** Retrieves real-time references across web search, Google News, Bing News, PubMed, and OpenAlex, then scores entailment/contradiction using `cross-encoder/nli-deberta-v3-small` + calibrated `word+char TF-IDF` classifier + `all-MiniLM-L6-v2` embeddings.
- **SSRF-Safe URL Scraping & Document Upload:** Automatically extracts clean article text (`trafilatura`) or `.pdf`, `.docx`, `.csv`, `.txt` uploads.
- **Interactive Propagation Graph & NetworkX Metrics:** Degree centrality, betweenness centrality, PageRank, and Louvain community detection rendered with Cytoscape.js.
- **Security & RBAC:** Argon2id passwords, short-lived JWT access tokens, rotating HttpOnly refresh cookies, TOTP MFA, server-side RBAC, and audit logging.

---

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLite/PostgreSQL)

```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --port 8001
```

Default admin credentials:
- Email: `admin@misinfo.example.com`
- Password: `Admin@MisInfo2024!`
- API Docs: `http://127.0.0.1:8001/api/docs`

### 2. Frontend (React + TypeScript + Tailwind)

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Frontend URL: `http://localhost:5173`

---

## Testing

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests/ -v
```
