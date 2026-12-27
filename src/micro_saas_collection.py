"""
Copyright © Devin B. Royal. All Rights Reserved.

J1K-WMS-012 — White-Label Micro-SaaS Collection
Core Engine: 10 independently functional micro-SaaS applications.

Apps:
  1. Appointment Booking System
  2. Uptime Monitoring Dashboard
  3. Document Approval Workflow
  4. Client Portal
  5. Subscription Tracker
  6. Inventory Management
  7. Customer Feedback Collector
  8. Compliance Reminder System
  9. Expense Tracker
  10. License Management System

Each app operates offline-first with SQLite-backed in-memory store.
White-label: all app names, colors, and logos are configurable per tenant.
"""

from __future__ import annotations

import hashlib
import secrets
import time
from dataclasses import dataclass, field, asdict
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


# ===========================================================================
# Shared micro-SaaS base
# ===========================================================================

def _new_id(prefix: str = "") -> str:
    return f"{prefix}{secrets.token_hex(8)}"


@dataclass
class WhiteLabelConfig:
    app_id: str
    app_name: str
    primary_color: str = "#3b82d4"
    logo_text: str = ""
    support_email: str = ""
    custom_domain: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ===========================================================================
# APP 1 — Appointment Booking System
# ===========================================================================

class AppointmentStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


@dataclass
class TimeSlot:
    slot_id: str
    service: str
    start_ts: int         # unix timestamp
    duration_minutes: int = 60
    is_available: bool = True
    provider_name: str = ""


@dataclass
class Appointment:
    appointment_id: str
    slot_id: str
    client_name: str
    client_email: str
    service: str
    start_ts: int
    status: str = AppointmentStatus.PENDING
    notes: str = ""
    created_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class AppointmentBookingApp:
    """Micro-SaaS App 1: Appointment Booking System."""

    def __init__(self, config: Optional[WhiteLabelConfig] = None) -> None:
        self.config = config or WhiteLabelConfig("app1", "Booking")
        self._slots: Dict[str, TimeSlot] = {}
        self._appointments: Dict[str, Appointment] = {}

    def add_slot(self, service: str, start_ts: int, duration: int = 60, provider: str = "") -> TimeSlot:
        slot = TimeSlot(
            slot_id=_new_id("slot_"),
            service=service,
            start_ts=start_ts,
            duration_minutes=duration,
            provider_name=provider,
        )
        self._slots[slot.slot_id] = slot
        return slot

    def available_slots(self, service: Optional[str] = None) -> List[TimeSlot]:
        return [
            s for s in self._slots.values()
            if s.is_available and (service is None or s.service == service)
        ]

    def book(self, slot_id: str, client_name: str, client_email: str, notes: str = "") -> Appointment:
        slot = self._slots.get(slot_id)
        if not slot:
            raise ValueError(f"Slot not found: {slot_id}")
        if not slot.is_available:
            raise ValueError(f"Slot not available: {slot_id}")
        appt = Appointment(
            appointment_id=_new_id("appt_"),
            slot_id=slot_id,
            client_name=client_name,
            client_email=client_email,
            service=slot.service,
            start_ts=slot.start_ts,
            notes=notes,
        )
        slot.is_available = False
        self._appointments[appt.appointment_id] = appt
        return appt

    def confirm(self, appointment_id: str) -> Appointment:
        appt = self._appointments.get(appointment_id)
        if not appt:
            raise ValueError(f"Appointment not found: {appointment_id}")
        appt.status = AppointmentStatus.CONFIRMED
        return appt

    def cancel(self, appointment_id: str) -> Appointment:
        appt = self._appointments.get(appointment_id)
        if not appt:
            raise ValueError(f"Appointment not found: {appointment_id}")
        appt.status = AppointmentStatus.CANCELLED
        slot = self._slots.get(appt.slot_id)
        if slot:
            slot.is_available = True
        return appt

    def list_appointments(self) -> List[Appointment]:
        return list(self._appointments.values())


# ===========================================================================
# APP 2 — Uptime Monitoring Dashboard
# ===========================================================================

class CheckStatus(str, Enum):
    UP = "up"
    DOWN = "down"
    UNKNOWN = "unknown"


@dataclass
class Monitor:
    monitor_id: str
    name: str
    url: str
    interval_seconds: int = 300
    is_active: bool = True
    created_at: int = field(default_factory=lambda: int(time.time()))


