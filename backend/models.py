from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class Role(str, Enum):
    DIRECTOR = "director"
    MANAGER = "manager"
    AGENT = "agent"
    CLIENT = "client"


class ProgramStatus(str, Enum):
    PLANNED = "planned"
    CANCELED = "canceled"
    REPLACED = "replaced"


class RequestStatus(str, Enum):
    NEW = "new"
    AG_APPROVED = "ag_approved"
    MAN_APPROVED = "man_approved"
    INVOICED = "invoiced"
    CANCELED = "canceled"


@dataclass
class UserEntity:
    id: int
    username: str
    password: str
    full_name: str
    role: Role
    phone: str = ""
    contact_person: str = ""

    def check_password(self, input_password: str) -> bool:
        return self.password == input_password

    def get_display_name(self) -> str:
        from backend.config import ROLE_MAP
        return f"{self.full_name} ({ROLE_MAP.get(self.role.value, self.role.value)})"


@dataclass
class CompanyEntity:
    id: int
    user_id: int
    company_name: str
    bank_details: str
    phone: str = ""
    contact_person: str = ""

    def validate_bank_details(self) -> bool:
        return bool(self.bank_details.strip())


@dataclass
class ProgramEntity:
    id: int
    title: str
    air_date: str
    air_time: str
    dur_minutes: int
    rating: float
    status: ProgramStatus

    def is_available(self) -> bool:
        return self.status != ProgramStatus.CANCELED


@dataclass
class ProgramPriceEntity:
    id: int
    prog_id: int
    price_per_min: float
    note: str
    updated_at: str

    def calculate_cost(self, duration_min: float) -> float:
        return self.price_per_min * duration_min


@dataclass
class AgentRateEntity:
    id: int
    agent_id: int
    comm_percent: float

    def calculate_commission(self, total_sales: float) -> float:
        return total_sales * self.comm_percent / 100.0


@dataclass
class RequestEntity:
    id: int
    company_id: int
    prog_id: int
    ad_dur: int
    req_date: str
    air_date: str
    status: RequestStatus
    assigned_agent: Optional[int]
    ag_approved: int
    man_approved: int
    total_cost: float
    notes: str = ""

    def calculate_total_cost(self, price_per_min: float) -> float:
        return (self.ad_dur / 60.0) * price_per_min

    def approve_by_agent(self, agent_id: int):
        self.assigned_agent = agent_id
        self.ag_approved = 1
        self.status = RequestStatus.AG_APPROVED

    def approve_by_manager(self, amount: float):
        self.man_approved = 1
        self.total_cost = amount
        self.status = RequestStatus.MAN_APPROVED


@dataclass
class InvoiceEntity:
    id: int
    req_id: int
    manager_id: int
    amount: float
    created_at: str
    due_date: str
    paid: int
    paid_at: Optional[str]

    def calculate_amount(self) -> float:
        return self.amount

    def mark_as_paid(self):
        self.paid = 1
        self.paid_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")