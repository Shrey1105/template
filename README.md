# AI Command Center - Full-Stack Template

This repository contains a production-ready, secure, and scalable template for building modern, AI-first web applications. It features a Python/FastAPI backend, a Next.js/React frontend, and Keycloak for identity management, all fully containerized with Docker and backed by PostgreSQL.

---

### ✨ Core Features

*   **Production-Ready Stack:** FastAPI, Next.js, PostgreSQL, and Keycloak working in harmony.
*   **Pluggable Authorization Engine:** Define complex, context-aware access control rules in simple JSON. Secure by default.
*   **Fully Containerized:** A consistent and reproducible development environment powered by Docker and Docker Compose.
*   **Cloud-Ready:** Keycloak deploys to Google Cloud Run with Cloud SQL for centralized authentication.
*   **Excellent Developer Experience:** Get up and running with a single command. Includes out-of-the-box user roles, test accounts, database migrations, code formatting, and linting.
*   **AI-First Architecture:** Designed from the ground up to support building "AI Command Centers" where AI is a primary actor.

---

### 💻 Technology Stack

| Area      | Technology                                    | Purpose                                       |
|-----------|-----------------------------------------------|-----------------------------------------------|
| Backend   | **Python 3.11** with **FastAPI**              | High-performance, modern API development.     |
| Frontend  | **Next.js 15** with **React 19** & **TypeScript** | A robust framework for building user interfaces.  |
| Identity  | **Keycloak 24** on **Google Cloud Run**       | Centralized, persistent, and scalable IAM.    |
| Database  | **PostgreSQL 15** (Local) + **Cloud SQL** (Keycloak) | Reliable, feature-rich relational database.   |
| DevOps    | **Docker** & **Docker Compose**               | Containerization and service orchestration.     |

---

### ✅ Prerequisites

