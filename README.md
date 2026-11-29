# Misinformation Propagation & Digital Influence Analyzer

> AI-powered platform for detecting, tracking, and understanding the spread of misinformation across digital networks.

**Smart India Hackathon / Academic Major Project**

---

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLite/PostgreSQL)

```powershell
cd d:\project\backend
.\.venv\Scripts\activate
python seed.py
uvicorn app.main:app --reload --port 8000
```

Default admin credentials:
- Email: `admin@misinfo.local`
- Password: `Admin@MisInfo2024!`
- API Docs: `http://localhost:8000/api/docs`

### 2. Frontend (React + TypeScript + Tailwind)

```powershell
cd d:\project\frontend
npm.cmd install
npm.cmd run dev
```

Frontend URL: `http://localhost:5173`

### 3. Docker Compose (Production / Full Stack)

```bash
docker-compose up --build
docker exec -it misinfo_backend python seed.py
```

---

## Testing

```powershell
# Backend tests
cd d:\project\backend
.\.venv\Scripts\python.exe -m pytest tests/ -v
```
