"""
Seed Supervity AI Demo Data

This script populates the Supervity AI features with demonstration data:
- Sample policies with natural language rules
- Pre-generated insights
- Example automation rules

Run with: python -m scripts.seed_ai_demo

Note: This is DEMO DATA for demonstration purposes.
When your AI API key is configured, all Supervity AI features become fully functional.
"""

import os
import sys
import logging
from datetime import datetime, timedelta, timezone
from uuid import uuid4

# Configure logging for CLI output
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s'
)
logger = logging.getLogger(__name__)

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ============================================================================
# Demo Policies
# ============================================================================

DEMO_POLICIES = [
    # ===== FINANCE / ACCOUNTS PAYABLE =====
    {
        "id": "demo-policy-001",
        "name": "💰 Finance: Auto-Approve Low Value Invoices",
        "description": "Automatically approve invoices under $500 without manual review",
        "natural_language": "If an invoice total is less than $500 and the vendor is in our approved vendor list, automatically approve for payment without requiring manual review",
        "refined_instruction": "Verify invoice amount < $500 AND vendor_status = 'approved'. If true, auto-approve and add note about low-value auto-processing.",
        "policy_type": "BASE",
        "entity_name": None,
        "priority": 10,
        "tags": ["finance", "automation", "accounts-payable", "demo"],
        "is_active": True,
        "dsl": {
            "conditions": [
                {"field": "amount", "operator": "lt", "value": 500},
                {"field": "vendor_status", "operator": "eq", "value": "approved"}
            ],
            "actions": [
                {"type": "auto_approve", "value": None},
                {"type": "add_note", "value": "Auto-approved: low-value invoice from approved vendor"}
            ],
            "match_mode": "all",
            "stop_on_match": True
        },
        "execution_count": 156,
        "is_demo": True
    },
    {
        "id": "demo-policy-002",
        "name": "💰 Finance: High-Value Transaction Approval",
        "description": "Require CFO approval for transactions over $50,000",
        "natural_language": "Any transaction or purchase order exceeding $50,000 must be reviewed and approved by the CFO before processing",
        "refined_instruction": "Check if amount > $50,000. Route to CFO approval queue. Send notification to finance-leadership@company.com.",
        "policy_type": "BASE",
        "entity_name": None,
        "priority": 5,
        "tags": ["finance", "compliance", "approval-workflow", "demo"],
        "is_active": True,
        "dsl": {
            "conditions": [{"field": "amount", "operator": "gt", "value": 50000}],
            "actions": [
                {"type": "require_approval", "value": "cfo"},
                {"type": "flag_review", "value": "High-value: requires CFO approval"},
                {"type": "notify", "value": "finance-leadership@company.com"}
            ],
            "match_mode": "all",
            "stop_on_match": True
        },
        "execution_count": 23,
        "is_demo": True
    },
    
    # ===== HR / PEOPLE OPERATIONS =====
    {
        "id": "demo-policy-003",
        "name": "👥 HR: New Employee Onboarding",
        "description": "Automatically assign onboarding tasks when a new employee is added",
        "natural_language": "When a new employee record is created, automatically assign the standard onboarding checklist, notify their manager, and schedule the Day 1 orientation meeting",
        "refined_instruction": "On new employee record creation: assign 'standard-onboarding-v2' checklist, notify manager_email, schedule day-1-orientation, add 'onboarding-in-progress' tag.",
        "policy_type": "BASE",
        "entity_name": None,
        "priority": 15,
        "tags": ["hr", "onboarding", "automation", "demo"],
        "is_active": True,
        "dsl": {
            "conditions": [
                {"field": "record_type", "operator": "eq", "value": "employee"},
                {"field": "status", "operator": "eq", "value": "new_hire"}
            ],
            "actions": [
                {"type": "assign_checklist", "value": "standard-onboarding-v2"},
                {"type": "notify", "value": "{{manager_email}}"},
                {"type": "schedule_meeting", "value": "day-1-orientation"}
            ],
            "match_mode": "all",
            "stop_on_match": False
        },
        "execution_count": 45,
        "is_demo": True
    },
    {
        "id": "demo-policy-004",
        "name": "👥 HR: PTO Auto-Approval",
        "description": "Auto-approve PTO requests under 3 days if balance sufficient",
        "natural_language": "Automatically approve paid time off requests that are 3 days or less, as long as the employee has enough PTO balance and there are no blackout dates",
        "refined_instruction": "If PTO request <= 3 days AND has_sufficient_balance = true AND is_blackout_period = false: auto-approve, update team calendar, notify manager, deduct balance.",
        "policy_type": "BASE",
        "entity_name": None,
        "priority": 20,
        "tags": ["hr", "pto", "leave-management", "demo"],
        "is_active": True,
        "dsl": {
            "conditions": [
                {"field": "request_type", "operator": "eq", "value": "pto"},
                {"field": "days_requested", "operator": "lte", "value": 3},
                {"field": "has_sufficient_balance", "operator": "eq", "value": True}
            ],
            "actions": [
                {"type": "auto_approve", "value": None},
                {"type": "notify", "value": "{{manager_email}}"}
            ],
            "match_mode": "all",
            "stop_on_match": True
        },
        "execution_count": 89,
        "is_demo": True
    },
    
    # ===== IT / SECURITY =====
    {
        "id": "demo-policy-005",
        "name": "🔒 IT: Suspicious Login Alert",
        "description": "Flag logins from new devices or unusual locations",
        "natural_language": "If a user logs in from a new device or from a country they have never logged in from before, flag the session for security review and send an alert to the user's email",
        "refined_instruction": "On login: if is_new_device OR is_unusual_location, flag for security review, notify user_email and security-team@company.com, require MFA verification.",
        "policy_type": "BASE",
        "entity_name": None,
        "priority": 1,
        "tags": ["it", "security", "authentication", "demo"],
        "is_active": True,
        "dsl": {
            "conditions": [
                {"field": "is_new_device", "operator": "eq", "value": True}
            ],
            "actions": [
                {"type": "flag_review", "value": "Suspicious login detected"},
                {"type": "notify", "value": "{{user_email}}"},
                {"type": "notify", "value": "security-team@company.com"},
                {"type": "require_mfa", "value": True}
            ],
            "match_mode": "any",
            "stop_on_match": False
        },
        "execution_count": 234,
        "is_demo": True
    },
    
    # ===== CUSTOMER SUPPORT =====
    {
        "id": "demo-policy-006",
        "name": "🎧 Support: VIP Customer Escalation",
        "description": "Auto-escalate tickets from enterprise customers",
        "natural_language": "When a support ticket is created by an enterprise-tier customer or a customer with annual contract value over $100K, automatically escalate to Tier 2 support and set priority to high",
        "refined_instruction": "If customer_tier IN ['enterprise', 'strategic']: set priority=high, assign to tier-2-support, add vip-customer tag, notify customer-success@company.com, set 4-hour SLA.",
        "policy_type": "BASE",
        "entity_name": None,
        "priority": 8,
        "tags": ["support", "escalation", "customer-success", "demo"],
        "is_active": True,
        "dsl": {
            "conditions": [
                {"field": "customer_tier", "operator": "in", "value": ["enterprise", "strategic"]}
            ],
            "actions": [
                {"type": "set_priority", "value": "high"},
                {"type": "assign_team", "value": "tier-2-support"},
                {"type": "add_tag", "value": "vip-customer"},
                {"type": "set_sla", "value": "4-hour-response"}
            ],
            "match_mode": "all",
            "stop_on_match": False
        },
        "execution_count": 67,
        "is_demo": True
    },
    
    # ===== PROCUREMENT =====
    {
        "id": "demo-policy-007",
        "name": "📦 Procurement: Preferred Vendor Routing",
        "description": "Auto-route purchase requests to preferred vendors",
        "natural_language": "For office supplies purchases, automatically suggest our preferred vendor OfficeMax. Apply negotiated discount rates automatically.",
        "refined_instruction": "If category = 'office-supplies': suggest vendor OfficeMax, apply 15% preferred discount, add note about preferred vendor rate.",
        "policy_type": "INSTRUCTION",
        "entity_name": "Office Supplies",
        "priority": 25,
        "tags": ["procurement", "vendor-management", "cost-savings", "demo"],
        "is_active": True,
        "dsl": {
            "conditions": [
                {"field": "category", "operator": "eq", "value": "office-supplies"}
            ],
            "actions": [
                {"type": "suggest_vendor", "value": "OfficeMax"},
                {"type": "apply_discount", "value": "15%"},
                {"type": "add_note", "value": "Preferred vendor rate applied"}
            ],
            "match_mode": "all",
            "stop_on_match": False
        },
        "execution_count": 112,
        "is_demo": True
    },
    
    # ===== COMPLIANCE =====
    {
        "id": "demo-policy-008",
        "name": "⚖️ Compliance: GDPR Data Request",
        "description": "Auto-route GDPR data requests to compliance team",
        "natural_language": "When a customer submits a data deletion or data export request, automatically create a compliance ticket, set a 30-day deadline, and notify the DPO",
        "refined_instruction": "If request_type IN ['data_deletion', 'data_export', 'right_to_be_forgotten']: create compliance-gdpr ticket, set 30-day deadline, assign to data-protection team, notify dpo@company.com.",
        "policy_type": "BASE",
        "entity_name": None,
        "priority": 3,
        "tags": ["compliance", "gdpr", "privacy", "legal", "demo"],
        "is_active": True,
        "dsl": {
            "conditions": [
                {"field": "request_type", "operator": "in", "value": ["data_deletion", "data_export"]}
            ],
            "actions": [
                {"type": "create_ticket", "value": "compliance-gdpr"},
                {"type": "set_deadline", "value": "30-days"},
                {"type": "assign_team", "value": "data-protection"},
                {"type": "notify", "value": "dpo@company.com"}
            ],
            "match_mode": "all",
            "stop_on_match": True
        },
        "execution_count": 28,
        "is_demo": True
    },
]


