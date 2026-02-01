# Project Nook

**Nook** is a high-performance, self-hosted Calendar & Contact server (CalDAV/CardDAV) with an Atomic Storage Vault and a "Deep Black" OLED-optimized Admin Dashboard.

![Deep Black UI](frontend/static/favicon.svg)

## Features
- **The Vault**: Atomic filesystem storage for `.ics` and `.vcf` files with locking.
- **The Brain**: SQLite database for Users, Roles, and detailed Access Control Lists (ACLs).
- **The Experience**: Svelte 5 + TailwindCSS Frontend with skeletal loading and optimistic UI.
- **Security**: OAuth2/OIDC (GitHub), JWT Sessions, Audit Logging, and Strict Content Security Policy.

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+ (for local dev)
- Node.js 20+ (for local dev)

### Docker Deployment (Recommended)
1. **Configure Environment**:
   Copy `.env.example` to `.env` and set your secrets.
   ```bash
   SECRET_KEY=your_super_secret_key
   DOMAIN=nook.yourdomain.com
   ```

2. **Run with Compose**:
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```
   The backend will be available at `http://localhost:8000`.

### Local Development

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or .\venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Connecting Clients
| Client | URL Pattern |
|--------|-------------|
| **DAVx5 (Android)** | `http://<host>:8000/api/v1/dav` |
| **iOS / macOS** | `http://<host>:8000/api/v1/dav/<user_id>` |

## Environment Variables
| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | JWT Signing Key | `changethis` |
| `DATABASE_URL` | SQLite Connection String | `sqlite+aiosqlite:///./nook.db` |
| `DOMAIN` | Trusted Host Domain | `localhost` |
| `NOOK_WORKERS` | Gunicorn Worker Count | `1` |
| `NOOK_STORAGE_PATH`| Path to storage vault | `./vault` |

## License
MIT