Ensure you have the following installed on your local machine:
*   [Docker](https://www.docker.com/get-started)
*   [Docker Compose](https://docs.docker.com/compose/install/) (usually included with Docker Desktop)
*   [Google Cloud SDK](https://cloud.google.com/sdk/docs/install) (for cloud deployment)
*   `make` (available on macOS and Linux, or via Chocolatey/WSL on Windows)

---

### 🚀 Getting Started (Local Development)

Follow these steps to get your local development environment running.

#### 1. Clone the Repository
```bash
git clone https://github.com/super-mohit/template.git
cd template
```

#### 2. Create Your Environment File
Copy the example environment file. This is your single source of truth for all local configuration.
```bash
cp .env.example .env
```

#### 3. Configure Environment Variables
Open the `.env` file and fill in the required values:

```bash
# Generate NEXTAUTH_SECRET
openssl rand -base64 32
```

**Required variables:**
- `NEXTAUTH_SECRET` - Paste the generated value
- `KEYCLOAK_CLIENT_SECRET` - Already pre-configured as `supervity-witty`

> ⚠️ **Important:** The client secret is set to `supervity-witty` for team consistency. **Do NOT regenerate it** in the Keycloak Admin Console, as this will break authentication for other team members.

#### 4. Launch the Application
```bash
make up
```

#### 5. You're All Set!
*   **Frontend Application:** [http://localhost:3001/app1](http://localhost:3001/app1)
*   **Backend API Docs:** [http://localhost:8001/docs](http://localhost:8001/docs)

**Pre-configured Application Users:**
| Username | Password | Role |
|----------|----------|------|
| `super_admin` | `password` | Admin |
| `super_user` | `password` | User |

---

## ☁️ Cloud Deployment (Keycloak on Google Cloud Run)

This template uses a **centralized Keycloak** hosted on Google Cloud Run with Cloud SQL PostgreSQL. This means all developers share the same authentication server.

### Prerequisites

1. Google Cloud project with billing enabled
2. `gcloud` CLI authenticated: `gcloud auth login`
3. Docker configured for Artifact Registry

### Step 1: Create Cloud SQL Database

```bash
# Create PostgreSQL instance (if not exists)
gcloud sql instances create YOUR_INSTANCE_NAME \
  --database-version=POSTGRES_15 \
  --tier=db-g1-small \
  --region=us-central1 \
  --project=YOUR_PROJECT_ID

# Create keycloak database
gcloud sql databases create keycloak \
  --instance=YOUR_INSTANCE_NAME \
  --project=YOUR_PROJECT_ID

# Set postgres password and store in Secret Manager
NEW_PW=$(openssl rand -base64 24)
gcloud sql users set-password postgres \
  --instance=YOUR_INSTANCE_NAME \
  --password="$NEW_PW" \
  --project=YOUR_PROJECT_ID

gcloud secrets create db-password --data-file=<(echo -n "$NEW_PW") --project=YOUR_PROJECT_ID
```

### Step 2: Create Artifact Registry Repository

```bash
gcloud artifacts repositories create template-deployment \
  --repository-format=docker \
  --location=us-central1 \
  --description="Template deployment Docker images" \
  --project=YOUR_PROJECT_ID
```

### Step 3: Build and Push Keycloak Image

```bash
# Configure Docker for Artifact Registry
gcloud auth configure-docker us-central1-docker.pkg.dev

# Build for AMD64 (required for Cloud Run)
docker buildx build \
  --platform=linux/amd64 \
  -f keycloak/Dockerfile.cloud \
  -t us-central1-docker.pkg.dev/YOUR_PROJECT_ID/template-deployment/keycloak:v1 \
  ./keycloak \
  --push
```

### Step 4: Grant Secret Access to Cloud Run

```bash
# Get the default compute service account
SA="$(gcloud projects describe YOUR_PROJECT_ID --format='value(projectNumber)')-compute@developer.gserviceaccount.com"

# Grant access to the database password secret
gcloud secrets add-iam-policy-binding db-password \
  --member="serviceAccount:$SA" \
  --role="roles/secretmanager.secretAccessor" \
  --project=YOUR_PROJECT_ID
```

### Step 5: Deploy Keycloak to Cloud Run

```bash
# Get Cloud SQL connection name
CONNECTION_NAME=$(gcloud sql instances describe YOUR_INSTANCE_NAME \
  --project=YOUR_PROJECT_ID \
  --format="value(connectionName)")

# Get Cloud SQL public IP
DB_HOST=$(gcloud sql instances describe YOUR_INSTANCE_NAME \
  --project=YOUR_PROJECT_ID \
  --format="value(ipAddresses[0].ipAddress)")

# Authorize all IPs (for Cloud Run serverless)
gcloud sql instances patch YOUR_INSTANCE_NAME \
  --authorized-networks=0.0.0.0/0 \
  --project=YOUR_PROJECT_ID \
  --quiet

# Deploy to Cloud Run
gcloud run deploy supervity-auth \
  --image=us-central1-docker.pkg.dev/YOUR_PROJECT_ID/template-deployment/keycloak:v1 \
  --platform=managed \
  --region=us-central1 \
  --allow-unauthenticated \
  --port=8080 \
  --memory=2Gi \
  --cpu=2 \
  --min-instances=0 \
  --max-instances=2 \
  --timeout=600 \
  --cpu-boost \
  --set-env-vars="KC_DB=postgres,KC_DB_URL_HOST=$DB_HOST,KC_DB_URL_PORT=5432,KC_DB_URL_DATABASE=keycloak,KC_DB_USERNAME=postgres,KC_PROXY=edge,KC_HOSTNAME_STRICT=false,KC_HTTP_ENABLED=true,KEYCLOAK_ADMIN=admin,KEYCLOAK_ADMIN_PASSWORD=admin" \
  --set-secrets="KC_DB_PASSWORD=db-password:latest" \
  --project=YOUR_PROJECT_ID
```

### Step 6: Set Hostname (After Deployment)

After deployment, get the Cloud Run URL and set the hostname:

```bash
# Get the service URL
SERVICE_URL=$(gcloud run services describe supervity-auth \
  --region=us-central1 \
  --project=YOUR_PROJECT_ID \
  --format="value(status.url)")

# Extract hostname (remove https://)
HOSTNAME=$(echo $SERVICE_URL | sed 's|https://||')

# Update with hostname
gcloud run services update supervity-auth \
  --update-env-vars="KC_HOSTNAME=$HOSTNAME" \
  --region=us-central1 \
  --project=YOUR_PROJECT_ID
```

### Step 7: Update Local Configuration

Update your `.env` file with the Cloud Run URL:

```bash
KEYCLOAK_SERVER_URL=https://YOUR_CLOUD_RUN_URL.run.app
NEXT_PUBLIC_KEYCLOAK_URL=https://YOUR_CLOUD_RUN_URL.run.app
```

### Step 8: Configure Keycloak Redirect URIs

1. Go to: `https://YOUR_CLOUD_RUN_URL.run.app/admin`
2. Login: `admin` / `admin`
3. Switch to **supervity** realm
4. Go to: **Clients** → **super-client-dnh-dev-0001** → **Settings**
5. Add **Valid Redirect URIs:**
   - `http://localhost:3001/*`
   - `http://localhost:3001/app1/*`
6. Add **Web Origins:** `http://localhost:3001`
7. Save

> **Note:** The client secret is pre-configured as `supervity-witty` and is already set in `.env.example`. Do NOT regenerate it in Keycloak as this will break authentication for all team members.

---

### 🛠️ Core `make` Commands

Use these shortcuts to manage your development environment:

| Command           | Description                                                        |
|-------------------|--------------------------------------------------------------------|
| `make up`         | ✅ Build and start all services in the background.                   |
| `make down`       | 🛑 Stop and remove all running containers.                         |
| `make logs-be`    | 👀 View the real-time logs for the backend service.                  |
| `make logs-fe`    | 👀 View the real-time logs for the frontend service.                 |
| `make format`     | 🎨 Automatically format all backend and frontend code.               |
| `make lint`       | 🔍 Lint all backend and frontend code for issues.                    |
| `make test-be`    | 🧪 Run the backend test suite with pytest.                           |
| `make migrate-up` | ⬆️  Apply all pending database migrations to the application DB.   |
| `make cloud-build`| 🔨 Build Keycloak Docker image for Cloud Run.                       |
| `make cloud-push` | 🚀 Push Keycloak image to Artifact Registry.                        |

---

### 📂 Project Structure

```
.
├── app/                  # The Python/FastAPI backend application
├── docs/                 # All project documentation (Playbook, Guides)
├── frontend/             # The Next.js/React frontend application
├── gunicorn/             # Gunicorn configuration for dev/prod
├── keycloak/
│   ├── import/           # Keycloak realm configuration (auto-imported)
│   └── Dockerfile.cloud  # Cloud Run optimized Keycloak image
├── packages/             # Python dependency lists
├── utils/                # Shared utility scripts (e.g., wait_for_db.py)
├── tests/                # Backend test suite
├── docker-compose.yml    # Orchestrates local services (no Keycloak)
├── Makefile              # Command shortcuts for development
└── README.md             # You are here!
```

---

### 🏗️ Architecture Diagram

The following diagram illustrates the complete authentication and authorization flow in this template, showing how the User Browser, Frontend, Backend, Keycloak, and databases interact:

![Architecture Diagram](./docs/architecture-diagram.png)

This diagram covers:
*   **OAuth 2.0 / OpenID Connect Flow:** From initial login through token exchange and validation
*   **Session Management:** How NextAuth.js manages encrypted sessions
*   **API Authorization:** Token validation and backend security boundaries
*   **Database Interactions:** Both the application database and Keycloak's PostgreSQL instance

---

### 🚀 Next Steps

*   To understand the core philosophy, read the **[AI Command Center Playbook](./docs/cc-playbook.md)**.
*   To learn how to add new APIs and secure them, consult the **[Keycloak Developer Guide](./docs/Keycloak%20Developer%20Guide.md)**.
*   To understand the production deployment strategy, read the **[Deployment Guide](./docs/DEPLOYMENT.md)**.

---

### ✏️ Customizing This README

**Remember to edit this README to describe your new application, removing or replacing these setup instructions with documentation relevant to your project.**
