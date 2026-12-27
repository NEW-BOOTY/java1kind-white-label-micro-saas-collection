"""
Copyright © Devin B. Royal. All Rights Reserved.

Tests for J1K-WMS-012 — White-Label Micro-SaaS Collection
All 10 micro-SaaS apps tested.
"""
import sys
import os
import time
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from micro_saas_collection import (
    # Base
    WhiteLabelConfig,
    MICRO_SAAS_APPS,
    # App 1
    AppointmentBookingApp,
    AppointmentStatus,
    # App 2
    UptimeMonitorApp,
    CheckStatus,
    # App 3
    DocumentApprovalApp,
    DocStatus,
    # App 4
    ClientPortalApp,
    # App 5
    SubscriptionTrackerApp,
    # App 6
    InventoryApp,
    # App 7
    CustomerFeedbackApp,
    # App 8
    ComplianceReminderApp,
    ReminderStatus,
    # App 9
    ExpenseTrackerApp,
    # App 10
    LicenseManagementApp,
    LicenseType,
)

import pytest


# ===========================================================================
# Catalog
# ===========================================================================

def test_collection_has_10_apps():
    assert len(MICRO_SAAS_APPS) == 10


def test_white_label_config():
    config = WhiteLabelConfig("app1", "My Booking", primary_color="#ff0000")
    assert config.app_name == "My Booking"
    assert config.primary_color == "#ff0000"
    d = config.to_dict()
    assert d["app_name"] == "My Booking"


# ===========================================================================
# App 1 — Appointment Booking
# ===========================================================================

@pytest.fixture
def booking_app():
    return AppointmentBookingApp()


def test_add_slot(booking_app):
    slot = booking_app.add_slot("Consultation", int(time.time()) + 86400, 60)
    assert slot.slot_id.startswith("slot_")
    assert slot.is_available is True


def test_book_appointment(booking_app):
    slot = booking_app.add_slot("Haircut", int(time.time()) + 3600, 30)
    appt = booking_app.book(slot.slot_id, "Alice", "alice@example.com")
    assert appt.appointment_id.startswith("appt_")
    assert appt.status == AppointmentStatus.PENDING
    # Slot should be unavailable now
    assert not booking_app._slots[slot.slot_id].is_available


def test_book_unavailable_slot(booking_app):
    slot = booking_app.add_slot("Massage", int(time.time()) + 7200, 90)
    booking_app.book(slot.slot_id, "Bob", "bob@example.com")
    with pytest.raises(ValueError, match="not available"):
        booking_app.book(slot.slot_id, "Carol", "carol@example.com")


def test_confirm_appointment(booking_app):
    slot = booking_app.add_slot("Consult", int(time.time()) + 3600)
    appt = booking_app.book(slot.slot_id, "Dave", "dave@example.com")
    confirmed = booking_app.confirm(appt.appointment_id)
    assert confirmed.status == AppointmentStatus.CONFIRMED


def test_cancel_appointment_frees_slot(booking_app):
    slot = booking_app.add_slot("Meeting", int(time.time()) + 3600)
    appt = booking_app.book(slot.slot_id, "Eve", "eve@example.com")
    booking_app.cancel(appt.appointment_id)
    assert booking_app._slots[slot.slot_id].is_available


def test_available_slots_filter(booking_app):
    booking_app.add_slot("SvcA", int(time.time()) + 3600)
    booking_app.add_slot("SvcB", int(time.time()) + 7200)
    assert len(booking_app.available_slots("SvcA")) == 1


# ===========================================================================
# App 2 — Uptime Monitor
# ===========================================================================

@pytest.fixture
def uptime_app():
    return UptimeMonitorApp()


def test_add_monitor(uptime_app):
    m = uptime_app.add_monitor("Main Site", "https://example.com")
    assert m.monitor_id.startswith("mon_")


def test_record_check(uptime_app):
    m = uptime_app.add_monitor("API", "https://api.example.com")
    result = uptime_app.record_check(m.monitor_id, CheckStatus.UP, response_ms=120, status_code=200)
    assert result.status == CheckStatus.UP


def test_uptime_percentage_all_up(uptime_app):
    m = uptime_app.add_monitor("Test", "https://test.com")
    for _ in range(10):
        uptime_app.record_check(m.monitor_id, CheckStatus.UP)
    assert uptime_app.uptime_percentage(m.monitor_id) == 100.0


def test_uptime_percentage_mixed(uptime_app):
    m = uptime_app.add_monitor("Mixed", "https://mixed.com")
    for _ in range(8):
        uptime_app.record_check(m.monitor_id, CheckStatus.UP)
    for _ in range(2):
        uptime_app.record_check(m.monitor_id, CheckStatus.DOWN)
    assert uptime_app.uptime_percentage(m.monitor_id) == 80.0


