# AI Command Center - Full-Stack Template

A production-ready template for building modern, AI-first web applications with Python/FastAPI backend, Next.js/React frontend, and Keycloak for identity management.

---

## 🚨 For New Client Projects - Read This First!

When starting a new project from this template, you need to understand what's **real functionality** vs **demo/placeholder**:

### What's Real (Production-Ready)

| Component | Description |
|-----------|-------------|
| **Authentication** | Full OAuth2/OIDC flow with Keycloak |
| **Authorization Engine** | JSON-based RBAC/ABAC policy system |
| **User Registration** | Self-registration with domain-based approval |
| **Admin User Management** | `/admin/users` - Approve/reject pending users |
| **Audit Logging** | `/admin/audit` - Automatic + custom event logging with export |
| **Database Setup** | PostgreSQL with Alembic migrations |
| **API Structure** | FastAPI with dependency injection |
| **Session Management** | NextAuth.js with token refresh |

### What's Demo (Replace for Production)

| Page | Location | Action Required |
|------|----------|-----------------|
| **Dashboard** | `/` (page.tsx) | Replace mock stats with real data |
| **Workbench** | `/workbench` | Add your actual AI tools/features |
| **Settings** | `/settings` | Implement real settings functionality |
| **Brand & Design** | `/brand` | **Remove from sidebar** (internal reference only) |

### Required Customizations (**ONLY FOR PRODUCTION**)

```bash
# 1. Remove Brand page from sidebar (it's a design reference, not for end users)
# Edit: frontend/src/components/layout/Sidebar.tsx
# Remove this line from navItems:
{ href: '/brand', label: 'Brand & Design', icon: Icons.palette },

# 2. Update Keycloak realm name and client (DO NOT DO THIS THIS WILL BE DONE DURING DEPLOYMENT)
# Edit: keycloak/import/supervity-realm.json
# Edit: .env files

# 3. Configure approved email domains
# Edit: .env → APPROVED_EMAIL_DOMAINS=yourclient.com,partner.com

# 4. Update branding
# Edit: frontend/src/components/brand/ (logo, colors)
# Edit: keycloak/themes/supervity/ (login page theme)
```

---

## ✨ Core Features

- **Production-Ready Stack:** FastAPI, Next.js, PostgreSQL, and Keycloak
- **Pluggable Authorization Engine:** Complex access control rules in JSON
- **User Self-Registration:** With domain-based auto-approval or admin approval
- **Custom Keycloak Theme:** Branded login/registration pages
- **Comprehensive Audit Logging:** Automatic request logging + custom business events
- **Fully Containerized:** Docker and Docker Compose
- **Cloud-Ready:** Keycloak deploys to Google Cloud Run with Cloud SQL

---

## 💻 Technology Stack

| Area | Technology | Purpose |
|------|------------|---------|
| Backend | **Python 3.11** + **FastAPI** | High-performance API |
| Frontend | **Next.js 15** + **React 19** + **TypeScript** | Modern UI framework |
| Identity | **Keycloak 24** on **Google Cloud Run** | Centralized IAM |
| Database | **PostgreSQL 15** | Application data |
| DevOps | **Docker** + **Docker Compose** | Containerization |

---

## 🚀 Getting Started (Local Development)

### Prerequisites

