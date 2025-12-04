#!/bin/sh

# Unified entrypoint script for the application
# Handles both development and production environments
#
# PRODUCTION:
#   - Migrations are run via separate Cloud Run Job (not here)
#   - Multiple workers are spawned
#   - App is preloaded before forking workers
#
# DEVELOPMENT:
#   - Single worker with hot reload
#   - Migrations run on startup

set -e  # Exit immediately if a command exits with a non-zero status

echo "🚀 Starting application..."
echo "   Environment: ${APP_ENV:-development}"

# Determine which gunicorn config to use based on environment
if [ "${APP_ENV}" = "production" ]; then
    echo "🏭 Production mode detected"
    
    # In production, migrations are handled by a separate Cloud Run Job
    # This prevents race conditions when multiple workers start
    
    # Optional: Quick DB connectivity check (non-blocking)
    if [ "${SKIP_DB_CHECK:-false}" != "true" ]; then
        echo "🔍 Verifying database connectivity..."
        python -c "
import os
import sys
from urllib.parse import urlparse, parse_qs

try:
    import psycopg2
    
    database_url = os.getenv('DATABASE_URL', '')
    if not database_url:
        print('⚠️  DATABASE_URL not set, skipping DB check')
        sys.exit(0)
    
    parsed = urlparse(database_url)
    conn_params = {
        'user': parsed.username,
        'password': parsed.password,
        'database': parsed.path.lstrip('/'),
        'connect_timeout': 5
    }
    
    query_params = parse_qs(parsed.query)
    if 'host' in query_params:
        conn_params['host'] = query_params['host'][0]
    elif parsed.hostname:
        conn_params['host'] = parsed.hostname
        conn_params['port'] = str(parsed.port or 5432)
    
    conn = psycopg2.connect(**conn_params)
    conn.close()
    print('✅ Database connectivity verified')
except Exception as e:
    print(f'⚠️  Database check failed: {e}')
    print('   Proceeding anyway (migrations should have run via Cloud Run Job)')
" || true
    fi
    
    echo "🏭 Starting production server with dynamic workers..."
    exec gunicorn -c gunicorn/prod.py app.main:app
    
else
    echo "🛠️  Development mode detected"
    
    # Wait for database to be ready (development only)
    echo "🔍 Waiting for database..."
    python utils/wait_for_db.py
    
    # Run database migrations (safe in dev - single worker)
    echo "📄 Running database migrations..."
    alembic upgrade head
    
    echo "🛠️  Starting development server..."
    exec gunicorn -c gunicorn/dev.py app.main:app
fi