def test_dashboard_summary(uptime_app):
    m1 = uptime_app.add_monitor("S1", "https://s1.com")
    m2 = uptime_app.add_monitor("S2", "https://s2.com")
    uptime_app.record_check(m1.monitor_id, CheckStatus.UP)
    uptime_app.record_check(m2.monitor_id, CheckStatus.DOWN)
    summary = uptime_app.dashboard_summary()
    assert summary["total"] == 2
    assert summary["up"] == 1
    assert summary["down"] == 1


# ===========================================================================
# App 3 — Document Approval
# ===========================================================================

@pytest.fixture
def doc_app():
    return DocumentApprovalApp()


def test_create_document(doc_app):
    doc = doc_app.create_document("Policy 101", "Content here", "author1")
    assert doc.status == DocStatus.DRAFT


def test_submit_for_review(doc_app):
    doc = doc_app.create_document("Policy 102", "Content", "author1")
    doc_app.submit_for_review(doc.doc_id, ["reviewer1", "reviewer2"])
    assert doc.status == DocStatus.PENDING_REVIEW


def test_approve_document(doc_app):
    doc = doc_app.create_document("Policy 103", "Content", "author1")
    doc_app.submit_for_review(doc.doc_id, ["r1"])
    doc_app.approve(doc.doc_id, "r1", "Looks good")
    assert doc.status == DocStatus.APPROVED


def test_reject_document(doc_app):
    doc = doc_app.create_document("Policy 104", "Content", "author1")
    doc_app.submit_for_review(doc.doc_id, ["r1"])
    doc_app.reject(doc.doc_id, "r1", "Needs revision")
    assert doc.status == DocStatus.REJECTED
    assert doc.rejection_reason == "Needs revision"


def test_list_documents_by_status(doc_app):
    d1 = doc_app.create_document("D1", "C", "a1")
    d2 = doc_app.create_document("D2", "C", "a2")
    doc_app.submit_for_review(d2.doc_id, ["r1"])
    drafts = doc_app.list_documents(status=DocStatus.DRAFT)
    assert len(drafts) == 1


# ===========================================================================
# App 4 — Client Portal
# ===========================================================================

@pytest.fixture
def portal_app():
    return ClientPortalApp()


def test_create_client_access(portal_app):
    client = portal_app.create_client_access("Acme", "acme@example.com")
    assert client.access_token is not None
    assert len(client.access_token) > 10


def test_authenticate_client(portal_app):
    client = portal_app.create_client_access("Beta", "beta@example.com")
    found = portal_app.authenticate(client.access_token)
    assert found is not None
    assert found.name == "Beta"


def test_authenticate_bad_token(portal_app):
    assert portal_app.authenticate("bad-token") is None


def test_add_message(portal_app):
    client = portal_app.create_client_access("Gamma", "g@g.com")
    msg = portal_app.add_message(client.portal_client_id, "agency", "Welcome!")
    assert msg["message_id"].startswith("msg_")
    assert len(portal_app.get_client(client.portal_client_id).messages) == 1


def test_upload_file(portal_app):
    client = portal_app.create_client_access("Delta", "d@d.com")
    f = portal_app.upload_file(client.portal_client_id, "report.pdf", 102400)
    assert f["filename"] == "report.pdf"


# ===========================================================================
# App 5 — Subscription Tracker
# ===========================================================================

@pytest.fixture
def sub_app():
    return SubscriptionTrackerApp()


def test_add_subscription(sub_app):
    sub = sub_app.add_subscription("Slack", "Slack Inc", "50.00", "monthly",
                                    int(time.time()) + 15 * 86400)
    assert sub.subscription_id.startswith("sub_")


def test_total_monthly_spend(sub_app):
    sub_app.add_subscription("Slack", "Slack", "50.00", "monthly", int(time.time()) + 30 * 86400)
    sub_app.add_subscription("AWS", "Amazon", "240.00", "annual", int(time.time()) + 365 * 86400)
    # Slack=50, AWS=240/12=20
    total = sub_app.total_monthly_spend()
    assert total == Decimal("70.00")


def test_upcoming_renewals(sub_app):
    sub_app.add_subscription("Zoom", "Zoom", "15.00", "monthly",
                               int(time.time()) + 5 * 86400)
    sub_app.add_subscription("GitHub", "GitHub", "7.00", "monthly",
                               int(time.time()) + 60 * 86400)
    upcoming = sub_app.upcoming_renewals(within_days=10)
    assert len(upcoming) == 1


def test_cancel_subscription(sub_app):
    sub = sub_app.add_subscription("Old Tool", "Vendor", "20.00", "monthly",
                                    int(time.time()) + 30 * 86400)
    sub_app.cancel_subscription(sub.subscription_id)
    assert sub_app.total_monthly_spend() == Decimal("0.00")


