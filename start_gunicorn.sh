#!/bin/sh

# Unified entrypoint script for the application
# Handles both development and production environments
#
# PRODUCTION:
#   - Auto-detects empty database and runs migrations if needed
#   - Multiple workers are spawned
#   - App is preloaded before forking workers
#
# DEVELOPMENT:
#   - Single worker with hot reload
#   - Migrations always run on startup

set -e  # Exit immediately if a command exits with a non-zero status

echo "🚀 Starting application..."
echo "   Environment: ${APP_ENV:-development}"

# Determine which gunicorn config to use based on environment
if [ "${APP_ENV}" = "production" ]; then
    echo "🏭 Production mode detected"
    
    # Check database and run migrations if needed
    echo "🔍 Checking database state..."
    
    # Temporarily disable exit-on-error for the database check
    set +e
    python -c "
import os
import sys
from urllib.parse import urlparse, parse_qs

database_url = os.getenv('DATABASE_URL', '')
if not database_url:
    print('⚠️  DATABASE_URL not set, skipping DB check')
    sys.exit(0)

try:
    import psycopg2
    
    parsed = urlparse(database_url)
    conn_params = {
        'user': parsed.username,
        'password': parsed.password,
        'database': parsed.path.lstrip('/'),
        'connect_timeout': 10
    }
    
    query_params = parse_qs(parsed.query)
    if 'host' in query_params:
        conn_params['host'] = query_params['host'][0]
    elif parsed.hostname:
        conn_params['host'] = parsed.hostname
        conn_params['port'] = str(parsed.port or 5432)
    
    conn = psycopg2.connect(**conn_params)
    cur = conn.cursor()
    
    # Check if alembic_version table exists (indicates migrations have run)
    cur.execute(\"\"\"
        SELECT EXISTS (
            SELECT FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name = 'alembic_version'
        );
    \"\"\")
    has_migrations = cur.fetchone()[0]
    
    cur.close()
    conn.close()
    
    if has_migrations:
        print('✅ Database has migrations, ready to start')
        sys.exit(0)  # Exit 0 = migrations exist
    else:
        print('📋 Database is empty, migrations needed')
        sys.exit(1)  # Exit 1 = need migrations
        
except Exception as e:
    print(f'⚠️  Database check failed: {e}')
    sys.exit(2)  # Exit 2 = error, try migrations anyway
"
    DB_STATUS=$?
    set -e  # Re-enable exit-on-error
    
    if [ $DB_STATUS -ne 0 ]; then
        echo "📄 Running database migrations..."
        alembic upgrade head
        echo "✅ Migrations complete!"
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
