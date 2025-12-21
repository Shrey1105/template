"""
Policy Service - AI policy translation and management

Handles natural language to DSL translation for policies.
"""

import json
import logging
from typing import Optional

from app.schemas.ai import PolicyDSL, PolicyCondition, PolicyAction, PolicyTranslateResponse
from .gemini import GeminiService

logger = logging.getLogger(__name__)


class PolicyService(GeminiService):
    """
    Service for AI policy translation.
    Converts natural language policies to structured DSL.
    """
    
    async def translate(self, natural_language: str) -> PolicyTranslateResponse:
        """Translate natural language policy to structured DSL."""
        try:
            if self.client:
                dsl = await self._gemini_translate(natural_language)
            else:
                dsl = self._mock_translate(natural_language)
            
            return PolicyTranslateResponse(
                dsl=dsl,
                confidence=0.92 if self.client else 0.75,
                explanation="Policy translated based on the natural language description."
            )
            
        except Exception as e:
            logger.error(f"Policy translation error: {e}")
            return PolicyTranslateResponse(
                dsl=self._mock_translate(natural_language),
                confidence=0.5,
                explanation="Translation completed with reduced confidence.",
                warnings=["Some conditions may need manual review."]
            )
    
    async def _gemini_translate(self, natural_language: str) -> PolicyDSL:
        """Use Gemini to translate natural language to policy DSL."""
        prompt = f"""Convert this business rule into a JSON policy:

**Rule:** "{natural_language}"

**Schema:**
- conditions: array of {{field, operator, value}}
- actions: array of {{type, value}}

**Available fields:** amount, amount_delta, status, type, category, user_role, score, count
**Available operators:** eq, neq, gt, lt, gte, lte, contains, between, in
**Available actions:** auto_approve, auto_reject, flag_review, notify, add_note, set_status, add_tag

**Example Output:**
{{
    "conditions": [
        {{"field": "amount", "operator": "lte", "value": 100}}
    ],
    "actions": [
        {{"type": "auto_approve", "value": null}},
        {{"type": "add_note", "value": "Auto-approved by policy"}}
    ],
    "match_mode": "all",
    "stop_on_match": true
}}

Return ONLY valid JSON, no explanation."""

        try:
            from google.genai import types
            
            contents = [types.Content(
                role="user",
                parts=[types.Part.from_text(text=prompt)]
            )]
            
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=self._get_json_config()
            )
            
            data = json.loads(response.text.strip())
            return PolicyDSL(**data)
            
        except Exception as e:
            logger.error(f"Gemini translation error: {e}")
            return self._mock_translate(natural_language)
    
    def _mock_translate(self, text: str) -> PolicyDSL:
        """Mock policy translation for development/demo."""
        import re
        text_lower = text.lower()
        
        conditions = []
        actions = []
        
        # Parse amount conditions
        if "amount" in text_lower:
            numbers = re.findall(r'\$?(\d+(?:\.\d+)?)', text)
            if numbers:
                value = float(numbers[0])
                
                if "less than" in text_lower or "<" in text_lower:
                    conditions.append(PolicyCondition(field="amount", operator="lt", value=value))
                elif "greater than" in text_lower or ">" in text_lower or "more than" in text_lower:
                    conditions.append(PolicyCondition(field="amount", operator="gt", value=value))
                elif "at least" in text_lower or ">=" in text_lower:
                    conditions.append(PolicyCondition(field="amount", operator="gte", value=value))
                elif "at most" in text_lower or "<=" in text_lower:
                    conditions.append(PolicyCondition(field="amount", operator="lte", value=value))
                else:
                    conditions.append(PolicyCondition(field="amount", operator="lte", value=value))
        
        # Parse status conditions
        if "status" in text_lower:
            if "pending" in text_lower:
                conditions.append(PolicyCondition(field="status", operator="eq", value="pending"))
            elif "approved" in text_lower:
                conditions.append(PolicyCondition(field="status", operator="eq", value="approved"))
        
        # Parse actions
        if "auto-approve" in text_lower or "auto approve" in text_lower or "automatically approve" in text_lower:
            actions.append(PolicyAction(type="auto_approve", value=None))
        if "reject" in text_lower:
            actions.append(PolicyAction(type="auto_reject", value=None))
        if "review" in text_lower or "flag" in text_lower:
            actions.append(PolicyAction(type="flag_review", value="Flagged for manual review"))
        if "notify" in text_lower or "alert" in text_lower:
            actions.append(PolicyAction(type="notify", value="Policy condition matched"))
        
        # Defaults
        if not conditions:
            conditions.append(PolicyCondition(field="status", operator="eq", value="pending"))
        if not actions:
            actions.append(PolicyAction(type="flag_review", value="Review required"))
        
        return PolicyDSL(
            conditions=conditions,
            actions=actions,
            match_mode="all",
            stop_on_match=True
        )


# Singleton instance
policy_service = PolicyService()

