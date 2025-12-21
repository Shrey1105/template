"""
Supervity AI Router - API endpoints for AI features (chat, policies, insights)

Note: Demo data is automatically loaded on startup.
Configure your AI API key for full Supervity AI functionality.
"""

import logging
from typing import Optional, List
from datetime import datetime, timedelta, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.security import get_current_user
from app.schemas.ai import (
    ChatRequest, ChatResponse,
    PolicyCreate, PolicyUpdate, PolicyResponse, PolicyDSL,
    PolicyTranslateRequest, PolicyTranslateResponse,
    InsightsListResponse, AnalyzeRequest
)
from app.services.ai import ai_service
from app.services.rule_architect import rule_architect, prompt_optimizer

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["AI"])


# ============================================================================
# Chat Endpoints
# ============================================================================

@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Send a message to the AI assistant.
    Supports conversational context and function calling.
    """
    try:
        response = await ai_service.chat_message(
            message=request.message,
            history=request.history,
            context=request.context,
            user_id=current_user.get("sub")
        )
        return response
    except Exception as e:
        logger.error(f"Chat endpoint error: {e}")
        raise HTTPException(status_code=500, detail="Failed to process chat message")


# ============================================================================
# Policy Endpoints
# ============================================================================

# In-memory storage for demo (replace with database in production)
_policies_store: dict = {}


def _init_demo_policies():
    """Initialize demo policies on first access with diverse use cases."""
    global _policies_store
    
    if _policies_store:
        logger.debug("Demo policies already initialized")
        return  # Already initialized
    
    now = datetime.now(timezone.utc)
    logger.info("Initializing demo policies...")
    
    demo_policies = [
        # ===== FINANCE / ACCOUNTS PAYABLE - LOGICAL TYPE =====
        {
            "id": "demo-policy-001",
            "name": "💰 Finance: Auto-Approve Low Value Invoices",
            "description": "Automatically approve invoices under $500 without manual review. [DEMO - Finance]",
            "natural_language": "If an invoice total is less than $500 and the vendor is in our approved vendor list, automatically approve for payment without requiring manual review",
            "policy_type": "logical",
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
            "refined_instruction": None,
            "ai_instruction": "IF amount < 500 AND vendor_status = 'approved' THEN auto_approve, add_note('Auto-approved: low-value invoice from approved vendor')",
            "entity_name": None,
            "is_active": True,
            "priority": 10,
            "tags": ["finance", "automation", "accounts-payable", "demo"],
            "created_at": now - timedelta(days=14),
            "updated_at": now - timedelta(hours=2),
            "execution_count": 156,
            "last_executed_at": now - timedelta(hours=1),
        },
        {
            "id": "demo-policy-002",
            "name": "💰 Finance: High-Value Transaction Approval",
            "description": "Require CFO approval for transactions over $50,000. [DEMO - Finance]",
            "natural_language": "Any transaction or purchase order exceeding $50,000 must be reviewed and approved by the CFO before processing",
            "policy_type": "logical",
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
            "refined_instruction": None,
            "ai_instruction": "IF amount > 50000 THEN require_approval('cfo'), flag_review, notify('finance-leadership@company.com')",
            "entity_name": None,
            "is_active": True,
            "priority": 5,
            "tags": ["finance", "compliance", "approval-workflow", "demo"],
            "created_at": now - timedelta(days=30),
            "updated_at": now - timedelta(days=5),
            "execution_count": 23,
            "last_executed_at": now - timedelta(hours=12),
        },
        
        # ===== HR / PEOPLE OPERATIONS - NATURAL LANGUAGE TYPE =====
        {
            "id": "demo-policy-003",
            "name": "👥 HR: New Employee Onboarding",
            "description": "Complex onboarding flow - uses natural language for AI interpretation. [DEMO - HR]",
            "natural_language": "When a new employee record is created, automatically assign the standard onboarding checklist, notify their manager, and schedule the Day 1 orientation meeting",
            "policy_type": "natural_language",
            "dsl": None,
            "refined_instruction": "For any NEW_HIRE employee record: (1) Assign 'standard-onboarding-v2' checklist; (2) Send notification to the employee's direct manager via {{manager_email}}; (3) Schedule 'Day 1 Orientation' meeting on their start date. Mark employee with 'onboarding-in-progress' tag until checklist is complete.",
            "ai_instruction": "For any NEW_HIRE employee record: (1) Assign 'standard-onboarding-v2' checklist; (2) Send notification to the employee's direct manager via {{manager_email}}; (3) Schedule 'Day 1 Orientation' meeting on their start date. Mark employee with 'onboarding-in-progress' tag until checklist is complete.",
            "entity_name": None,
            "is_active": True,
            "priority": 15,
            "tags": ["hr", "onboarding", "automation", "demo"],
            "created_at": now - timedelta(days=60),
            "updated_at": now - timedelta(days=10),
            "execution_count": 45,
            "last_executed_at": now - timedelta(days=2),
        },
        {
            "id": "demo-policy-004",
            "name": "👥 HR: PTO Auto-Approval",
            "description": "Auto-approve PTO requests under 3 days if employee has sufficient balance. [DEMO - HR]",
            "natural_language": "Automatically approve paid time off requests that are 3 days or less, as long as the employee has enough PTO balance and there are no blackout dates",
            "policy_type": "logical",
            "dsl": {
                "conditions": [
                    {"field": "request_type", "operator": "eq", "value": "pto"},
                    {"field": "days_requested", "operator": "lte", "value": 3},
                    {"field": "has_sufficient_balance", "operator": "eq", "value": True},
                    {"field": "is_blackout_period", "operator": "eq", "value": False}
                ],
                "actions": [
                    {"type": "auto_approve", "value": None},
                    {"type": "update_calendar", "value": "team-calendar"},
                    {"type": "notify", "value": "{{manager_email}}"},
                    {"type": "deduct_balance", "value": "{{days_requested}}"}
                ],
                "match_mode": "all",
                "stop_on_match": True
            },
            "refined_instruction": None,
            "ai_instruction": "IF request_type = 'pto' AND days_requested <= 3 AND has_sufficient_balance = true AND is_blackout_period = false THEN auto_approve, update_calendar, notify_manager, deduct_balance",
            "entity_name": None,
            "is_active": True,
            "priority": 20,
            "tags": ["hr", "pto", "leave-management", "demo"],
            "created_at": now - timedelta(days=45),
            "updated_at": now - timedelta(days=3),
            "execution_count": 89,
            "last_executed_at": now - timedelta(hours=8),
        },
        
        # ===== IT / SECURITY - NATURAL LANGUAGE TYPE =====
        {
            "id": "demo-policy-005",
            "name": "🔒 IT: Suspicious Login Alert",
            "description": "Complex security rule - uses natural language for AI interpretation. [DEMO - IT Security]",
            "natural_language": "If a user logs in from a new device or from a country they have never logged in from before, flag the session for security review and send an alert to the user's email",
            "policy_type": "natural_language",
            "dsl": None,
            "refined_instruction": "When detecting a login event: Check if the device fingerprint is new OR if the GeoIP country differs from the user's historical locations. If EITHER condition is true: (1) Flag session for security team review; (2) Send security alert email to {{user_email}}; (3) Notify security-team@company.com; (4) Tag session with 'security-review'; (5) Require additional MFA verification before allowing sensitive actions.",
            "ai_instruction": "When detecting a login event: Check if the device fingerprint is new OR if the GeoIP country differs from the user's historical locations. If EITHER condition is true: (1) Flag session for security team review; (2) Send security alert email to {{user_email}}; (3) Notify security-team@company.com; (4) Tag session with 'security-review'; (5) Require additional MFA verification before allowing sensitive actions.",
            "entity_name": None,
            "is_active": True,
            "priority": 1,
            "tags": ["it", "security", "authentication", "demo"],
            "created_at": now - timedelta(days=90),
            "updated_at": now - timedelta(days=1),
            "execution_count": 234,
            "last_executed_at": now - timedelta(minutes=30),
        },
        
        # ===== CUSTOMER SUPPORT - LOGICAL TYPE =====
        {
            "id": "demo-policy-006",
            "name": "🎧 Support: VIP Customer Escalation",
            "description": "Auto-escalate tickets from enterprise customers. [DEMO - Support]",
            "natural_language": "When a support ticket is created by an enterprise-tier customer or a customer with annual contract value over $100K, automatically escalate to Tier 2 support and set priority to high",
            "policy_type": "logical",
            "dsl": {
                "conditions": [
                    {"field": "customer_tier", "operator": "in", "value": ["enterprise", "strategic"]},
                    {"field": "ticket_type", "operator": "eq", "value": "support"}
                ],
                "actions": [
                    {"type": "set_priority", "value": "high"},
                    {"type": "assign_team", "value": "tier-2-support"},
                    {"type": "add_tag", "value": "vip-customer"},
                    {"type": "notify", "value": "customer-success@company.com"},
                    {"type": "set_sla", "value": "4-hour-response"}
                ],
                "match_mode": "all",
                "stop_on_match": False
            },
            "refined_instruction": None,
            "ai_instruction": "IF customer_tier IN ['enterprise', 'strategic'] AND ticket_type = 'support' THEN set_priority('high'), assign_team('tier-2-support'), add_tag('vip-customer'), notify, set_sla('4-hour-response')",
            "entity_name": None,
            "is_active": True,
            "priority": 8,
            "tags": ["support", "escalation", "customer-success", "demo"],
            "created_at": now - timedelta(days=20),
            "updated_at": now - timedelta(days=7),
            "execution_count": 67,
            "last_executed_at": now - timedelta(hours=3),
        },
        
        # ===== VENDOR-SPECIFIC - NATURAL LANGUAGE TYPE =====
        {
            "id": "demo-policy-007",
            "name": "📦 Procurement: Preferred Vendor Matching",
            "description": "Complex vendor routing - uses natural language for AI interpretation. [DEMO - Procurement]",
            "natural_language": "For office supplies purchases, automatically suggest our preferred vendor OfficeMax. For IT equipment, route to CDW. Apply negotiated discount rates automatically.",
            "policy_type": "natural_language",
            "dsl": None,
            "refined_instruction": "When processing purchase requests, apply the following vendor routing: (1) Category 'office-supplies' → Suggest OfficeMax with 15% negotiated discount; (2) Category 'it-equipment' → Route to CDW with 12% discount; (3) Category 'furniture' → Route to Herman Miller with 10% discount. Always apply the negotiated rate and add note indicating preferred vendor rate was applied.",
            "ai_instruction": "When processing purchase requests, apply the following vendor routing: (1) Category 'office-supplies' → Suggest OfficeMax with 15% negotiated discount; (2) Category 'it-equipment' → Route to CDW with 12% discount; (3) Category 'furniture' → Route to Herman Miller with 10% discount. Always apply the negotiated rate and add note indicating preferred vendor rate was applied.",
            "entity_name": "OfficeMax",
            "is_active": True,
            "priority": 25,
            "tags": ["procurement", "vendor-management", "cost-savings", "demo"],
            "created_at": now - timedelta(days=35),
            "updated_at": now - timedelta(days=12),
            "execution_count": 112,
            "last_executed_at": now - timedelta(hours=6),
        },
        
        # ===== COMPLIANCE - LOGICAL TYPE =====
        {
            "id": "demo-policy-008",
            "name": "⚖️ Compliance: GDPR Data Request",
            "description": "Auto-route GDPR data requests to compliance team. [DEMO - Compliance]",
            "natural_language": "When a customer submits a data deletion or data export request, automatically create a compliance ticket, set a 30-day deadline, and notify the DPO",
            "policy_type": "logical",
            "dsl": {
                "conditions": [
                    {"field": "request_type", "operator": "in", "value": ["data_deletion", "data_export", "right_to_be_forgotten"]}
                ],
                "actions": [
                    {"type": "create_ticket", "value": "compliance-gdpr"},
                    {"type": "set_deadline", "value": "30-days"},
                    {"type": "assign_team", "value": "data-protection"},
                    {"type": "notify", "value": "dpo@company.com"},
                    {"type": "add_tag", "value": "gdpr-request"}
                ],
                "match_mode": "all",
                "stop_on_match": True
            },
            "refined_instruction": None,
            "ai_instruction": "IF request_type IN ['data_deletion', 'data_export', 'right_to_be_forgotten'] THEN create_ticket('compliance-gdpr'), set_deadline('30-days'), assign_team('data-protection'), notify('dpo@company.com'), add_tag('gdpr-request')",
            "entity_name": None,
            "is_active": True,
            "priority": 3,
            "tags": ["compliance", "gdpr", "privacy", "legal", "demo"],
            "created_at": now - timedelta(days=120),
            "updated_at": now - timedelta(days=15),
            "execution_count": 28,
            "last_executed_at": now - timedelta(days=4),
        },
    ]
    
    for policy in demo_policies:
        _policies_store[policy["id"]] = policy
    
    logger.info(f"✅ Initialized {len(demo_policies)} demo policies")


# Initialize demo data on module load
try:
    _init_demo_policies()
except Exception as e:
    logger.error(f"Error during demo policy initialization: {e}")


@router.get("/policies", response_model=List[PolicyResponse])
async def list_policies(
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all AI policies for the current user/organization.
    """
    policies = list(_policies_store.values())
    
    if is_active is not None:
        policies = [p for p in policies if p["is_active"] == is_active]
    
    return [PolicyResponse(**p) for p in policies]


