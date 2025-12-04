#!/usr/bin/env python3
"""
Database cleanup script.
Drops all tables in the public schema and recreates it.
Used by the cleanup-db Cloud Run Job.
"""

import os
import sys

def cleanup_database():
    from sqlalchemy import create_engine, text
    
    database_url = os.environ.get('DATABASE_URL')
    if not database_url:
        print("ERROR: DATABASE_URL environment variable not set")
        sys.exit(1)
    
    print(f"🗑️  Cleaning database...")
    print(f"   URL: {database_url.split('@')[0]}@***")
    
    try:
        engine = create_engine(database_url)
        with engine.connect() as conn:
            # Drop all tables by dropping and recreating the public schema
            conn.execute(text('DROP SCHEMA public CASCADE'))
            conn.execute(text('CREATE SCHEMA public'))
            conn.execute(text('GRANT ALL ON SCHEMA public TO postgres'))
            conn.execute(text('GRANT ALL ON SCHEMA public TO public'))
            conn.commit()
        
        print("✅ Database cleaned! All tables dropped.")
        
    except Exception as e:
        print(f"❌ Error cleaning database: {e}")
        sys.exit(1)

if __name__ == "__main__":
    cleanup_database()