# ============================================================================
# Demo Insights
# ============================================================================

def get_demo_insights():
    """Generate demo insights with current timestamps."""
    now = datetime.now(timezone.utc)
    
    return [
        {
            "id": "demo-insight-001",
            "type": "pattern",
            "severity": "info",
            "title": "Peak Usage Pattern Detected",
            "description": "Most user activity occurs between 9 AM and 11 AM on weekdays. Tuesday shows 23% higher engagement than other days.",
            "data": {
                "peak_hours": "9:00 - 11:00",
                "peak_day": "Tuesday",
                "avg_daily_sessions": 156,
                "tuesday_increase": "23%"
            },
            "suggested_action": "Schedule system maintenance outside peak hours (before 8 AM or after 6 PM)",
            "action_type": "schedule_maintenance",
            "confidence": 0.92,
            "created_at": (now - timedelta(hours=2)).isoformat(),
            "is_demo": True
        },
        {
            "id": "demo-insight-002",
            "type": "anomaly",
            "severity": "warning",
            "title": "Unusual API Activity Spike",
            "description": "API requests spiked 340% at 3:15 AM, significantly outside normal usage patterns. Source traced to 3 IP addresses.",
            "data": {
                "spike_time": "03:15 AM",
                "normal_avg_requests": 45,
                "spike_requests": 198,
                "increase_percent": "340%",
                "source_ips": 3
            },
            "suggested_action": "Review API access logs and verify source IP addresses",
            "action_type": "investigate",
            "confidence": 0.95,
            "created_at": (now - timedelta(hours=6)).isoformat(),
            "is_demo": True
        },
        {
            "id": "demo-insight-003",
            "type": "recommendation",
            "severity": "info",
            "title": "Policy Optimization Opportunity",
            "description": "23 transactions were manually reviewed that match the 'Auto-Approve Low Value' policy criteria. Creating a supporting policy could save ~3.5 hours per week.",
            "data": {
                "manual_reviews": 23,
                "matching_criteria": "amount < $50, status = pending",
                "potential_savings_hours": 3.5,
                "suggested_threshold": "$50"
            },
            "suggested_action": "Create a complementary policy for amounts under $50",
            "action_type": "create_policy",
            "confidence": 0.88,
            "created_at": (now - timedelta(hours=12)).isoformat(),
            "is_demo": True
        },
        {
            "id": "demo-insight-004",
            "type": "trend",
            "severity": "info",
            "title": "Monthly Processing Volume Trend",
            "description": "Processing volume has increased 18% month-over-month for the past 3 months. Current trajectory suggests capacity planning may be needed.",
            "data": {
                "month_1_volume": 1250,
                "month_2_volume": 1475,
                "month_3_volume": 1740,
                "growth_rate": "18%",
                "projected_next_month": 2053
            },
            "suggested_action": "Review infrastructure capacity for projected growth",
            "action_type": "capacity_planning",
            "confidence": 0.85,
            "created_at": (now - timedelta(days=1)).isoformat(),
            "is_demo": True
        },
        {
            "id": "demo-insight-005",
            "type": "anomaly",
            "severity": "critical",
            "title": "Duplicate Transaction Detected",
            "description": "Two transactions with identical amounts, timestamps, and vendor details submitted within 2 seconds. Potential duplicate entry.",
            "data": {
                "transaction_1_id": "TXN-2024-001234",
                "transaction_2_id": "TXN-2024-001235",
                "amount": 4750.00,
                "vendor": "TechSupply Inc",
                "time_difference_seconds": 1.8
            },
            "suggested_action": "Review and potentially void duplicate transaction",
            "action_type": "review_duplicate",
            "confidence": 0.97,
            "created_at": (now - timedelta(minutes=30)).isoformat(),
            "is_demo": True
        },
    ]


