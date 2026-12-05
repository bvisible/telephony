# //// Neoffice — added file (no upstream equivalent)
"""What a call cost the company is a manager's figure: an agent takes the call and does not read its cost.

The cost fields of TP Call Log (call_cost, call_cost_currency, cost_calculated) sit at permission level 1, read by
TP Manager and System Manager. An agent (TP Agent) still reads and writes the rest of the log. The server writes the
cost with ignore_permissions, and an agent who saves the log cannot change it (neoffice-maintenance#3843).
"""

import frappe
from frappe.client import get as client_get
from frappe.tests.roles import as_role
from frappe.tests.utils import FrappeTestCase

AGENT = "test-call-cost-agent@example.com"
MANAGER = "test-call-cost-manager@example.com"
CALL_ID = "CA-test-call-cost-0001"
COST_FIELDS = ("call_cost", "call_cost_currency", "cost_calculated")


def make_user(email: str, role: str) -> str:
    if not frappe.db.exists("User", email):
        frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": email.split("@")[0],
                "send_welcome_email": 0,
                "user_type": "System User",
            }
        ).insert(ignore_permissions=True)
    user = frappe.get_doc("User", email)
    user.add_roles(role)
    return email


class TestAnAgentReadsNoCallCost(FrappeTestCase):
    def setUp(self):
        frappe.db.savepoint("call_cost")
        make_user(AGENT, "TP Agent")
        make_user(MANAGER, "TP Manager")
        if frappe.db.exists("TP Call Log", CALL_ID):
            frappe.delete_doc(
                "TP Call Log", CALL_ID, force=True, ignore_permissions=True
            )
        frappe.get_doc(
            {
                "doctype": "TP Call Log",
                "id": CALL_ID,
                "from": "+41210000001",
                "to": "+41210000002",
                "type": "Incoming",
                "status": "Completed",
                "duration": 60,
                "call_cost": 1.25,
                "call_cost_currency": "CHF",
                "cost_calculated": 1,
            }
        ).insert(ignore_permissions=True)

    def tearDown(self):
        frappe.db.rollback(save_point="call_cost")

    def test_the_cost_fields_are_a_managers_level(self):
        meta = frappe.get_meta("TP Call Log")
        for fieldname in COST_FIELDS:
            self.assertEqual(meta.get_field(fieldname).permlevel, 1, fieldname)
        readers = {p.role for p in meta.permissions if p.permlevel == 1 and p.read}
        self.assertEqual(readers, {"TP Manager", "System Manager"})

    def test_an_agent_lists_the_call_without_its_cost(self):
        with as_role(AGENT):
            rows = frappe.get_list(
                "TP Call Log",
                filters={"name": CALL_ID},
                fields=["name", "status", "duration", "call_cost"],
            )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].status, "Completed")
        self.assertNotIn("call_cost", rows[0])

    def test_an_agent_opens_the_call_without_its_cost(self):
        with as_role(AGENT):
            doc = client_get("TP Call Log", CALL_ID)
        self.assertEqual(doc["duration"], 60)
        for fieldname in COST_FIELDS:
            self.assertFalse(doc.get(fieldname), fieldname)

    def test_a_manager_reads_the_cost(self):
        with as_role(MANAGER):
            rows = frappe.get_list(
                "TP Call Log", filters={"name": CALL_ID}, fields=["call_cost"]
            )
            doc = client_get("TP Call Log", CALL_ID)
        self.assertEqual(rows[0].call_cost, 1.25)
        self.assertEqual(doc["call_cost"], 1.25)

    def test_an_agent_who_saves_the_call_keeps_its_cost(self):
        with as_role(AGENT):
            doc = frappe.get_doc("TP Call Log", CALL_ID)
            doc.call_cost = 0
            doc.duration = 61
            doc.save()
        self.assertEqual(frappe.db.get_value("TP Call Log", CALL_ID, "call_cost"), 1.25)
        self.assertEqual(frappe.db.get_value("TP Call Log", CALL_ID, "duration"), 61)
