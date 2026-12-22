# Spidy AI — Enterprise AI Assistant & Automation Platform

> Full-stack AI productivity platform featuring streaming chat, profile-isolated long-term memory, multi-format document parsing, **Microsoft Word (`.docx`) ATS Resume & Corporate Invoice export**, **6-digit Email/SMS OTP**, **brute-force & encryption-at-rest security**, and an **isolated Enterprise Admin Console**.

🌐 **Live Demo:** https://spidy-ai-seven.vercel.app/


## Author & Founder

**M. Dhanush** — *Founder & Lead Full-Stack / AI Engineer*  
- GitHub: [@dhanush6261](https://github.com/dhanush6261)
- Project: [Spidy AI](https://github.com/dhanush6261/Spidy-AI) · [Live App](https://spidy-ai-seven.vercel.app/)
  

---

## Key Features

| Module | Capabilities |
|---|---|
| **Streaming AI Chat** | Real-time SSE JSON-delta streaming, GFM Markdown + code blocks, mobile slide-over conversation drawer |
| **Profile-Isolated Memory** | Keyword-relevance memory retrieval per profile plus shared global memories |
| **Multi-Profile & Custom Models** | Per-profile model, provider (Groq / OpenAI / Gemini / Ollama), temperature, and custom model ID support |
| **Document Intelligence** | PDF, DOCX, XLSX, CSV, and TXT magic-byte validation, text extraction, and formatted AI summaries |
| **Automation + Word (`.docx`)** | ATS-friendly Resumes, Corporate Invoices (with shaded tables), Proposals, Emails, and Blogs with 1-click `.docx` export |
| **Isolated Admin Console** | Separate `/admin` layout with platform KPIs, user governance, admin approval queue, suspend/delete, and audit logs |
| **Production Security** | JWT access/refresh rotation & revocation, Fernet DB encryption at rest, 5-attempt login/OTP lockout, 15m admin TTL, and security headers |
| **Responsive & Tested** | Mobile-ready layouts (`<= 768px`), Dark/Light themes, and **17 backend pytest + 4 frontend Vitest** CI checks |

---

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2 (async), Alembic, Pydantic v2, `python-docx`, `pypdf2`, `pdfplumber`, `cryptography` (Fernet), `slowapi`
- **Frontend:** React 19, TypeScript, Vite, TailwindCSS v4, Framer Motion, React Query, `react-markdown` + `remark-gfm`
- **Database:** PostgreSQL (`asyncpg` in production) / SQLite (`aiosqlite` in dev)
- **AI Providers:** OpenAI-compatible APIs (Groq, OpenAI, Gemini) and local Ollama
- **DevOps & CI:** GitHub Actions, Docker, Docker Compose, Nginx, Vercel, Render

---

## System Architecture

```mermaid
flowchart LR
    Client["Web / Mobile Browser"] -->|"HTTPS"| FE["React + TypeScript SPA (Vercel)"]
    FE -->|"REST + SSE (/api/*)"| API["FastAPI Backend (Render)"]
    API -->|"Async SQLAlchemy"| DB[("PostgreSQL / SQLite")]
    API -->|"AsyncOpenAI SDK"| LLM["Groq / OpenAI / Gemini / Ollama"]
    API -->|"SMTP / Twilio REST"| OTP["Email & SMS OTP"]
```

---

## Project Structure

```text
Spidy-AI/
├── .github/workflows/ci.yml       # Automated backend pytest + frontend Vitest/lint/build CI
├── backend/
│   ├── alembic/                   # Database migrations
│   ├── app/
│   │   ├── core/                  # Config, async DB engine, JWT/Fernet security, rate limiter
│   │   ├── models/                # User, Profile, Chat, Message, Memory, Document, Task, Setting, Log, OtpCode, RevokedToken
│   │   ├── schemas/               # Pydantic v2 request/response schemas
│   │   ├── repositories/          # Data access layer
│   │   ├── services/              # AIService, MemoryService, FileService, AutomationService, ExportService, NotificationService
│   │   ├── routers/               # auth, admin, chat, profile, memory, files, tasks, settings, logs
│   │   └── utils/                 # Language detection
│   ├── tests/                     # Security & regression pytest suite (17 tests)
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/shared/     # Sidebar, ModelSelect, MarkdownContent
│   │   ├── contexts/              # AuthContext, ThemeContext, ToastContext
│   │   ├── layouts/               # AuthLayout, MainLayout, AdminLayout
│   │   ├── pages/                 # Dashboard, Chat, Memory, Profiles, Documents, Automation, Tasks, Settings, Logs
│   │   │   ├── Auth/              # Login, Register, ForgotPassword, ResetPassword
│   │   │   └── Admin/             # AdminLogin, AdminDashboard
│   │   └── services/              # Axios client, SSE parser, Vitest unit tests
│   ├── vercel.json                # SPA rewrites + security headers
│   └── Dockerfile
└── docker-compose.yml
```

---

## Quick Start

### 1. Backend Setup
```bash
cd backend
cp .env.example .env
# Configure SECRET_KEY, DATABASE_URL, and your AI provider key in .env

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173** (proxies `/api` to `http://localhost:8000`).

### 3. Docker (Production)
```bash
cp backend/.env.example backend/.env
docker compose up --build -d
```

---

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `ENVIRONMENT` | `development`, `staging`, or `production` | `development` |
| `SECRET_KEY` | JWT & encryption signing secret (32+ chars required in production) | **Required** |
| `DATABASE_URL` | PostgreSQL or SQLite async connection URL | `sqlite+aiosqlite:///./spidy.db` |
| `CORS_ORIGINS_STR` | Comma-separated allowed frontend origins | `http://localhost:5173,...` |
| `AI_PROVIDER` | `openai` (Groq / OpenAI / Gemini) or `ollama` | `ollama` |
| `OPENAI_API_BASE` | OpenAI-compatible base URL (e.g. Groq `https://api.groq.com/openai/v1`) | `https://api.openai.com/v1` |
| `OPENAI_API_KEY` | Provider API key | Optional if set per-user |
| `DEFAULT_AI_MODEL` | Default model ID for new users | `qwen2.5-coder:7b` |
| `ADMIN_EMAIL` | Optional email granted admin privileges on login/register | `None` |
| `SMTP_HOST` / `SMTP_PORT` | Optional SMTP server for 6-digit Email OTPs | `None` / `587` |
| `TWILIO_ACCOUNT_SID` | Optional Twilio credentials for SMS OTPs | `None` |

---

## Core API Endpoints

| Route | Description |
|---|---|
| `POST /api/auth/register` · `/login` · `/refresh` · `/logout` | JWT authentication, refresh rotation, and token revocation |
| `POST /api/auth/verify-otp` · `/forgot-password` · `/reset-password` | 6-digit Email/SMS OTP verification and password reset |
| `GET/POST /api/chat` · `POST /api/chat/{id}/messages` | Conversation CRUD and streaming SSE chat |
| `GET/POST /api/memory` · `POST /api/memory/search` | Profile-isolated & shared long-term memory |
| `GET/POST /api/files/upload` · `GET /api/files/{id}/download` | Validated document upload, parsing, and authenticated download |
| `POST /api/tasks/generate` · `GET /api/tasks/{id}/export?format=docx` | AI automation generation and Word (`.docx`) export |
| `GET/PATCH /api/settings` | Per-user AI settings (stored API keys encrypted at rest) |
| `POST /api/admin/login` · `/request-access` · `GET /api/admin/analytics` | Isolated Admin Portal auth, KPIs, user governance, and audit logs |

---

## Automated Tests

```bash
# Backend security & regression suite
cd backend && pytest -v

# Frontend tests, lint, typecheck & build
cd frontend && npm test && npm run lint && npx tsc --noEmit && npm run build
```

---

## Author & Founder

**M. Dhanush** — *Founder & Lead Full-Stack / AI Engineer*  
- GitHub: [@dhanush6261](https://github.com/dhanush6261)
- Project: [Spidy AI](https://github.com/dhanush6261/Spidy-AI) · [Live App](https://spidy-ai-seven.vercel.app/)

---

## License

MIT — Copyright © 2026 M. Dhanush
