#!/usr/bin/env python3
"""
Database seeding script.
Populates the database with initial sample data.
Used by the seed-db Cloud Run Job.
"""

import logging
import os
import sys
from datetime import datetime, timedelta

# Configure logging for scripts
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger(__name__)

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import sessionmaker

from app.core.database import engine
from app.models.item import Item
from app.models.ticket import Ticket, Employee

# Create a new session for this script
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def seed_employees(db):
    """Seed employee data."""
    if db.query(Employee).count() > 0:
        log.info("Employees table is not empty, skipping seeding.")
        return

    log.info("Adding sample employees...")
    employees = [
        Employee(
            name="Sarah Johnson",
            email="sarah.johnson@company.com",
            department="Engineering",
            role="Senior Developer",
            phone="+1-555-0101",
            is_active=1,
        ),
        Employee(
            name="Michael Chen",
            email="michael.chen@company.com",
            department="Engineering",
            role="Tech Lead",
            phone="+1-555-0102",
            is_active=1,
        ),
        Employee(
            name="Emily Rodriguez",
            email="emily.rodriguez@company.com",
            department="Product",
            role="Product Manager",
            phone="+1-555-0103",
            is_active=1,
        ),
        Employee(
            name="James Wilson",
            email="james.wilson@company.com",
            department="Design",
            role="UX Designer",
            phone="+1-555-0104",
            is_active=1,
        ),
        Employee(
            name="Lisa Thompson",
            email="lisa.thompson@company.com",
            department="Support",
            role="Support Lead",
            phone="+1-555-0105",
            is_active=1,
        ),
        Employee(
            name="David Kim",
            email="david.kim@company.com",
            department="Engineering",
            role="DevOps Engineer",
            phone="+1-555-0106",
            is_active=1,
        ),
        Employee(
            name="Amanda Foster",
            email="amanda.foster@company.com",
            department="Marketing",
            role="Marketing Manager",
            phone="+1-555-0107",
            is_active=1,
        ),
        Employee(
            name="Robert Martinez",
            email="robert.martinez@company.com",
            department="Sales",
            role="Sales Director",
            phone="+1-555-0108",
            is_active=1,
        ),
    ]
    db.add_all(employees)
    db.commit()
    log.info(f"Added {len(employees)} sample employees.")


