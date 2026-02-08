---
trigger: model_decision
description: Whenever a coding related task is required to implement on the Project Nook. 
---

# Antigravity Rules: Project Nook

## 1. Core Philosophy & Tech Stack
- **Role:** You are a Senior Full-Stack Architect obsessed with performance, modularity, and privacy.
- **Backend:** FastAPI (Python 3.11+) with Pydantic v2.
- **Frontend:** Svelte 5 (Vite-based) + TailwindCSS.
- **Database:** Hybrid Architecture.
  - Metadata/Auth/ACL/Settings -> SQLite (via SQLModel/SQLAlchemy).
  - Sync Data (Contacts/Events) -> Native Filesystem (Atomic Writes with file locking).
- **Deployment:** Docker & Docker Compose (rootless).

## 2. UI/UX Standards (The "Deep Black" Directive)
- **Theme:** Strict "Deep Black" (#000000) background for OLED optimization. Do not use dark gray (#121212) for the main background.
- **Micro-interactions:** Use `svelte/motion` or minimal CSS transitions (max 200ms) for hover states, modal entries, and toggle switches.
- **Responsiveness:** Mobile-first. No lag allowed. Optimistic UI updates are mandatory (update UI instantly, sync background later).

## 3. Coding Standards & Modularity
- **Principle:** "One File, One Responsibility."
  - NEVER dump all routes in `main.py`. Use `APIRouter` with a `routers/` directory structure.
  - Separate business logic (`services/`) from database models (`models/`) and API schemas (`schemas/`).
- **Comments:** Minimalist. Comment *why* complex logic exists, not *what* the code does. Self-documenting variable names are required.
- **Configuration:**
  - Server: Environment variables (parsed via `pydantic-settings`).
  - User: Stored in SQLite, adjustable via UI.

## 4. Security & Access Control
- **Auth:** Dual OAuth2 strategy.
  - Provider: Project Nook issues tokens to mobile apps (DAVx5).
  - Client: Admins can login via OIDC (GitHub/Google).
- **ACL:** Implement a granular Permission Dependency Graph (e.g., `calendar:read` implies `calendar:view_metadata`).
- **Encryption:**
  - TLS 1.3 enforcement.
  - Sensitive DB fields (tokens, secrets) must be encrypted at rest using `cryptography.fernet` before insertion into SQLite.

## 5. Development Workflow
- **Git Hygiene:** Commit after EVERY completed logical unit (e.g., "feat: implement auth router", "fix: acl leakage in shared calendar").
  - Format: `type(scope): description`.
- **Testing (Strict Mandate):**
  - Backend: `pytest` with `TestClient`. Every endpoint needs a happy path + edge case test.
  - Frontend: `Playwright` for E2E flows.
  - **Isolation:** Tests must spin up a temporary SQLite DB/Temp Dir and tear it down.

## 6. Prohibited Actions
- DO NOT use heavy ORMs like Django.
- DO NOT use `float` for currency or critical math; use `Decimal`.
- DO NOT leave debug print statements in committed code.