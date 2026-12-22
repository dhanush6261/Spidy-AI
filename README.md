# Spidy AI — Enterprise AI Assistant & Automation Platform

> Production-grade full-stack AI assistant combining streaming chat, profile-isolated long-term memory, PDF/DOCX parsing, **Microsoft Word (`.docx`) ATS Resume & Invoice export**, **6-digit Email/SMS OTP**, **brute-force & encryption-at-rest security**, and an **isolated Enterprise Admin Console**.

🌐 **Live User App:** https://spidy-ai-seven.vercel.app/  
🛡️ **Admin Console:** https://spidy-ai-seven.vercel.app/admin/login

---

## 🚀 Key Features

| Module | Capabilities |
|---|---|
| 💬 **Streaming AI Chat** | Real-time SSE JSON streaming, GFM Markdown + code blocks, mobile slide-over drawer |
| 🧠 **Profile-Isolated Memory** | Keyword-relevance memory retrieval per profile + shared global memories |
| 👤 **Multi-Profile & Custom Models** | Per-profile model, provider (Groq / OpenAI / Gemini / Ollama), temperature & system prompt |
| 📄 **Document Intelligence** | PDF, DOCX, XLSX, CSV, TXT magic-byte validation, text extraction & formatted AI summaries |
| ⚡ **Automation + Word (`.docx`)** | ATS-friendly Resumes, Corporate Invoices (with tables), Upwork Proposals, Emails & Blogs — 1-click `.docx` export |
| 🛡️ **Enterprise Admin Console** | Separate `/admin` portal with KPIs, User Governance, Admin Approval Queue, Delete/Suspend & Audit Logs |
| 🔐 **Production Security** | JWT rotation & revocation, Fernet DB encryption at rest, 5-attempt brute-force lockout, 6-digit Email/SMS OTP, security headers |
| 📱 **Responsive & Tested** | Mobile-ready layouts (`<= 768px`), Dark/Light themes, **17 backend pytest + 4 frontend Vitest** automated tests via GitHub Actions |

---

## 🛠️ Tech Stack

**Backend:** Python 3.13+, FastAPI, SQLAlchemy 2 (async), Pydantic v2, OpenAI API, Ollama  
**Frontend:** React 19, TypeScript, Vite, TailwindCSS v4, Framer Motion, React Query  
**Database:** SQLite (dev) / PostgreSQL (prod)  
**DevOps:** Docker, Docker Compose, Nginx

---

## ⚡ Quick Start

### 1. Clone & Setup Backend

```bash
cd backend
cp .env.example .env
# Edit .env with your OpenAI API key and settings

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Setup Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — the frontend proxies `/api` to the backend.

### 3. Docker (Production)

```bash
cp backend/.env.example backend/.env
# Edit backend/.env

docker compose up --build -d
```

Open http://localhost (port 80).

---

## 📁 Project Structure

```
spidy-ai/
├── backend/
│   ├── app/
│   │   ├── core/          # Config, database, security
│   │   ├── models/        # SQLAlchemy ORM models
│   │   ├── schemas/       # Pydantic v2 schemas
│   │   ├── repositories/  # Data access layer
│   │   ├── services/      # Business logic (AI, Memory, Files, Automation)
│   │   ├── routers/       # FastAPI route handlers
│   │   ├── middleware/    # Logging middleware
│   │   └── utils/         # Language detection
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── contexts/      # Auth, Theme, Toast
│   │   ├── layouts/       # Main, Auth
│   │   ├── pages/         # Dashboard, Chat, Memory, Profiles, Tasks, Docs, Automation, Settings, Logs
│   │   ├── services/      # Axios API client + streaming
│   │   ├── components/    # Sidebar + shared components
│   │   └── types/         # TypeScript interfaces
│   └── Dockerfile
└── docker-compose.yml
```

---

## 🔑 Environment Variables

| Variable | Description | Default |
|---|---|---|
| `DATABASE_URL` | SQLite or PostgreSQL connection string | `sqlite+aiosqlite:///./spidy.db` |
| `SECRET_KEY` | JWT signing key (32+ chars) | **Required** |
| `AI_PROVIDER` | `ollama` or `openai` (OpenAI-compatible / Groq) | `ollama` |
| `OPENAI_API_KEY` | OpenAI / Groq API key | Required for `openai` |
| `OLLAMA_BASE_URL` | Ollama server URL | `http://localhost:11434` |
| `DEFAULT_AI_MODEL` | Default model name | `qwen2.5-coder:7b` |

---

## 📡 API Endpoints

| Route | Description |
|---|---|
| `POST /api/auth/register` | Register new user |
| `POST /api/auth/login` | Login, get JWT tokens |
| `GET /api/auth/me` | Get current user |
| `GET/POST /api/chat` | List/create chats |
| `POST /api/chat/{id}/send` | Send message (streaming SSE) |
| `GET/POST /api/memory` | List/create memories |
| `POST /api/memory/search` | Keyword-based memory search |
| `GET/POST /api/profile` | List/create profiles |
| `GET/POST /api/tasks` | List/create tasks |
| `POST /api/tasks/generate` | AI automation generation |
| `POST /api/files/upload` | Upload & process file |
| `GET/PATCH /api/settings` | Get/update settings |
| `GET /api/logs` | View system logs |

Full Swagger docs: http://localhost:8000/docs

---

## 🏗️ Architecture

```
Frontend (React 19 + Vite)
    │ HTTP/SSE
    ▼
FastAPI (Clean Architecture)
 ├── Routers (HTTP layer)
 ├── Services (Business logic)
 │    ├── AIService (OpenAI/Ollama)
 │    ├── MemoryService (search + retrieval)
 │    ├── FileService (multi-format extraction)
 │    └── AutomationService (document generation)
 └── Repositories (Data access)
      └── SQLAlchemy 2 (async)
           └── SQLite / PostgreSQL
```

---

## 📄 License

MIT — Built for Upwork & personal productivity.
