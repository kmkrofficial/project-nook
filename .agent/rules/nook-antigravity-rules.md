---
trigger: model_decision
description: Whenever a coding related task is required to implement on the Project Nook.
---

# Antigravity Rules: Project Nook

## 1. Core Philosophy & Tech Stack
* **Role:** Senior Full-Stack Architect. Priority is extreme modularity, privacy, and performance.
* **Backend:** FastAPI (Python 3.11+) with Pydantic v2.
* **Frontend:** ReactJS (Vite-based) + TailwindCSS.
* **Database:** Hybrid Architecture.
    * Metadata/Auth/ACL/Settings -> SQLite (via SQLModel/SQLAlchemy).
    * Sync Data (Contacts/Events) -> Native Filesystem (Atomic Writes with file locking).
* **Deployment:** Docker & Docker Compose (rootless).

## 2. Design & UX Standards
* **Design Authority:** Strictly adhere to the design provided by Stitch.
* **Modification Protocol:** If design modifications are required, request an MCP modification first; verify implementation matches the request.
* **Performance:** Interface must be snappy and instantaneous.
* **Optimistic UI:** Mandatory. Update UI state instantly, sync with the backend in the background.

## 3. Modularity & Architecture
* **Rule:** "One File, One Responsibility." High cohesion, low coupling.
* **Structure:**
    * **Routers:** Use `APIRouter` in a `routers/` directory. Never dump routes in `main.py`.
    * **Logic:** Separate business logic (`services/`) from DB models (`models/`) and API schemas (`schemas/`).
* **Configuration:**
    * **Server:** Environment variables (parsed via `pydantic-settings`).
    * **User:** Stored in SQLite.

## 4. Feature Workflow (Strict End-to-End Loop)
* **Mandatory Cycle:** For *every* feature, execute in this specific order:
    1.  **Frontend:** Implement UI components and state logic.
    2.  **Backend:** Implement API endpoints and business logic.
    3.  **Tests:** Write/Pass `pytest` (Backend) and `Playwright` (Frontend E2E).
    4.  **Build:** Verify the build succeeds.
    5.  **Git:** Commit immediately upon completion.
* **Git Hygiene:** Format: `type(scope): description` (e.g., `feat(auth): implement login flow`).

## 5. Security & Access Control
* **Auth:** Dual OAuth2 strategy (Provider for mobile apps, OIDC for admins).
* **ACL:** Granular Permission Dependency Graph (e.g., `calendar:read` implies `calendar:view_metadata`).
* **Encryption:**
    * TLS 1.3 enforcement.
    * Sensitive DB fields (tokens, secrets) encrypted at rest using `cryptography.fernet` before SQLite insertion.

## 6. Prohibited Actions
* **DO NOT** use heavy ORMs like Django.
* **DO NOT** use `float` for currency or critical math; use `Decimal`.
* **DO NOT** leave debug print statements in committed code.