def _detect_policy_type(natural_language: str, dsl: Optional[PolicyDSL]) -> str:
    """
    Auto-detect whether a policy should be LOGICAL or NATURAL_LANGUAGE.
    
    LOGICAL is preferred when:
    - DSL is explicitly provided
    - The rule has clear, quantifiable conditions (amounts, counts, specific values)
    - The rule follows IF-THEN patterns with discrete conditions
    
    NATURAL_LANGUAGE is preferred when:
    - The rule involves complex contextual judgment
    - Multiple branching logic that's hard to express in conditions
    - References to external context or nuanced interpretation
    - Vendor-specific exceptions with many edge cases
    """
    if dsl:
        return "logical"
    
    # Heuristics for auto-detection
    nl_lower = natural_language.lower()
    
    # Indicators for LOGICAL type (structured rules)
    logical_indicators = [
        "if ", "when ", "greater than", "less than", "equal to",
        "more than", "fewer than", "at least", "at most",
        "$ ", "amount", "total", "count", "percentage",
        "exactly", "must be", "should be", "is equal"
    ]
    
    # Indicators for NATURAL_LANGUAGE type (AI interpretation needed)
    nl_indicators = [
        "based on context", "use judgment", "consider", "take into account",
        "depending on", "varies by", "case by case", "discretion",
        "similar to", "like", "as appropriate", "when reasonable",
        "for this vendor", "this specific", "exception for",
        "complex", "nuanced", "judgment call"
    ]
    
    logical_score = sum(1 for indicator in logical_indicators if indicator in nl_lower)
    nl_score = sum(1 for indicator in nl_indicators if indicator in nl_lower)
    
    # If clearly has numeric/conditional patterns, use logical
    if logical_score > nl_score and logical_score >= 2:
        return "logical"
    
    # If has complex/judgment indicators, use natural_language
    if nl_score > logical_score:
        return "natural_language"
    
    # Default to logical for simpler rules, natural_language for longer/complex ones
    if len(natural_language) > 200:
        return "natural_language"
    
    return "logical"