# ===========================================================================
# App 6 — Inventory
# ===========================================================================

@pytest.fixture
def inv_app():
    return InventoryApp()


def test_add_inventory_item(inv_app):
    item = inv_app.add_item("Widget A", "WGT-001", 100, "5.00", reorder_point=10)
    assert item.item_id.startswith("item_")
    assert item.total_value() == Decimal("500.00")


def test_duplicate_sku_rejected(inv_app):
    inv_app.add_item("Widget A", "WGT-001", 100, "5.00")
    with pytest.raises(ValueError, match="SKU already exists"):
        inv_app.add_item("Widget B", "WGT-001", 50, "3.00")


def test_adjust_quantity(inv_app):
    item = inv_app.add_item("Widget", "WGT-002", 50, "2.00")
    inv_app.adjust_quantity(item.item_id, -10)
    assert inv_app._items[item.item_id].quantity == 40


def test_negative_quantity_rejected(inv_app):
    item = inv_app.add_item("Widget", "WGT-003", 5, "2.00")
    with pytest.raises(ValueError, match="Insufficient"):
        inv_app.adjust_quantity(item.item_id, -10)


def test_low_stock_alerts(inv_app):
    item = inv_app.add_item("Low Stock", "LW-001", 2, "10.00", reorder_point=5)
    alerts = inv_app.low_stock_alerts()
    assert any(a.item_id == item.item_id for a in alerts)


def test_total_inventory_value(inv_app):
    inv_app.add_item("A", "SKU-A", 10, "100.00")
    inv_app.add_item("B", "SKU-B", 5, "200.00")
    # 1000 + 1000 = 2000
    assert inv_app.total_inventory_value() == Decimal("2000.00")


# ===========================================================================
# App 7 — Customer Feedback
# ===========================================================================

@pytest.fixture
def fb_app():
    return CustomerFeedbackApp()


def test_submit_feedback(fb_app):
    entry = fb_app.submit("Great product!", rating=5)
    assert entry.feedback_id.startswith("fb_")
    assert entry.rating == 5


def test_invalid_rating(fb_app):
    with pytest.raises(ValueError, match="Rating"):
        fb_app.submit("Bad rating", rating=6)


def test_average_rating(fb_app):
    fb_app.submit("Good", rating=4)
    fb_app.submit("Great", rating=5)
    fb_app.submit("OK", rating=3)
    assert fb_app.average_rating() == 4.0


def test_feedback_by_tag(fb_app):
    fb_app.submit("Fast delivery", tags=["shipping"])
    fb_app.submit("Great quality", tags=["product"])
    fb_app.submit("Quick and cheap", tags=["shipping", "value"])
    shipping = fb_app.by_tag("shipping")
    assert len(shipping) == 2


def test_feedback_summary(fb_app):
    fb_app.submit("x", source="survey", rating=5)
    fb_app.submit("y", source="widget")
    summary = fb_app.summary()
    assert summary["total"] == 2


# ===========================================================================
# App 8 — Compliance Reminders
# ===========================================================================

@pytest.fixture
def comp_app():
    return ComplianceReminderApp()


def test_create_compliance_task(comp_app):
    task = comp_app.create_task(
        "GDPR Review", "Annual GDPR data review",
        int(time.time()) + 30 * 86400, "alice@co.com", category="gdpr"
    )
    assert task.task_id.startswith("task_")
    assert task.status == ReminderStatus.PENDING


def test_acknowledge_task(comp_app):
    task = comp_app.create_task("Tax Filing", "File taxes", int(time.time()) + 10, "bob@co.com")
    comp_app.acknowledge(task.task_id)
    assert task.status == ReminderStatus.ACKNOWLEDGED


def test_recurring_task_creates_next(comp_app):
    task = comp_app.create_task(
        "Monthly Review", "Review KPIs", int(time.time()) + 30 * 86400,
        "admin@co.com", recurrence_days=30
    )
    before_count = len(comp_app.list_tasks())
    comp_app.acknowledge(task.task_id)
    assert len(comp_app.list_tasks()) == before_count + 1


def test_overdue_tasks(comp_app):
    past_ts = int(time.time()) - 86400  # yesterday
    task = comp_app.create_task("Past Due", "Overdue task", past_ts, "user@co.com")
    overdue = comp_app.overdue_tasks()
    assert any(t.task_id == task.task_id for t in overdue)


def test_upcoming_tasks(comp_app):
    comp_app.create_task("Soon", "Due in 3 days", int(time.time()) + 3 * 86400, "u@co.com")
    comp_app.create_task("Later", "Due in 60 days", int(time.time()) + 60 * 86400, "u@co.com")
    upcoming = comp_app.upcoming_tasks(within_days=7)
    assert len(upcoming) == 1


# ===========================================================================
# App 9 — Expense Tracker
# ===========================================================================