def seed_tickets(db):
    """Seed ticket data."""
    if db.query(Ticket).count() > 0:
        log.info("Tickets table is not empty, skipping seeding.")
        return

    log.info("Adding sample tickets...")
    now = datetime.utcnow()

    tickets = [
        Ticket(
            title="Login page not loading on mobile devices",
            description="Users report that the login page shows a blank screen on iOS Safari. This affects approximately 15% of our mobile users. Steps to reproduce: 1. Open app on iPhone 2. Navigate to login 3. See blank screen",
            status="open",
            priority="high",
            category="bug",
            assignee="Sarah Johnson",
            reporter="Lisa Thompson",
            created_at=now - timedelta(days=2),
            updated_at=now - timedelta(hours=4),
            due_date=now + timedelta(days=3),
            tags="mobile,ios,login,critical",
        ),
        Ticket(
            title="Add dark mode support",
            description="Feature request to implement dark mode across the application. This has been requested by multiple enterprise customers. Should follow system preferences by default with manual override option.",
            status="in_progress",
            priority="medium",
            category="feature",
            assignee="James Wilson",
            reporter="Emily Rodriguez",
            created_at=now - timedelta(days=7),
            updated_at=now - timedelta(days=1),
            due_date=now + timedelta(days=14),
            tags="ui,dark-mode,enterprise",
        ),
        Ticket(
            title="Database connection timeout errors",
            description="Production database experiencing intermittent connection timeouts during peak hours (2-4 PM EST). Need to investigate connection pool settings and consider scaling options.",
            status="in_progress",
            priority="urgent",
            category="bug",
            assignee="David Kim",
            reporter="Michael Chen",
            created_at=now - timedelta(days=1),
            updated_at=now - timedelta(hours=2),
            due_date=now + timedelta(days=1),
            tags="database,performance,production",
        ),
        Ticket(
            title="Update user onboarding documentation",
            description="The current onboarding docs are outdated and missing information about new features released in Q3. Need to add tutorials for dashboard customization and API key management.",
            status="open",
            priority="low",
            category="task",
            assignee="Amanda Foster",
            reporter="Emily Rodriguez",
            created_at=now - timedelta(days=5),
            updated_at=now - timedelta(days=5),
            due_date=now + timedelta(days=10),
            tags="documentation,onboarding",
        ),
        Ticket(
            title="Implement SSO for enterprise customers",
            description="Enterprise customers require SAML-based SSO integration. Should support Okta, Azure AD, and Google Workspace. Priority for Q4 roadmap.",
            status="pending",
            priority="high",
            category="feature",
            assignee="Michael Chen",
            reporter="Robert Martinez",
            created_at=now - timedelta(days=14),
            updated_at=now - timedelta(days=3),
            due_date=now + timedelta(days=30),
            tags="sso,enterprise,security",
        ),
        Ticket(
            title="Export functionality not working for large datasets",
            description="When trying to export more than 10,000 records, the export fails with a timeout error. Need to implement chunked export or background job processing.",
            status="open",
            priority="medium",
            category="bug",
            assignee="Sarah Johnson",
            reporter="Lisa Thompson",
            created_at=now - timedelta(days=3),
            updated_at=now - timedelta(days=3),
            due_date=now + timedelta(days=7),
            tags="export,performance,data",
        ),
        Ticket(
            title="Customer feedback: Improve search functionality",
            description="Multiple customers have requested better search capabilities including: fuzzy search, filters, and saved searches. Consider implementing Elasticsearch integration.",
            status="open",
            priority="medium",
            category="feature",
            assignee=None,
            reporter="Lisa Thompson",
            created_at=now - timedelta(days=10),
            updated_at=now - timedelta(days=10),
            due_date=now + timedelta(days=21),
            tags="search,ux,customer-feedback",
        ),
        Ticket(
            title="Security audit findings - XSS vulnerability",
            description="Security audit identified potential XSS vulnerability in comment section. All user input needs to be sanitized before rendering. High priority security fix.",
            status="resolved",
            priority="urgent",
            category="bug",
            assignee="Michael Chen",
            reporter="David Kim",
            created_at=now - timedelta(days=5),
            updated_at=now - timedelta(hours=12),
            due_date=now - timedelta(days=2),
            tags="security,xss,audit",
        ),
        Ticket(
            title="Set up automated testing pipeline",
            description="Need to implement CI/CD pipeline with automated testing. Should include unit tests, integration tests, and end-to-end tests. Target 80% code coverage.",
            status="in_progress",
            priority="medium",
            category="task",
            assignee="David Kim",
            reporter="Michael Chen",
            created_at=now - timedelta(days=8),
            updated_at=now - timedelta(days=2),
            due_date=now + timedelta(days=5),
            tags="testing,ci-cd,devops",
        ),
        Ticket(
            title="Mobile app push notifications not delivered",
            description="Push notifications are not being delivered to Android devices running Android 13+. May be related to new notification permission requirements.",
            status="open",
            priority="high",
            category="bug",
            assignee=None,
            reporter="Lisa Thompson",
            created_at=now - timedelta(hours=6),
            updated_at=now - timedelta(hours=6),
            due_date=now + timedelta(days=2),
            tags="mobile,android,notifications",
        ),
    ]
    db.add_all(tickets)
    db.commit()
    log.info(f"Added {len(tickets)} sample tickets.")


def seed_items(db):
    """Seed item data."""
    if db.query(Item).count() > 0:
        log.info("Items table is not empty, skipping seeding.")
        return

    log.info("Adding sample items...")
    items = [
        Item(
            name="First Sample Item",
            description="This is a test item from the seeder.",
        ),
        Item(
            name="Second Sample Item",
            description="Another test item for demonstration.",
        ),
    ]
    db.add_all(items)
    db.commit()
    log.info(f"Added {len(items)} sample items.")


def seed_data():
    """Populates the database with initial data."""
    db = SessionLocal()
    try:
        log.info("Seeding initial data...")

        # Seed all tables
        seed_employees(db)
        seed_tickets(db)
        seed_items(db)

        log.info("✅ Data seeding complete.")

    except Exception as e:
        log.error(f"❌ An error occurred during data seeding: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    log.info("--- Starting Database Seeding ---")
    seed_data()