- [Docker](https://www.docker.com/get-started) & Docker Compose
- [Google Cloud SDK](https://cloud.google.com/sdk/docs/install) (for deployment)
- `make` (macOS/Linux)

### Quick Start

```bash
# 1. Clone
git clone https://github.com/your-org/your-repo.git
cd your-repo

# 2. Create environment file
cp .env.example .env

# 3. Generate NextAuth secret
openssl rand -base64 32
# → Paste into .env as NEXTAUTH_SECRET

# 4. Start everything
make up

# 5. Access the app
# Frontend: http://localhost:3001
# Backend API: http://localhost:8001/docs
# Keycloak Admin: https://supervity-keycloak-67689851625.us-central1.run.app/admin
```

### Default Test Users

| Email | Password | Role |
|-------|----------|------|
| `admin@supervity.ai` | `Admin123!` | Admin |
| `user@supervity.ai` | `User123!` | User |

---

## 📂 Project Structure

```
.
├── app/                      # FastAPI Backend
│   ├── main.py              # API routes and endpoints
│   ├── security.py          # Auth/token validation
│   ├── authz.py             # Authorization engine
│   ├── authz.map.json       # Authorization rules (EDIT THIS)
│   ├── public.map.json      # Public endpoints list
│   ├── models/              # SQLAlchemy ORM models
│   ├── schemas/             # Pydantic schemas
│   ├── services/            # Business logic
│   │   └── keycloak_admin.py  # Keycloak Admin API client
│   └── core/
│       ├── database.py      # DB connection
│       └── storage.py       # File storage abstraction
│
├── frontend/                 # Next.js Frontend
│   └── src/
│       ├── app/             # App Router pages
│       │   ├── page.tsx     # Dashboard (DEMO - customize)
│       │   ├── workbench/   # Workbench (DEMO - customize)
│       │   ├── settings/    # Settings (DEMO - customize)
│       │   ├── brand/       # Brand reference (REMOVE from sidebar)
│       │   ├── admin/users/ # User Management (REAL)
│       │   └── auth/        # Auth pages (REAL)
│       ├── components/
│       │   ├── layout/      # Header, Sidebar, etc.
│       │   ├── ui/          # Reusable UI components
│       │   └── brand/       # Logo and branding components
│       ├── lib/
│       │   ├── api-client.ts  # Backend API client
│       │   └── utils.ts
│       └── middleware.ts    # Auth middleware
│
├── keycloak/                # Keycloak Configuration
│   ├── README.md            # Detailed Keycloak docs
│   ├── Dockerfile.cloud     # Cloud Run image
│   ├── import/
│   │   └── supervity-realm.json  # Realm config
│   └── themes/
│       └── supervity/       # Custom login theme
│
├── deployment/              # Deployment scripts
│   └── deploy-keycloak.sh   # Keycloak GCP deployment
│
├── alembic/                 # Database migrations
├── tests/                   # Backend tests
├── docker-compose.yml       # Local development
├── Makefile                 # Dev commands
└── .env.example             # Environment template
```

---

## 🔐 Authentication & Authorization

### How It Works

1. **User clicks "Sign In"** → Redirected to Keycloak
2. **Keycloak authenticates** → Returns tokens to frontend
3. **Frontend stores tokens** → NextAuth.js manages session
4. **API calls include token** → Backend validates with Keycloak
5. **Authorization engine checks** → Policies in `authz.map.json`

### Adding Protected Endpoints

```python
# app/main.py
@api_router.get("/api/my-endpoint")
def my_endpoint(user: dict = Depends(get_current_user)):
    # User is authenticated
    return {"message": f"Hello {user['preferred_username']}"}
```

```json
// app/authz.map.json
{
  "/api/my-endpoint": {
    "ANY": ["admin", "user"]  // Requires admin OR user role
  }
}
```

### User Registration Flow

1. User registers at `/auth/register`
2. If email domain is in `APPROVED_EMAIL_DOMAINS` → Auto-approved as `user`
3. Otherwise → Gets `pending` role, waits for admin approval
4. Admin approves at `/admin/users` → User gets `user` role

---

## 📊 Audit Logging System

The template includes a comprehensive audit logging system that provides complete visibility into all system activity.

### Two Modes of Logging

| Mode | How it Works | Best For |
|------|--------------|----------|
| **Middleware (Automatic)** | Every HTTP request is logged automatically | Compliance, debugging, API analytics |
| **Custom (Manual)** | Developers log specific business events | Admin actions, security events |

### What's Automatically Logged

- HTTP method, endpoint, query params
- Request/response bodies (sensitive data masked)
- Response status code and time
- User info (from JWT token)
- Client IP and user agent

### Adding Custom Audit Logs

```python
from app.services.audit import audit

# Log a business event
await audit.log_user_action(
    action="user.approve",
    actor=current_user,
    target_user_id=user_id,
    target_user_email="john@example.com",
)

# Log a settings change
await audit.log_settings_change(
    actor=current_user,
    setting_key="approved_domains",
    old_value="old.com",
    new_value="new.com",
    request=request,
)
```

### Sensitive Data Protection

These fields are automatically masked in logs:
- `password`, `secret`, `token`, `key`
- `authorization`, `api_key`, `access_token`
- `client_secret`, `credential`

### Admin Features

- **View logs**: `/admin/audit` - Searchable, filterable log viewer
- **Export**: CSV and Excel export with filters
- **Stats**: Real-time dashboard with API performance metrics

### Configuration

```bash
# Disable middleware logging (not recommended)
AUDIT_MIDDLEWARE_ENABLED=false

# Add custom paths to exclude
AUDIT_EXCLUDE_PATHS=/custom/path,/another/path

# Limit body size (default 10KB)
AUDIT_MAX_BODY_SIZE=10240
```

📖 **Full documentation**: [docs/Audit System Guide.md](docs/Audit%20System%20Guide.md)

---

## 🎨 Frontend Customization

### Sidebar Navigation

Edit `frontend/src/components/layout/Sidebar.tsx`:

```typescript
const navItems: NavSection[] = [
  {
    title: 'Platform',
    items: [
      { href: '/', label: 'Dashboard', icon: Icons.dashboard },
      { href: '/workbench', label: 'Workbench', icon: Icons.workbench },
      // Add your pages here
    ],
  },
  {
    title: 'Administration',
    items: [
      { href: '/admin/users', label: 'User Management', icon: Icons.users, adminOnly: true },
    ],
  },
  {
    title: 'System',
    items: [
      { href: '/settings', label: 'Settings', icon: Icons.settings },
      // REMOVE: { href: '/brand', label: 'Brand & Design', icon: Icons.palette },
    ],
  },
]
```

### Brand Colors

Located in `frontend/tailwind.config.js`:

```javascript
brand: {
  black: "#04060A",
  navy: "#141A42",      // Primary
  cornflower: "#8AA2DF", // Accent
  muted: "#848EAA",
  purple: "#535EA4",
  light: "#E7E7E7",
}
```

### Logo

Edit `frontend/src/components/brand/Logomark.tsx`

---

## ☁️ Keycloak Deployment

See `keycloak/README.md` for detailed deployment instructions.

### Quick Deploy

```bash
# Full deployment (creates Cloud SQL + deploys Keycloak)
./deployment/deploy-keycloak.sh all

# Just redeploy (after theme changes)
./deployment/deploy-keycloak.sh build
./deployment/deploy-keycloak.sh deploy
```

### Current Keycloak Instance

| | |
|---|---|
| **URL** | https://supervity-keycloak-67689851625.us-central1.run.app |
| **Admin** | admin / admin |
| **Realm** | supervity |
| **Client** | super-client-dnh-dev-0001 |

---

## 🛠️ Make Commands

| Command | Description |
|---------|-------------|
| `make up` | Start all services |
| `make down` | Stop all services |
| `make logs-be` | View backend logs |
| `make logs-fe` | View frontend logs |
| `make format` | Format all code |
| `make lint` | Lint all code |
| `make test-be` | Run backend tests |
| `make migrate-up` | Apply database migrations |

---

## 📝 Environment Variables

### Required

| Variable | Description |
|----------|-------------|
| `NEXTAUTH_SECRET` | Random secret for NextAuth.js |
| `KEYCLOAK_SERVER_URL` | Keycloak URL |
| `KEYCLOAK_CLIENT_ID` | OAuth client ID |
| `KEYCLOAK_CLIENT_SECRET` | OAuth client secret |

### Optional

| Variable | Default | Description |
|----------|---------|-------------|
| `APPROVED_EMAIL_DOMAINS` | `supervity.ai` | Domains for auto-approval |
| `KEYCLOAK_ADMIN_USERNAME` | `admin` | For Admin API access |
| `KEYCLOAK_ADMIN_PASSWORD` | `admin` | For Admin API access |

---

## 🧪 Testing

```bash
# Backend tests
make test-be

# Or manually
docker-compose exec backend pytest tests/ -v
```

---

## 📚 Documentation

- **[Keycloak Guide](./keycloak/README.md)** - Detailed Keycloak configuration
- **[Authorization Guide](./docs/Keycloak%20Developer%20Guide.md)** - How to secure APIs
- **[Deployment Guide](./docs/DEPLOYMENT.md)** - Production deployment

---

## ⚠️ Common Issues

### "OAuth error" when logging in
Clear cookies or use incognito. The app auto-clears stale sessions on error.

### API returns 401
Check that token is being passed. See browser Network tab for Authorization header.

### Admin page shows "Not Found"
Ensure API calls use `/api/admin/users` not `/admin/users`.

### Keycloak theme not updating
Rebuild and redeploy: `./deployment/deploy-keycloak.sh build && ./deployment/deploy-keycloak.sh deploy`

---

## 🏁 Checklist for New Projects

- [ ] Clone template and rename repository
- [ ] Update `.env` with new secrets
- [ ] Remove `/brand` page from sidebar
- [ ] Update branding (logo, colors, company name)
- [ ] Configure `APPROVED_EMAIL_DOMAINS`
- [ ] Deploy new Keycloak instance (or reuse shared)
- [ ] Add real functionality to Dashboard, Workbench, Settings
- [ ] Update this README for your project
