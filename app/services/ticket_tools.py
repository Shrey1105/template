# app/services/ticket_tools.py
"""
Tool definitions and handlers for Gemini Live API function calling.

This module defines the available tools (functions) that the Gemini Live API
can call to interact with the database and perform actions.
"""

import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from ..models.ticket import Ticket, Employee

log = logging.getLogger(__name__)


# Tool definitions for Gemini Live API
TOOL_DEFINITIONS = [
    {
        "function_declarations": [
            {
                "name": "get_all_tickets",
                "description": "Get a list of all tickets in the system. Can optionally filter by status, priority, or assignee.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "status": {
                            "type": "string",
                            "description": "Filter by ticket status: open, in_progress, pending, resolved, closed",
                            "enum": ["open", "in_progress", "pending", "resolved", "closed"]
                        },
                        "priority": {
                            "type": "string",
                            "description": "Filter by priority: low, medium, high, urgent",
                            "enum": ["low", "medium", "high", "urgent"]
                        },
                        "assignee": {
                            "type": "string",
                            "description": "Filter by assignee name"
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of tickets to return (default 10)"
                        }
                    }
                }
            },
            {
                "name": "get_ticket_by_id",
                "description": "Get detailed information about a specific ticket by its ID",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ticket_id": {
                            "type": "integer",
                            "description": "The unique ID of the ticket"
                        }
                    },
                    "required": ["ticket_id"]
                }
            },
            {
                "name": "create_ticket",
                "description": "Create a new ticket in the system",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {
                            "type": "string",
                            "description": "Title of the ticket"
                        },
                        "description": {
                            "type": "string",
                            "description": "Detailed description of the ticket"
                        },
                        "priority": {
                            "type": "string",
                            "description": "Priority level: low, medium, high, urgent",
                            "enum": ["low", "medium", "high", "urgent"]
                        },
                        "category": {
                            "type": "string",
                            "description": "Category: bug, feature, support, question, task",
                            "enum": ["bug", "feature", "support", "question", "task"]
                        },
                        "assignee": {
                            "type": "string",
                            "description": "Name of the person to assign the ticket to"
                        }
                    },
                    "required": ["title"]
                }
            },
            {
                "name": "update_ticket_status",
                "description": "Update the status of an existing ticket",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ticket_id": {
                            "type": "integer",
                            "description": "The unique ID of the ticket to update"
                        },
                        "status": {
                            "type": "string",
                            "description": "New status: open, in_progress, pending, resolved, closed",
                            "enum": ["open", "in_progress", "pending", "resolved", "closed"]
                        }
                    },
                    "required": ["ticket_id", "status"]
                }
            },
            {
                "name": "get_employees",
                "description": "Get a list of all employees. Can filter by department.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "department": {
                            "type": "string",
                            "description": "Filter by department name"
                        }
                    }
                }
            },
            {
                "name": "search_tickets",
                "description": "Search for tickets by keyword in title or description",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "keyword": {
                            "type": "string",
                            "description": "Keyword to search for"
                        }
                    },
                    "required": ["keyword"]
                }
            },
            {
                "name": "get_ticket_summary",
                "description": "Get a summary of tickets grouped by status and priority",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "assign_ticket",
                "description": "Assign or reassign a ticket to an employee",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ticket_id": {
                            "type": "integer",
                            "description": "The unique ID of the ticket"
                        },
                        "assignee": {
                            "type": "string",
                            "description": "Name of the employee to assign the ticket to"
                        }
                    },
                    "required": ["ticket_id", "assignee"]
                }
            }
        ]
    }
]


def ticket_to_dict(ticket: Ticket) -> Dict[str, Any]:
    """Convert a Ticket model to a dictionary."""
    return {
        "id": ticket.id,
        "title": ticket.title,
        "description": ticket.description,
        "status": ticket.status,
        "priority": ticket.priority,
        "category": ticket.category,
        "assignee": ticket.assignee,
        "reporter": ticket.reporter,
        "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
        "updated_at": ticket.updated_at.isoformat() if ticket.updated_at else None,
        "due_date": ticket.due_date.isoformat() if ticket.due_date else None,
        "tags": ticket.tags,
    }


def employee_to_dict(employee: Employee) -> Dict[str, Any]:
    """Convert an Employee model to a dictionary."""
    return {
        "id": employee.id,
        "name": employee.name,
        "email": employee.email,
        "department": employee.department,
        "role": employee.role,
        "phone": employee.phone,
        "is_active": employee.is_active == 1,
    }