# ============================================================================
# Demo Patterns
# ============================================================================

DEMO_PATTERNS = [
    {
        "name": "Peak Business Hours",
        "frequency": "daily",
        "confidence": 0.92,
        "sample_size": 2500,
        "description": "Activity peaks between 9-11 AM and 2-4 PM on weekdays",
        "is_demo": True
    },
    {
        "name": "Weekend Activity Drop",
        "frequency": "weekly",
        "confidence": 0.96,
        "sample_size": 8400,
        "description": "Weekend activity drops to 12% of weekday average",
        "is_demo": True
    },
    {
        "name": "Month-End Surge",
        "frequency": "monthly",
        "confidence": 0.89,
        "sample_size": 15000,
        "description": "Last 3 days of month show 45% higher transaction volume",
        "is_demo": True
    },
    {
        "name": "Vendor Preference Clustering",
        "frequency": "ongoing",
        "confidence": 0.78,
        "sample_size": 1200,
        "description": "Top 5 vendors account for 67% of all transactions",
        "is_demo": True
    },
]


# ============================================================================
# Demo Actions
# ============================================================================

DEMO_ACTIONS = [
    {
        "title": "Create policy for sub-$50 auto-approval",
        "priority": "high",
        "estimated_impact": "Save 3.5 hours/week",
        "action_type": "create_policy",
        "action_config": {
            "template": "auto_approve",
            "threshold": 50,
            "name_suggestion": "Auto-Approve Micro Transactions"
        },
        "is_demo": True
    },
    {
        "title": "Investigate 3 AM API spike",
        "priority": "high",
        "estimated_impact": "Security improvement",
        "action_type": "investigate",
        "action_config": {
            "log_type": "api_access",
            "time_range": "02:00-04:00",
            "focus": "unusual_ips"
        },
        "is_demo": True
    },
    {
        "title": "Review duplicate transaction pair",
        "priority": "critical",
        "estimated_impact": "Prevent $4,750 overpayment",
        "action_type": "review_transaction",
        "action_config": {
            "transaction_ids": ["TXN-2024-001234", "TXN-2024-001235"],
            "action": "void_duplicate"
        },
        "is_demo": True
    },
    {
        "title": "Plan infrastructure scaling",
        "priority": "medium",
        "estimated_impact": "Prevent future bottlenecks",
        "action_type": "capacity_planning",
        "action_config": {
            "timeline": "next_quarter",
            "projected_growth": "18%"
        },
        "is_demo": True
    },
]