@dataclass
class CheckResult:
    result_id: str
    monitor_id: str
    status: str
    response_ms: Optional[int]
    status_code: Optional[int]
    checked_at: int = field(default_factory=lambda: int(time.time()))
    error: Optional[str] = None


class UptimeMonitorApp:
    """Micro-SaaS App 2: Uptime Monitoring Dashboard."""

    def __init__(self, config: Optional[WhiteLabelConfig] = None) -> None:
        self.config = config or WhiteLabelConfig("app2", "Uptime Monitor")
        self._monitors: Dict[str, Monitor] = {}
        self._results: List[CheckResult] = []

    def add_monitor(self, name: str, url: str, interval: int = 300) -> Monitor:
        m = Monitor(monitor_id=_new_id("mon_"), name=name, url=url, interval_seconds=interval)
        self._monitors[m.monitor_id] = m
        return m

    def record_check(self, monitor_id: str, status: str, response_ms: Optional[int] = None,
                     status_code: Optional[int] = None, error: Optional[str] = None) -> CheckResult:
        result = CheckResult(
            result_id=_new_id("chk_"),
            monitor_id=monitor_id,
            status=status,
            response_ms=response_ms,
            status_code=status_code,
            error=error,
        )
        self._results.append(result)
        return result

    def uptime_percentage(self, monitor_id: str, last_n: int = 100) -> float:
        results = [r for r in self._results if r.monitor_id == monitor_id][-last_n:]
        if not results:
            return 100.0
        up_count = sum(1 for r in results if r.status == CheckStatus.UP)
        return round(up_count / len(results) * 100, 2)

    def current_status(self, monitor_id: str) -> str:
        results = [r for r in self._results if r.monitor_id == monitor_id]
        if not results:
            return CheckStatus.UNKNOWN
        return results[-1].status

    def dashboard_summary(self) -> Dict[str, Any]:
        total = len(self._monitors)
        up = sum(1 for m in self._monitors.values() if self.current_status(m.monitor_id) == CheckStatus.UP)
        return {"total": total, "up": up, "down": total - up}


# ===========================================================================
# APP 3 — Document Approval Workflow
# ===========================================================================

