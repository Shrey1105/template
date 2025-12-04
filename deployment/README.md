# AI Command Center - Cloud Deployment

This folder contains everything needed to deploy the AI Command Center to Google Cloud Run.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Google Cloud Run                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────────┐   │
│  │   Frontend   │───▶│   Backend    │───▶│  Cloud SQL           │   │
│  │   (Next.js)  │    │   (FastAPI)  │    │  (PostgreSQL)        │   │
│  └──────────────┘    └──────────────┘    └──────────────────────┘   │
│         │                   │                                        │
│         └───────────────────┴───────────────────────────────────────┼──▶ Keycloak (Shared)
│                                                                      │    supervity-auth
└─────────────────────────────────────────────────────────────────────┘
```

## Prerequisites

1. **Google Cloud CLI** installed and authenticated:
   ```bash
   gcloud auth login
   gcloud auth application-default login
   ```

2. **Docker** installed and running

3. **GCP Project** with billing enabled

## Quick Start

### 1. Configure Environment

```bash
# Copy the example config
cp deployment/prod.env.example deployment/prod.env

# Edit with your values
nano deployment/prod.env
```

**Key values to set:**
- `PROJECT_ID` - Your GCP project ID
- `DB_PASSWORD` - Strong password for the database
- `NEXTAUTH_SECRET` - Generate with `openssl rand -base64 32`

### 2. First-Time Deployment

```bash
# Make script executable
chmod +x deployment/deploy.sh

# Run complete deployment
./deployment/deploy.sh all
```

This will:
1. Enable required GCP APIs
2. Create Artifact Registry repository
3. Create Cloud SQL database
4. Create secrets in Secret Manager
5. Build and push Docker images
6. Deploy services to Cloud Run
7. Run database migrations

### 3. Update Keycloak Redirect URIs

After deployment, add the frontend URL to Keycloak:

1. Go to: https://supervity-auth-67689851625.us-central1.run.app/admin
2. Login: `admin` / `admin`
3. Switch to **supervity** realm
4. Go to: **Clients** → **super-client-dnh-dev-0001** → **Settings**
5. Add **Valid Redirect URIs:** `https://YOUR-FRONTEND-URL/*`
6. Add **Web Origins:** `https://YOUR-FRONTEND-URL`
7. Save

## Commands Reference

### Initial Deployment
| Command | Description |
|---------|-------------|
| `./deployment/deploy.sh setup` | Create GCP resources (Cloud SQL, Artifact Registry) |
| `./deployment/deploy.sh build` | Build and push Docker images |
| `./deployment/deploy.sh deploy` | Deploy services to Cloud Run |
| `./deployment/deploy.sh all` | Run all phases (first-time deployment) |

### After Code Changes
| Command | Description |
|---------|-------------|
| `./deployment/deploy.sh redeploy` | Rebuild and redeploy ALL services |
| `./deployment/deploy.sh redeploy-backend` | Rebuild and redeploy backend only |
| `./deployment/deploy.sh redeploy-frontend` | Rebuild and redeploy frontend only |

### Database
| Command | Description |
|---------|-------------|
| `./deployment/deploy.sh migrate` | Run Alembic migrations |

### Utilities
| Command | Description |
|---------|-------------|
| `./deployment/deploy.sh status` | Show deployment status |
| `./deployment/deploy.sh secrets` | Create/update secrets |
| `./deployment/deploy.sh logs` | Show backend logs |
| `./deployment/deploy.sh logs cc-frontend` | Show frontend logs |

## Configuration Reference

### prod.env Variables

```bash
# GCP Project
PROJECT_ID=your-project-id        # Your GCP project
REGION=us-central1                # Cloud Run region
REPO_NAME=ai-command-center       # Artifact Registry repository name

# Service Names
BACKEND_SERVICE=cc-backend        # Backend Cloud Run service name
FRONTEND_SERVICE=cc-frontend      # Frontend Cloud Run service name

# Database
DB_INSTANCE_NAME=cc-database      # Cloud SQL instance name
DB_NAME=app_db                    # Database name
DB_USER=postgres                  # Database user
DB_PASSWORD=xxx                   # Database password (use strong password!)

# Keycloak (shared instance)
KEYCLOAK_SERVER_URL=https://supervity-auth-67689851625.us-central1.run.app
KEYCLOAK_REALM=supervity
KEYCLOAK_CLIENT_ID=super-client-dnh-dev-0001
KEYCLOAK_CLIENT_SECRET=supervity-witty

# NextAuth
NEXTAUTH_SECRET=xxx               # Generate with: openssl rand -base64 32

# Resource Limits
BACKEND_MEMORY=1Gi
BACKEND_CPU=1
FRONTEND_MEMORY=512Mi
FRONTEND_CPU=1
```

## Costs

Estimated monthly costs (with minimal traffic):
- **Cloud Run**: ~$0-10 (pay per use, min-instances=0)
- **Cloud SQL** (db-g1-small): ~$30-50
- **Artifact Registry**: ~$0.10 per GB stored
- **Secret Manager**: ~$0.06 per secret version

**Tip**: Set `BACKEND_MIN_INSTANCES=0` and `FRONTEND_MIN_INSTANCES=0` to minimize costs during development.

## Troubleshooting

### "Permission denied" on deploy.sh
```bash
chmod +x deployment/deploy.sh
```

### Database connection issues
1. Check Cloud SQL is running:
   ```bash
   ./deployment/deploy.sh status
   ```
2. Verify authorized networks include `0.0.0.0/0`
3. Check secrets are configured:
   ```bash
   gcloud secrets list
   ```

### Frontend can't reach backend
1. Check CORS is configured with frontend URL
2. Verify `NEXT_PUBLIC_API_URL` is correct in frontend env
3. Check backend logs:
   ```bash
   ./deployment/deploy.sh logs cc-backend
   ```

### Authentication not working
1. Verify Keycloak redirect URIs are set correctly
2. Check frontend is using correct Keycloak URL
3. Verify client secret matches (`supervity-witty`)

## Security Notes

1. **Secrets**: All sensitive values are stored in Secret Manager
2. **Database**: Consider restricting authorized networks in production
3. **Keycloak**: The shared instance uses the same credentials for all projects
4. **HTTPS**: Cloud Run automatically provides SSL certificates

## Clean Up

To remove all deployed resources:

```bash
# Delete Cloud Run services
gcloud run services delete cc-backend --region=us-central1 --quiet
gcloud run services delete cc-frontend --region=us-central1 --quiet

# Delete Cloud SQL (WARNING: deletes all data!)
gcloud sql instances delete cc-database --quiet

# Delete secrets
gcloud secrets delete cc-database-url --quiet
gcloud secrets delete cc-keycloak-client-secret --quiet
gcloud secrets delete cc-nextauth-secret --quiet

# Delete Artifact Registry images (optional)
gcloud artifacts repositories delete ai-command-center --location=us-central1 --quiet
```