@pytest.fixture
def exp_app():
    return ExpenseTrackerApp()


def test_add_expense(exp_app):
    exp = exp_app.add_expense("Lunch", "25.50", "meals", int(time.time()), "alice")
    assert exp.expense_id.startswith("exp_")
    assert exp.amount == "25.50"


def test_expense_zero_rejected(exp_app):
    with pytest.raises(ValueError, match="positive"):
        exp_app.add_expense("Zero", "0.00", "misc", int(time.time()), "bob")


def test_total_by_category(exp_app):
    exp_app.add_expense("Coffee", "5.00", "meals", int(time.time()), "a")
    exp_app.add_expense("Uber", "30.00", "travel", int(time.time()), "a")
    exp_app.add_expense("Lunch", "15.00", "meals", int(time.time()), "b")
    totals = exp_app.total_by_category()
    assert Decimal(totals["meals"]) == Decimal("20.00")
    assert Decimal(totals["travel"]) == Decimal("30.00")


def test_total_expenses(exp_app):
    exp_app.add_expense("A", "100.00", "cat", int(time.time()), "u")
    exp_app.add_expense("B", "50.00", "cat", int(time.time()), "u")
    assert exp_app.total_expenses() == Decimal("150.00")


def test_mark_reimbursed(exp_app):
    exp = exp_app.add_expense("Flight", "400.00", "travel", int(time.time()), "alice")
    exp_app.mark_reimbursed(exp.expense_id)
    unreimbursed = exp_app.unreimbursed_expenses()
    assert not any(e.expense_id == exp.expense_id for e in unreimbursed)


# ===========================================================================
# App 10 — License Management
# ===========================================================================

@pytest.fixture
def lic_app():
    return LicenseManagementApp()


def test_add_license(lic_app):
    lic = lic_app.add_license(
        "Microsoft 365", "Microsoft", LicenseType.SUBSCRIPTION,
        seats=10, license_key="MS-365-KEY", purchase_date_ts=int(time.time()),
        expiry_ts=int(time.time()) + 365 * 86400, cost="1200.00"
    )
    assert lic.license_id.startswith("lic_")
    assert lic.available_seats() == 10


def test_assign_seat(lic_app):
    lic = lic_app.add_license("Adobe", "Adobe", LicenseType.SUBSCRIPTION, 3, "ADOBE-KEY", int(time.time()))
    lic_app.assign_seat(lic.license_id, "user1@co.com")
    lic_app.assign_seat(lic.license_id, "user2@co.com")
    assert lic.available_seats() == 1


def test_assign_seat_full(lic_app):
    lic = lic_app.add_license("Jira", "Atlassian", LicenseType.SUBSCRIPTION, 1, "JIRA-KEY", int(time.time()))
    lic_app.assign_seat(lic.license_id, "user1@co.com")
    with pytest.raises(ValueError, match="No seats available"):
        lic_app.assign_seat(lic.license_id, "user2@co.com")


def test_release_seat(lic_app):
    lic = lic_app.add_license("Slack", "Slack", LicenseType.SUBSCRIPTION, 5, "SLACK-KEY", int(time.time()))
    lic_app.assign_seat(lic.license_id, "u1@co.com")
    lic_app.release_seat(lic.license_id, "u1@co.com")
    assert lic.available_seats() == 5


def test_expiring_soon(lic_app):
    near_expiry = int(time.time()) + 10 * 86400
    far_expiry = int(time.time()) + 180 * 86400
    lic_app.add_license("NearExpiry", "Vendor", LicenseType.SUBSCRIPTION, 1, "K1", int(time.time()), expiry_ts=near_expiry)
    lic_app.add_license("FarExpiry", "Vendor", LicenseType.SUBSCRIPTION, 1, "K2", int(time.time()), expiry_ts=far_expiry)
    expiring = lic_app.expiring_soon(within_days=30)
    assert len(expiring) == 1


def test_total_license_cost(lic_app):
    lic_app.add_license("A", "V", LicenseType.PERPETUAL, 5, "K1", int(time.time()), cost="500.00")
    lic_app.add_license("B", "V", LicenseType.SUBSCRIPTION, 3, "K2", int(time.time()), cost="300.00")
    assert lic_app.total_license_cost() == Decimal("800.00")


def test_utilization_report(lic_app):
    lic = lic_app.add_license("Tool", "Vendor", LicenseType.SUBSCRIPTION, 10, "K", int(time.time()))
    lic_app.assign_seat(lic.license_id, "u1")
    lic_app.assign_seat(lic.license_id, "u2")
    report = lic_app.utilization_report()
    assert len(report) == 1
    assert report[0]["used_seats"] == 2
    assert report[0]["utilization_pct"] == 20.0


# Copyright © Devin B. Royal. All Rights Reserved.