def _generate_ai_instruction(policy_type: str, dsl: Optional[dict], refined_instruction: Optional[str], natural_language: str) -> str:
    """Generate the AI instruction based on policy type."""
    if policy_type == "natural_language":
        return refined_instruction or natural_language
    
    if dsl and dsl.get("conditions"):
        # Generate a readable instruction from DSL
        conditions = dsl.get("conditions", [])
        actions = dsl.get("actions", [])
        match_mode = dsl.get("match_mode", "all")
        
        cond_strs = []
        for c in conditions:
            field = c.get("field", "?")
            op = c.get("operator", "eq")
            val = c.get("value")
            op_map = {"eq": "=", "neq": "!=", "gt": ">", "lt": "<", "gte": ">=", "lte": "<=", "in": "IN", "contains": "CONTAINS"}
            op_str = op_map.get(op, op)
            cond_strs.append(f"{field} {op_str} {val}")
        
        joiner = " AND " if match_mode == "all" else " OR "
        condition_text = joiner.join(cond_strs)
        
        action_strs = [a.get("type", "?") + (f"('{a.get('value')}')" if a.get("value") else "") for a in actions]
        action_text = ", ".join(action_strs)
        
        return f"IF {condition_text} THEN {action_text}"
    
    return natural_language


@router.post("/policies", response_model=PolicyResponse, status_code=201)
async def create_policy(
    policy: PolicyCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new AI policy.
    Automatically detects whether to use LOGICAL (DSL) or NATURAL_LANGUAGE format.
    """
    policy_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    
    # Get the original input (handles both alias and direct field)
    original_input = policy.original_input
    
    # Auto-detect policy type if not explicitly set
    detected_type = _detect_policy_type(original_input, policy.dsl)
    policy_type = policy.policy_type.value if policy.policy_type else detected_type
    
    # For LOGICAL type: translate to DSL if not provided
    dsl = None
    refined_instruction = policy.refined_instruction
    
    if policy_type == "logical":
        dsl = policy.dsl
        if not dsl and original_input:
            try:
                translation = await ai_service.translate_policy(original_input)
                dsl = translation.dsl
            except Exception as e:
                logger.warning(f"Policy translation failed, falling back to natural_language: {e}")
                policy_type = "natural_language"
                refined_instruction = original_input
    
    # For NATURAL_LANGUAGE type: use refined instruction if available
    if policy_type == "natural_language" and not refined_instruction:
        # In production, this would call AI to refine the instruction
        refined_instruction = original_input
    
    # Generate the AI instruction
    dsl_dict = dsl.model_dump() if dsl else None
    ai_instruction = _generate_ai_instruction(policy_type, dsl_dict, refined_instruction, original_input)
    
    policy_data = {
        "id": policy_id,
        "name": policy.name,
        "description": policy.description or "",
        "natural_language": original_input,
        "policy_type": policy_type,
        "dsl": dsl_dict,
        "refined_instruction": refined_instruction,
        "ai_instruction": ai_instruction,
        "entity_name": policy.entity_name,
        "is_active": policy.is_active,
        "priority": policy.priority,
        "tags": policy.tags or [],
        "created_at": now,
        "updated_at": now,
        "execution_count": 0,
        "last_executed_at": None
    }
    
    _policies_store[policy_id] = policy_data
    
    return PolicyResponse(**policy_data)


@router.get("/policies/{policy_id}", response_model=PolicyResponse)
async def get_policy(
    policy_id: str,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific policy by ID.
    """
    if policy_id not in _policies_store:
        raise HTTPException(status_code=404, detail="Policy not found")
    
    return PolicyResponse(**_policies_store[policy_id])


@router.patch("/policies/{policy_id}", response_model=PolicyResponse)
async def update_policy(
    policy_id: str,
    policy: PolicyUpdate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update an existing policy.
    """
    if policy_id not in _policies_store:
        raise HTTPException(status_code=404, detail="Policy not found")
    
    existing = _policies_store[policy_id]
    update_data = policy.model_dump(exclude_unset=True)
    
    # Handle DSL update
    if "dsl" in update_data and update_data["dsl"]:
        update_data["dsl"] = update_data["dsl"].model_dump() if hasattr(update_data["dsl"], 'model_dump') else update_data["dsl"]
    
    existing.update(update_data)
    existing["updated_at"] = datetime.now(timezone.utc)
    
    _policies_store[policy_id] = existing
    
    return PolicyResponse(**existing)


@router.delete("/policies/{policy_id}", status_code=204)
async def delete_policy(
    policy_id: str,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a policy.
    """
    if policy_id not in _policies_store:
        raise HTTPException(status_code=404, detail="Policy not found")
    
    del _policies_store[policy_id]


@router.post("/policies/translate", response_model=PolicyTranslateResponse)
async def translate_policy(
    request: PolicyTranslateRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Translate natural language policy description to structured DSL.
    """
    try:
        result = await ai_service.translate_policy(request.natural_language)
        return result
    except Exception as e:
        logger.error(f"Translation error: {e}")
        raise HTTPException(status_code=500, detail="Failed to translate policy")


@router.post("/policies/analyze")
async def analyze_policy(
    request: dict,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Analyze a new policy for conflicts and generate refined instructions.
    
    Returns:
    - conflicts: Rules that contradict the new rule
    - overrides: BASE rules that will be overridden by this INSTRUCTION
    - clarifications: Questions to make the rule more precise
    - suggested_instructions: AI-refined versions of the rule
    - refined_instruction: The best refined instruction
    """
    try:
        natural_language = request.get("natural_language", "")
        policy_type = request.get("policy_type", "BASE")
        entity_name = request.get("entity_name")
        
        # Get existing rules for comparison
        existing_rules = [
            {
                "id": pid,
                "name": p.get("name"),
                "natural_language": p.get("natural_language"),
                "policy_type": p.get("policy_type", "BASE"),
                "entity_name": p.get("entity_name"),
                "is_active": p.get("is_active", True)
            }
            for pid, p in _policies_store.items()
        ]
        
        # Analyze with Rule Architect
        analysis = await rule_architect.analyze_rule(
            new_rule={
                "natural_language": natural_language,
                "policy_type": policy_type,
                "entity_name": entity_name
            },
            existing_rules=existing_rules,
            entity_name=entity_name
        )
        
        return analysis.to_dict()
        
    except Exception as e:
        logger.error(f"Policy analysis error: {e}")
        # Return a minimal valid response on error
        refined = await prompt_optimizer.refine(request.get("natural_language", ""))
        return {
            "conflicts": [],
            "overrides": [],
            "clarifications": [],
            "suggested_instructions": [refined],
            "refined_instruction": refined,
            "is_valid": True,
            "warnings": [str(e)]
        }


# ============================================================================
# Insights Endpoints
# ============================================================================

# In-memory cache for demo insights (replace with database in production)
_insights_cache: dict = {}


def _init_demo_insights():
    """Initialize demo insights on first access."""
    if _insights_cache:
        return  # Already initialized
    
    now = datetime.now(timezone.utc)
    
    demo_insights = [
        {
            "id": "demo-insight-001",
            "type": "pattern",
            "severity": "info",
            "title": "📊 Peak Usage Pattern Detected [DEMO]",
            "description": "Most user activity occurs between 9 AM and 11 AM on weekdays, with Tuesday showing 23% higher engagement than other days.",
            "data": {"peak_hour": 10, "peak_day": "Tuesday", "avg_sessions": 156, "is_demo": True},
            "suggested_action": "Schedule maintenance outside peak hours (before 8 AM or after 6 PM)",
            "action_type": "schedule_maintenance",
            "confidence": 0.92,
            "created_at": (now - timedelta(hours=2)).isoformat(),
        },
        {
            "id": "demo-insight-002",
            "type": "anomaly",
            "severity": "warning",
            "title": "⚠️ Unusual API Activity Spike [DEMO]",
            "description": "API requests spiked 340% at 3:15 AM, significantly outside normal usage patterns. Source traced to 3 IP addresses.",
            "data": {"spike_time": "03:15", "normal_avg": 45, "spike_count": 198, "source_ips": 3, "is_demo": True},
            "suggested_action": "Investigate the source of unusual activity and verify IP addresses",
            "action_type": "investigate",
            "confidence": 0.95,
            "created_at": (now - timedelta(hours=6)).isoformat(),
        },
        {
            "id": "demo-insight-003",
            "type": "recommendation",
            "severity": "info",
            "title": "💡 Policy Optimization Opportunity [DEMO]",
            "description": "23 transactions were manually reviewed that match the 'Auto-Approve Low Value' policy criteria. Creating a complementary policy could save ~3.5 hours per week.",
            "data": {"manual_reviews": 23, "potential_savings_hours": 3.5, "matching_pattern": "amount < $50", "is_demo": True},
            "suggested_action": "Create auto-approval policy for transactions under $50",
            "action_type": "create_policy",
            "confidence": 0.88,
            "created_at": (now - timedelta(hours=12)).isoformat(),
        },
        {
            "id": "demo-insight-004",
            "type": "anomaly",
            "severity": "critical",
            "title": "🔴 Duplicate Transaction Detected [DEMO]",
            "description": "Two transactions with identical amounts ($4,750) and vendor details submitted within 2 seconds. Potential duplicate entry requiring immediate review.",
            "data": {"transaction_ids": ["TXN-2024-001234", "TXN-2024-001235"], "amount": 4750.00, "vendor": "TechSupply Inc", "is_demo": True},
            "suggested_action": "Review and void duplicate transaction to prevent overpayment",
            "action_type": "review_duplicate",
            "confidence": 0.97,
            "created_at": (now - timedelta(minutes=30)).isoformat(),
        },
        {
            "id": "demo-insight-005",
            "type": "trend",
            "severity": "info",
            "title": "📈 Monthly Processing Volume Trend [DEMO]",
            "description": "Processing volume has increased 18% month-over-month for the past 3 months. Current trajectory suggests capacity planning may be needed by Q2.",
            "data": {"month_1": 1250, "month_2": 1475, "month_3": 1740, "growth_rate": "18%", "is_demo": True},
            "suggested_action": "Review infrastructure capacity for projected growth",
            "action_type": "capacity_planning",
            "confidence": 0.85,
            "created_at": (now - timedelta(days=1)).isoformat(),
        },
    ]
    
    demo_patterns = [
        {"name": "Peak Business Hours [DEMO]", "frequency": "daily", "confidence": 0.92, "sample_size": 2500, "description": "Activity peaks between 9-11 AM and 2-4 PM on weekdays"},
        {"name": "Weekend Activity Drop [DEMO]", "frequency": "weekly", "confidence": 0.96, "sample_size": 8400, "description": "Weekend activity drops to 12% of weekday average"},
        {"name": "Month-End Surge [DEMO]", "frequency": "monthly", "confidence": 0.89, "sample_size": 15000, "description": "Last 3 days of month show 45% higher transaction volume"},
        {"name": "Vendor Preference Clustering [DEMO]", "frequency": "ongoing", "confidence": 0.78, "sample_size": 1200, "description": "Top 5 vendors account for 67% of all transactions"},
    ]
    
    demo_actions = [
        {"title": "Create policy for sub-$50 auto-approval [DEMO]", "priority": "high", "estimated_impact": "Save 3.5 hours/week", "action_type": "create_policy", "action_config": {"template": "auto_approve", "threshold": 50}},
        {"title": "Investigate 3 AM API spike [DEMO]", "priority": "high", "estimated_impact": "Security improvement", "action_type": "investigate", "action_config": {"log_type": "api_access", "time_range": "02:00-04:00"}},
        {"title": "Review duplicate transaction pair [DEMO]", "priority": "high", "estimated_impact": "Prevent $4,750 overpayment", "action_type": "review_transaction", "action_config": {"transaction_ids": ["TXN-2024-001234", "TXN-2024-001235"]}},
        {"title": "Plan infrastructure scaling [DEMO]", "priority": "medium", "estimated_impact": "Prevent future bottlenecks", "action_type": "capacity_planning", "action_config": {"timeline": "next_quarter", "projected_growth": "18%"}},
    ]
    
    _insights_cache["insights"] = demo_insights
    _insights_cache["patterns"] = demo_patterns
    _insights_cache["actions"] = demo_actions
    _insights_cache["generated_at"] = now.isoformat()
    
    logger.info(f"Initialized {len(demo_insights)} demo insights, {len(demo_patterns)} patterns, {len(demo_actions)} actions")


# Initialize demo insights on module load
_init_demo_insights()


@router.get("/insights", response_model=InsightsListResponse)
async def list_insights(
    batch_id: Optional[str] = Query(None, description="Filter by batch ID"),
    date_start: Optional[datetime] = Query(None, description="Start date for date range"),
    date_end: Optional[datetime] = Query(None, description="End date for date range"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get AI-generated insights. Returns cached demo insights on first load.
    """
    try:
        # Return cached demo insights if available
        if _insights_cache and not batch_id and not date_start and not date_end:
            return InsightsListResponse(
                insights=_insights_cache.get("insights", []),
                patterns=_insights_cache.get("patterns", []),
                actions=_insights_cache.get("actions", []),
                total_count=len(_insights_cache.get("insights", [])),
                generated_at=datetime.now(timezone.utc),
                analysis_duration_ms=0.5
            )
        
        # Otherwise generate fresh insights
        insights = await ai_service.generate_insights(
            batch_id=batch_id,
            date_range_start=date_start,
            date_range_end=date_end
        )
        return insights
    except Exception as e:
        logger.error(f"Insights error: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate insights")


@router.post("/insights/analyze", response_model=InsightsListResponse)
async def analyze_data(
    request: AnalyzeRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Trigger AI analysis on specified data.
    """
    try:
        insights = await ai_service.generate_insights(
            batch_id=request.batch_id,
            date_range_start=request.date_range_start,
            date_range_end=request.date_range_end
        )
        return insights
    except Exception as e:
        logger.error(f"Analysis error: {e}")
        raise HTTPException(status_code=500, detail="Failed to analyze data")