class DocStatus(str, Enum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    ARCHIVED = "archived"


@dataclass
class Document:
    doc_id: str
    title: str
    content: str
    author_id: str
    status: str = DocStatus.DRAFT
    reviewers: List[str] = field(default_factory=list)
    approvals: List[Dict[str, Any]] = field(default_factory=list)
    rejection_reason: Optional[str] = None
    created_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DocumentApprovalApp:
    """Micro-SaaS App 3: Document Approval Workflow."""

    def __init__(self, config: Optional[WhiteLabelConfig] = None) -> None:
        self.config = config or WhiteLabelConfig("app3", "Doc Approval")
        self._docs: Dict[str, Document] = {}

    def create_document(self, title: str, content: str, author_id: str) -> Document:
        doc = Document(doc_id=_new_id("doc_"), title=title, content=content, author_id=author_id)
        self._docs[doc.doc_id] = doc
        return doc

    def submit_for_review(self, doc_id: str, reviewers: List[str]) -> Document:
        doc = self._docs.get(doc_id)
        if not doc:
            raise ValueError(f"Document not found: {doc_id}")
        doc.status = DocStatus.PENDING_REVIEW
        doc.reviewers = reviewers
        return doc

    def approve(self, doc_id: str, reviewer_id: str, comment: str = "") -> Document:
        doc = self._docs.get(doc_id)
        if not doc:
            raise ValueError(f"Document not found: {doc_id}")
        doc.approvals.append({"reviewer": reviewer_id, "comment": comment, "ts": int(time.time())})
        if len(doc.approvals) >= len(doc.reviewers):
            doc.status = DocStatus.APPROVED
        return doc

    def reject(self, doc_id: str, reviewer_id: str, reason: str) -> Document:
        doc = self._docs.get(doc_id)
        if not doc:
            raise ValueError(f"Document not found: {doc_id}")
        doc.status = DocStatus.REJECTED
        doc.rejection_reason = reason
        return doc

    def list_documents(self, status: Optional[str] = None) -> List[Document]:
        return [d for d in self._docs.values() if status is None or d.status == status]


# ===========================================================================
# APP 4 — Client Portal
# ===========================================================================

@dataclass
class PortalClient:
    portal_client_id: str
    name: str
    email: str
    access_token: str
    projects: List[str] = field(default_factory=list)
    messages: List[Dict[str, Any]] = field(default_factory=list)
    files: List[Dict[str, Any]] = field(default_factory=list)
    created_at: int = field(default_factory=lambda: int(time.time()))


class ClientPortalApp:
    """Micro-SaaS App 4: Client Portal."""

    def __init__(self, config: Optional[WhiteLabelConfig] = None) -> None:
        self.config = config or WhiteLabelConfig("app4", "Client Portal")
        self._clients: Dict[str, PortalClient] = {}

    def create_client_access(self, name: str, email: str) -> PortalClient:
        token = secrets.token_urlsafe(32)
        client = PortalClient(
            portal_client_id=_new_id("pcl_"),
            name=name,
            email=email,
            access_token=token,
        )
        self._clients[client.portal_client_id] = client
        return client

    def authenticate(self, token: str) -> Optional[PortalClient]:
        for c in self._clients.values():
            if c.access_token == token:
                return c
        return None

    def add_message(self, portal_client_id: str, sender: str, body: str) -> Dict[str, Any]:
        client = self._clients.get(portal_client_id)
        if not client:
            raise ValueError(f"Portal client not found: {portal_client_id}")
        msg = {"message_id": _new_id("msg_"), "sender": sender, "body": body, "ts": int(time.time())}
        client.messages.append(msg)
        return msg

    def upload_file(self, portal_client_id: str, filename: str, size_bytes: int) -> Dict[str, Any]:
        client = self._clients.get(portal_client_id)
        if not client:
            raise ValueError(f"Portal client not found: {portal_client_id}")
        file_meta = {"file_id": _new_id("file_"), "filename": filename, "size_bytes": size_bytes, "ts": int(time.time())}
        client.files.append(file_meta)
        return file_meta

    def get_client(self, portal_client_id: str) -> Optional[PortalClient]:
        return self._clients.get(portal_client_id)


# ===========================================================================
# APP 5 — Subscription Tracker
# ===========================================================================

@dataclass
class Subscription:
    subscription_id: str
    name: str
    vendor: str
    amount: str         # Decimal string
    billing_period: str  # monthly | annual | quarterly
    next_renewal: int   # unix timestamp
    category: str = "general"
    notes: str = ""
    is_active: bool = True
    created_at: int = field(default_factory=lambda: int(time.time()))

    def amount_decimal(self) -> Decimal:
        return Decimal(self.amount)

    def monthly_cost(self) -> Decimal:
        amt = self.amount_decimal()
        if self.billing_period == "annual":
            return (amt / 12).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if self.billing_period == "quarterly":
            return (amt / 3).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return amt.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class SubscriptionTrackerApp:
    """Micro-SaaS App 5: Subscription Tracker."""

    def __init__(self, config: Optional[WhiteLabelConfig] = None) -> None:
        self.config = config or WhiteLabelConfig("app5", "Subscription Tracker")
        self._subscriptions: Dict[str, Subscription] = {}

    def add_subscription(self, name: str, vendor: str, amount: str,
                          billing_period: str, next_renewal: int, category: str = "general") -> Subscription:
        sub = Subscription(
            subscription_id=_new_id("sub_"),
            name=name, vendor=vendor, amount=amount,
            billing_period=billing_period, next_renewal=next_renewal, category=category,
        )
        self._subscriptions[sub.subscription_id] = sub
        return sub

    def total_monthly_spend(self) -> Decimal:
        return sum(
            (s.monthly_cost() for s in self._subscriptions.values() if s.is_active),
            Decimal("0.00")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def upcoming_renewals(self, within_days: int = 30) -> List[Subscription]:
        cutoff = int(time.time()) + within_days * 86400
        return [s for s in self._subscriptions.values() if s.is_active and s.next_renewal <= cutoff]

    def cancel_subscription(self, subscription_id: str) -> Subscription:
        sub = self._subscriptions.get(subscription_id)
        if not sub:
            raise ValueError(f"Subscription not found: {subscription_id}")
        sub.is_active = False
        return sub

    def list_subscriptions(self, active_only: bool = True) -> List[Subscription]:
        return [s for s in self._subscriptions.values() if not active_only or s.is_active]


# ===========================================================================
# APP 6 — Inventory Management
# ===========================================================================

@dataclass
class InventoryItem:
    item_id: str
    name: str
    sku: str
    quantity: int
    unit_cost: str    # Decimal string
    reorder_point: int = 0
    location: str = ""
    category: str = "general"
    created_at: int = field(default_factory=lambda: int(time.time()))

    def total_value(self) -> Decimal:
        return (Decimal(self.unit_cost) * self.quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def needs_reorder(self) -> bool:
        return self.quantity <= self.reorder_point

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class InventoryApp:
    """Micro-SaaS App 6: Inventory Management."""

    def __init__(self, config: Optional[WhiteLabelConfig] = None) -> None:
        self.config = config or WhiteLabelConfig("app6", "Inventory")
        self._items: Dict[str, InventoryItem] = {}

    def add_item(self, name: str, sku: str, quantity: int, unit_cost: str,
                  reorder_point: int = 0, category: str = "general") -> InventoryItem:
        if any(i.sku == sku for i in self._items.values()):
            raise ValueError(f"SKU already exists: {sku}")
        item = InventoryItem(
            item_id=_new_id("item_"), name=name, sku=sku, quantity=quantity,
            unit_cost=unit_cost, reorder_point=reorder_point, category=category,
        )
        self._items[item.item_id] = item
        return item

    def adjust_quantity(self, item_id: str, delta: int) -> InventoryItem:
        item = self._items.get(item_id)
        if not item:
            raise ValueError(f"Item not found: {item_id}")
        new_qty = item.quantity + delta
        if new_qty < 0:
            raise ValueError(f"Insufficient quantity: {item.quantity}")
        item.quantity = new_qty
        return item

    def total_inventory_value(self) -> Decimal:
        return sum((i.total_value() for i in self._items.values()), Decimal("0.00")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    def low_stock_alerts(self) -> List[InventoryItem]:
        return [i for i in self._items.values() if i.needs_reorder()]

    def list_items(self) -> List[InventoryItem]:
        return list(self._items.values())


# ===========================================================================
# APP 7 — Customer Feedback Collector
# ===========================================================================

@dataclass
class FeedbackEntry:
    feedback_id: str
    source: str            # survey | email | widget
    rating: Optional[int]  # 1–5 scale
    message: str
    tags: List[str] = field(default_factory=list)
    respondent_email: Optional[str] = None
    created_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class CustomerFeedbackApp:
    """Micro-SaaS App 7: Customer Feedback Collector."""

    def __init__(self, config: Optional[WhiteLabelConfig] = None) -> None:
        self.config = config or WhiteLabelConfig("app7", "Feedback")
        self._entries: List[FeedbackEntry] = []

    def submit(self, message: str, source: str = "widget",
               rating: Optional[int] = None, tags: Optional[List[str]] = None,
               respondent_email: Optional[str] = None) -> FeedbackEntry:
        if rating is not None and not (1 <= rating <= 5):
            raise ValueError("Rating must be 1–5")
        entry = FeedbackEntry(
            feedback_id=_new_id("fb_"),
            source=source,
            rating=rating,
            message=message,
            tags=tags or [],
            respondent_email=respondent_email,
        )
        self._entries.append(entry)
        return entry

    def average_rating(self) -> Optional[float]:
        ratings = [e.rating for e in self._entries if e.rating is not None]
        if not ratings:
            return None
        return round(sum(ratings) / len(ratings), 2)

    def by_tag(self, tag: str) -> List[FeedbackEntry]:
        return [e for e in self._entries if tag in e.tags]

    def summary(self) -> Dict[str, Any]:
        return {
            "total": len(self._entries),
            "average_rating": self.average_rating(),
            "by_source": {
                src: sum(1 for e in self._entries if e.source == src)
                for src in set(e.source for e in self._entries)
            },
        }


# ===========================================================================
# APP 8 — Compliance Reminder System
# ===========================================================================

class ReminderStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    ACKNOWLEDGED = "acknowledged"
    OVERDUE = "overdue"


@dataclass
class ComplianceTask:
    task_id: str
    title: str
    description: str
    due_date_ts: int      # unix timestamp
    assigned_to: str
    category: str = "general"
    status: str = ReminderStatus.PENDING
    recurrence_days: Optional[int] = None   # auto-renew after N days
    created_at: int = field(default_factory=lambda: int(time.time()))

    def is_overdue(self) -> bool:
        return self.status == ReminderStatus.PENDING and int(time.time()) > self.due_date_ts

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ComplianceReminderApp:
    """Micro-SaaS App 8: Compliance Reminder System."""

    def __init__(self, config: Optional[WhiteLabelConfig] = None) -> None:
        self.config = config or WhiteLabelConfig("app8", "Compliance")
        self._tasks: Dict[str, ComplianceTask] = {}

    def create_task(self, title: str, description: str, due_date_ts: int,
                     assigned_to: str, category: str = "general",
                     recurrence_days: Optional[int] = None) -> ComplianceTask:
        task = ComplianceTask(
            task_id=_new_id("task_"),
            title=title, description=description, due_date_ts=due_date_ts,
            assigned_to=assigned_to, category=category, recurrence_days=recurrence_days,
        )
        self._tasks[task.task_id] = task
        return task

    def acknowledge(self, task_id: str) -> ComplianceTask:
        task = self._tasks.get(task_id)
        if not task:
            raise ValueError(f"Task not found: {task_id}")
        task.status = ReminderStatus.ACKNOWLEDGED
        # Schedule next recurrence
        if task.recurrence_days:
            next_task = ComplianceTask(
                task_id=_new_id("task_"),
                title=task.title,
                description=task.description,
                due_date_ts=task.due_date_ts + task.recurrence_days * 86400,
                assigned_to=task.assigned_to,
                category=task.category,
                recurrence_days=task.recurrence_days,
            )
            self._tasks[next_task.task_id] = next_task
        return task

    def overdue_tasks(self) -> List[ComplianceTask]:
        return [t for t in self._tasks.values() if t.is_overdue()]

    def upcoming_tasks(self, within_days: int = 7) -> List[ComplianceTask]:
        cutoff = int(time.time()) + within_days * 86400
        now = int(time.time())
        return [t for t in self._tasks.values()
                if t.status == ReminderStatus.PENDING and now <= t.due_date_ts <= cutoff]

    def list_tasks(self) -> List[ComplianceTask]:
        return list(self._tasks.values())


# ===========================================================================
# APP 9 — Expense Tracker
# ===========================================================================

@dataclass
class Expense:
    expense_id: str
    description: str
    amount: str        # Decimal string
    category: str
    date_ts: int       # unix timestamp of expense date
    submitted_by: str
    receipt_url: Optional[str] = None
    is_reimbursed: bool = False
    created_at: int = field(default_factory=lambda: int(time.time()))

    def amount_decimal(self) -> Decimal:
        return Decimal(self.amount)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ExpenseTrackerApp:
    """Micro-SaaS App 9: Expense Tracker."""

    def __init__(self, config: Optional[WhiteLabelConfig] = None) -> None:
        self.config = config or WhiteLabelConfig("app9", "Expenses")
        self._expenses: Dict[str, Expense] = {}

    def add_expense(self, description: str, amount: str, category: str,
                     date_ts: int, submitted_by: str, receipt_url: Optional[str] = None) -> Expense:
        amt = Decimal(amount)
        if amt <= 0:
            raise ValueError("Expense amount must be positive")
        exp = Expense(
            expense_id=_new_id("exp_"),
            description=description,
            amount=str(amt.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            category=category,
            date_ts=date_ts,
            submitted_by=submitted_by,
            receipt_url=receipt_url,
        )
        self._expenses[exp.expense_id] = exp
        return exp

    def total_by_category(self) -> Dict[str, str]:
        totals: Dict[str, Decimal] = {}
        for exp in self._expenses.values():
            totals[exp.category] = totals.get(exp.category, Decimal("0.00")) + exp.amount_decimal()
        return {cat: str(v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) for cat, v in totals.items()}

    def total_expenses(self) -> Decimal:
        return sum(
            (e.amount_decimal() for e in self._expenses.values()), Decimal("0.00")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def unreimbursed_expenses(self) -> List[Expense]:
        return [e for e in self._expenses.values() if not e.is_reimbursed]

    def mark_reimbursed(self, expense_id: str) -> Expense:
        exp = self._expenses.get(expense_id)
        if not exp:
            raise ValueError(f"Expense not found: {expense_id}")
        exp.is_reimbursed = True
        return exp

    def list_expenses(self) -> List[Expense]:
        return list(self._expenses.values())


# ===========================================================================
# APP 10 — License Management System
# ===========================================================================

class LicenseType(str, Enum):
    PERPETUAL = "perpetual"
    SUBSCRIPTION = "subscription"
    TRIAL = "trial"
    OEM = "oem"


@dataclass
class SoftwareLicense:
    license_id: str
    product_name: str
    vendor: str
    license_type: str
    seats: int
    license_key: str
    purchase_date_ts: int
    expiry_ts: Optional[int] = None
    cost: str = "0.00"
    notes: str = ""
    assigned_to: List[str] = field(default_factory=list)
    created_at: int = field(default_factory=lambda: int(time.time()))

    def is_expired(self) -> bool:
        if self.expiry_ts is None:
            return False
        return int(time.time()) > self.expiry_ts

    def available_seats(self) -> int:
        return max(0, self.seats - len(self.assigned_to))

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class LicenseManagementApp:
    """Micro-SaaS App 10: License Management System."""

    def __init__(self, config: Optional[WhiteLabelConfig] = None) -> None:
        self.config = config or WhiteLabelConfig("app10", "License Manager")
        self._licenses: Dict[str, SoftwareLicense] = {}

    def add_license(self, product_name: str, vendor: str, license_type: str,
                     seats: int, license_key: str, purchase_date_ts: int,
                     expiry_ts: Optional[int] = None, cost: str = "0.00",
                     notes: str = "") -> SoftwareLicense:
        lic = SoftwareLicense(
            license_id=_new_id("lic_"),
            product_name=product_name,
            vendor=vendor,
            license_type=license_type,
            seats=seats,
            license_key=license_key,
            purchase_date_ts=purchase_date_ts,
            expiry_ts=expiry_ts,
            cost=cost,
            notes=notes,
        )
        self._licenses[lic.license_id] = lic
        return lic

    def assign_seat(self, license_id: str, user: str) -> SoftwareLicense:
        lic = self._licenses.get(license_id)
        if not lic:
            raise ValueError(f"License not found: {license_id}")
        if lic.available_seats() == 0:
            raise ValueError(f"No seats available for license: {license_id}")
        if user not in lic.assigned_to:
            lic.assigned_to.append(user)
        return lic

    def release_seat(self, license_id: str, user: str) -> SoftwareLicense:
        lic = self._licenses.get(license_id)
        if not lic:
            raise ValueError(f"License not found: {license_id}")
        if user in lic.assigned_to:
            lic.assigned_to.remove(user)
        return lic

    def expiring_soon(self, within_days: int = 30) -> List[SoftwareLicense]:
        cutoff = int(time.time()) + within_days * 86400
        now = int(time.time())
        return [
            lic for lic in self._licenses.values()
            if lic.expiry_ts and now <= lic.expiry_ts <= cutoff
        ]

    def total_license_cost(self) -> Decimal:
        return sum(
            (Decimal(lic.cost) for lic in self._licenses.values()), Decimal("0.00")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def utilization_report(self) -> List[Dict[str, Any]]:
        return [
            {
                "license_id": lic.license_id,
                "product_name": lic.product_name,
                "total_seats": lic.seats,
                "used_seats": len(lic.assigned_to),
                "available_seats": lic.available_seats(),
                "utilization_pct": round(len(lic.assigned_to) / lic.seats * 100, 1) if lic.seats else 0,
                "is_expired": lic.is_expired(),
            }
            for lic in self._licenses.values()
        ]

    def list_licenses(self) -> List[SoftwareLicense]:
        return list(self._licenses.values())


# ===========================================================================
# Collection catalog
# ===========================================================================

MICRO_SAAS_APPS = [
    {"id": "app1",  "name": "Appointment Booking System",    "class": "AppointmentBookingApp"},
    {"id": "app2",  "name": "Uptime Monitoring Dashboard",   "class": "UptimeMonitorApp"},
    {"id": "app3",  "name": "Document Approval Workflow",    "class": "DocumentApprovalApp"},
    {"id": "app4",  "name": "Client Portal",                 "class": "ClientPortalApp"},
    {"id": "app5",  "name": "Subscription Tracker",          "class": "SubscriptionTrackerApp"},
    {"id": "app6",  "name": "Inventory Management",          "class": "InventoryApp"},
    {"id": "app7",  "name": "Customer Feedback Collector",   "class": "CustomerFeedbackApp"},
    {"id": "app8",  "name": "Compliance Reminder System",    "class": "ComplianceReminderApp"},
    {"id": "app9",  "name": "Expense Tracker",               "class": "ExpenseTrackerApp"},
    {"id": "app10", "name": "License Management System",     "class": "LicenseManagementApp"},
]


# Copyright © Devin B. Royal. All Rights Reserved.