class ToolHandler:
    """Handles tool calls from Gemini Live API."""

    def __init__(self, db: Session):
        self.db = db

    def handle_tool_call(self, function_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a tool call and return the result.

        Args:
            function_name: Name of the function to call
            args: Arguments for the function

        Returns:
            Result dictionary to send back to Gemini
        """
        log.info(f"Handling tool call: {function_name} with args: {args}")

        try:
            handler = getattr(self, f"_handle_{function_name}", None)
            if handler:
                result = handler(args)
                log.info(f"Tool call {function_name} succeeded")
                return {"result": result, "success": True}
            else:
                log.warning(f"Unknown function: {function_name}")
                return {"error": f"Unknown function: {function_name}", "success": False}
        except Exception as e:
            log.error(f"Tool call {function_name} failed: {e}")
            return {"error": str(e), "success": False}

    def _handle_get_all_tickets(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get all tickets with optional filters."""
        query = self.db.query(Ticket)

        if args.get("status"):
            query = query.filter(Ticket.status == args["status"])
        if args.get("priority"):
            query = query.filter(Ticket.priority == args["priority"])
        if args.get("assignee"):
            query = query.filter(Ticket.assignee.ilike(f"%{args['assignee']}%"))

        limit = args.get("limit", 10)
        tickets = query.order_by(Ticket.created_at.desc()).limit(limit).all()

        return {
            "tickets": [ticket_to_dict(t) for t in tickets],
            "count": len(tickets),
        }

    def _handle_get_ticket_by_id(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get a specific ticket by ID."""
        ticket_id = args.get("ticket_id")
        ticket = self.db.query(Ticket).filter(Ticket.id == ticket_id).first()

        if not ticket:
            return {"error": f"Ticket with ID {ticket_id} not found"}

        return {"ticket": ticket_to_dict(ticket)}

    def _handle_create_ticket(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new ticket."""
        ticket = Ticket(
            title=args.get("title"),
            description=args.get("description"),
            priority=args.get("priority", "medium"),
            category=args.get("category", "task"),
            assignee=args.get("assignee"),
            status="open",
            reporter="Voice Assistant",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        self.db.add(ticket)
        self.db.commit()
        self.db.refresh(ticket)

        return {
            "message": f"Ticket created successfully with ID {ticket.id}",
            "ticket": ticket_to_dict(ticket),
        }

    def _handle_update_ticket_status(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Update a ticket's status."""
        ticket_id = args.get("ticket_id")
        new_status = args.get("status")

        ticket = self.db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            return {"error": f"Ticket with ID {ticket_id} not found"}

        old_status = ticket.status
        ticket.status = new_status
        ticket.updated_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(ticket)

        return {
            "message": f"Ticket {ticket_id} status updated from '{old_status}' to '{new_status}'",
            "ticket": ticket_to_dict(ticket),
        }

    def _handle_get_employees(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get all employees with optional department filter."""
        query = self.db.query(Employee).filter(Employee.is_active == 1)

        if args.get("department"):
            query = query.filter(Employee.department.ilike(f"%{args['department']}%"))

        employees = query.all()

        return {
            "employees": [employee_to_dict(e) for e in employees],
            "count": len(employees),
        }

    def _handle_search_tickets(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Search tickets by keyword."""
        keyword = args.get("keyword", "")

        tickets = (
            self.db.query(Ticket)
            .filter(
                (Ticket.title.ilike(f"%{keyword}%"))
                | (Ticket.description.ilike(f"%{keyword}%"))
                | (Ticket.tags.ilike(f"%{keyword}%"))
            )
            .order_by(Ticket.created_at.desc())
            .limit(10)
            .all()
        )

        return {
            "tickets": [ticket_to_dict(t) for t in tickets],
            "count": len(tickets),
            "search_term": keyword,
        }

    def _handle_get_ticket_summary(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get a summary of all tickets."""
        all_tickets = self.db.query(Ticket).all()

        # Group by status
        by_status = {}
        for ticket in all_tickets:
            status = ticket.status or "unknown"
            by_status[status] = by_status.get(status, 0) + 1

        # Group by priority
        by_priority = {}
        for ticket in all_tickets:
            priority = ticket.priority or "unknown"
            by_priority[priority] = by_priority.get(priority, 0) + 1

        # Get urgent/high priority open tickets
        urgent_open = [
            ticket_to_dict(t)
            for t in all_tickets
            if t.status in ["open", "in_progress"]
            and t.priority in ["urgent", "high"]
        ]

        return {
            "total_tickets": len(all_tickets),
            "by_status": by_status,
            "by_priority": by_priority,
            "urgent_open_tickets": urgent_open,
        }

    def _handle_assign_ticket(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Assign a ticket to an employee."""
        ticket_id = args.get("ticket_id")
        assignee = args.get("assignee")

        ticket = self.db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if not ticket:
            return {"error": f"Ticket with ID {ticket_id} not found"}

        # Verify employee exists
        employee = (
            self.db.query(Employee)
            .filter(Employee.name.ilike(f"%{assignee}%"))
            .first()
        )
        if not employee:
            return {"error": f"Employee '{assignee}' not found"}

        old_assignee = ticket.assignee
        ticket.assignee = employee.name
        ticket.updated_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(ticket)

        return {
            "message": f"Ticket {ticket_id} reassigned from '{old_assignee}' to '{employee.name}'",
            "ticket": ticket_to_dict(ticket),
        }