# ============================================================================
# Seed Functions
# ============================================================================

def seed_policies_to_router():
    """
    Seed demo policies into the router's in-memory store.
    
    This modifies the _policies_store in the ai router.
    """
    from app.routers.ai import _policies_store
    
    now = datetime.now(timezone.utc)
    
    for policy in DEMO_POLICIES:
        policy_id = policy["id"]
        _policies_store[policy_id] = {
            **policy,
            "created_at": now - timedelta(days=7),  # Created a week ago
            "updated_at": now - timedelta(hours=2),  # Recently updated
            "last_executed_at": now - timedelta(hours=1) if policy["execution_count"] > 0 else None,
        }
    
    logger.info(f"✓ Seeded {len(DEMO_POLICIES)} demo policies")
    return len(DEMO_POLICIES)


def get_seed_data():
    """
    Get all seed data as a dictionary.
    
    Useful for API responses or JSON export.
    """
    return {
        "policies": DEMO_POLICIES,
        "insights": get_demo_insights(),
        "patterns": DEMO_PATTERNS,
        "actions": DEMO_ACTIONS,
        "metadata": {
            "seeded_at": datetime.now(timezone.utc).isoformat(),
            "is_demo_data": True,
            "note": "This is demonstration data. Configure your AI API key for full Supervity AI functionality."
        }
    }


