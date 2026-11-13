from pydantic import BaseModel, Field
from datetime import date
from enum import Enum
from typing import Optional


class PlanTier(str, Enum):
    STARTER = "Starter"
    GROWTH = "Growth"
    ENTERPRISE = "Enterprise"

class Status(str, Enum):
    ACTIVE = "Active"
    CHURNED = "Churned"

class TicketPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH ="High"
    URGENT = "Urgent"

class TicketStatus(str, Enum):
    OPEN = "Open"
    PENDING = "Pending"
    RESOLVED = "Resolved"
    CLOSED ="Closed"



class SubscriptionRecord(BaseModel):
    account_id: str = Field(..., description="Unique account identifier")
    account_name: str = Field(..., description="Human readable company name")
    plan_tier: PlanTier = Field(..., description='Subscription plan tier')
    signup_date: date = Field(..., description='Date of account creation')
    billing_month: date = Field(..., description="Month of transaction")
    mrr_usd: float = Field(..., ge=0, description="Monthly Recurring Revenue in USD")
    contracted_seats: int = Field(..., ge=1, description="A customer must have at least 1 seat")
    failed_payment_count: int = Field(default=0, ge=0, description="Failed payment retries")
    status: Status = Field(..., description="Check account status")

class ProductEventRecord(BaseModel):
    account_id: str = Field(..., description="Account identification")
    event_date: date = Field(..., description="Date usage occured")
    active_users: int = Field(..., ge=0, description="Unique Users logged in that day")
    login_count: int = Field(..., ge=0, description="Total session logins that day")
    feature_clicks: int =Field(..., ge=0, description="Depth of feature engagement")

class SupportTicketRecord(BaseModel):
    ticket_id: str = Field(..., description="Support Ticket ID")
    account_id: str = Field(..., description="Account unique identifier")
    created_date: date = Field(..., description="Date of ticket creation")
    priority: TicketPriority = Field(..., description="Ticket Priority")
    resolution_hours: Optional[float] = Field(default=None, ge=0, description="Hours to resolve, Null if open")
    status: TicketStatus = Field(..., description="Current status of the ticket")