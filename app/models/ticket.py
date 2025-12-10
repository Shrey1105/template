# app/models/ticket.py
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Enum
import enum

from ..core.database import Base


class TicketPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TicketStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    PENDING = "pending"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketCategory(str, enum.Enum):
    BUG = "bug"
    FEATURE = "feature"
    SUPPORT = "support"
    QUESTION = "question"
    TASK = "task"


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    status = Column(String(50), default=TicketStatus.OPEN.value, index=True)
    priority = Column(String(50), default=TicketPriority.MEDIUM.value, index=True)
    category = Column(String(50), default=TicketCategory.TASK.value, index=True)
    assignee = Column(String(100), nullable=True, index=True)
    reporter = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    due_date = Column(DateTime, nullable=True)
    tags = Column(String(500), nullable=True)  # Comma-separated tags


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    department = Column(String(100), nullable=True, index=True)
    role = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    is_active = Column(Integer, default=1)  # 1 = active, 0 = inactive
    created_at = Column(DateTime, default=datetime.utcnow)