def log_seed_summary():
    """Log a summary of the seed data."""
    logger.info("\n" + "="*70)
    logger.info("   AI DEMO DATA SEED SUMMARY - Multi-Domain Use Cases")
    logger.info("="*70)
    logger.info(f"\n📋 Policies by Domain: {len(DEMO_POLICIES)} total")
    
    # Group by domain based on emoji
    domains = {
        "💰": "Finance",
        "👥": "HR",
        "🔒": "IT Security",
        "🎧": "Customer Support",
        "📦": "Procurement",
        "⚖️": "Compliance"
    }
    
    for emoji, domain in domains.items():
        domain_policies = [p for p in DEMO_POLICIES if p['name'].startswith(emoji)]
        if domain_policies:
            logger.info(f"\n   {emoji} {domain} ({len(domain_policies)} policies)")
            for p in domain_policies:
                status = "✓" if p["is_active"] else "○"
                name = p['name'].split(': ', 1)[1] if ': ' in p['name'] else p['name']
                logger.info(f"      {status} {name}")
    
    insights = get_demo_insights()
    logger.info(f"\n💡 Insights: {len(insights)}")
    for i in insights:
        severity_icon = {"critical": "🔴", "warning": "🟡", "info": "🔵"}.get(i["severity"], "⚪")
        logger.info(f"   {severity_icon} {i['title']} ({i['type']})")
    
    logger.info(f"\n📊 Patterns: {len(DEMO_PATTERNS)}")
    for p in DEMO_PATTERNS:
        logger.info(f"   • {p['name']} - {p['frequency']}")
    
    logger.info(f"\n⚡ Recommended Actions: {len(DEMO_ACTIONS)}")
    for a in DEMO_ACTIONS:
        priority_icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(a["priority"], "⚪")
        logger.info(f"   {priority_icon} {a['title']}")
    
    logger.info("\n" + "-"*60)
    logger.info("ℹ️  This is DEMO DATA for demonstration purposes.")
    logger.info("   Configure your AI API key for full Supervity AI functionality.")
    logger.info("="*60 + "\n")


# ============================================================================
# Main
# ============================================================================

if __name__ == "__main__":
    log_seed_summary()
    
    # If running with --seed flag, actually seed the data
    if "--seed" in sys.argv:
        try:
            count = seed_policies_to_router()
            logger.info(f"\n✅ Successfully seeded {count} policies to the router!")
        except Exception as e:
            logger.error(f"\n❌ Error seeding data: {e}")
            logger.error("   Note: Router must be imported for in-memory seeding.")

