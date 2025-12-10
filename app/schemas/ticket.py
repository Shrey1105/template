# app/schemas/ticket.py
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel
from enum import Enum


class TicketPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    PENDING = "pending"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketCategory(str, Enum):
    BUG = "bug"
    FEATURE = "feature"
    SUPPORT = "support"
    QUESTION = "question"
    TASK = "task"


# Ticket schemas
class TicketBase(BaseModel):
    title: str
    description: Optional[str] = None
    priority: Optional[TicketPriority] = TicketPriority.MEDIUM
    category: Optional[TicketCategory] = TicketCategory.TASK
    assignee: Optional[str] = None
    due_date: Optional[datetime] = None
    tags: Optional[str] = None


class TicketCreate(TicketBase):
    reporter: Optional[str] = None


class TicketUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None
    category: Optional[TicketCategory] = None
    assignee: Optional[str] = None
    due_date: Optional[datetime] = None
    tags: Optional[str] = None


class Ticket(TicketBase):
    id: int
    status: TicketStatus
    reporter: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TicketList(BaseModel):
    tickets: List[Ticket]
    total: int


# Employee schemas
class EmployeeBase(BaseModel):
    name: str
    email: str
    department: Optional[str] = None
    role: Optional[str] = None
    phone: Optional[str] = None


class EmployeeCreate(EmployeeBase):
    pass


class Employee(EmployeeBase):
    id: int
    is_active: int
    created_at: datetime

    class Config:
        from_attributes = True


class EmployeeList(BaseModel):
    employees: List[Employee]
    total: int
