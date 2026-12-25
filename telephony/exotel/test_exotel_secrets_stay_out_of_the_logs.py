# //// Neoffice — added file (no upstream equivalent)
"""No secret of the Exotel account is written in a log.

Exotel signs nothing: it proves itself with a key in the query string of each webhook, and frappe hands the query
string to the method, so the key went with the call into every Integration Request. The API key and its token were
part of the address we call, and requests repeats that address in the error of a refused call.
"""

import json
from types import SimpleNamespace
from unittest.mock import patch

import frappe
import requests
from frappe.tests.roles import as_role
from frappe.tests.utils import FrappeTestCase
from frappe.utils.password import set_encrypted_password

from telephony.exotel import handler

SETTINGS = "TP Exotel Settings"
WEBHOOK_KEY = "webhook-key-0123456789"
API_KEY = "api-key-0123456789"
API_TOKEN = "api-token-0123456789"


class TestExotelSecretsStayOutOfTheLogs(FrappeTestCase):
    def setUp(self):
        frappe.db.savepoint("exotel_secrets")
        # The webhook commits its work, and undoes it when it fails: here both stay inside the savepoint.
        self.db_calls = [
            patch.object(frappe.db, name) for name in ("commit", "rollback")
        ]
        for db_call in self.db_calls:
            db_call.start()
        frappe.db.set_single_value(SETTINGS, "enabled", 1)
        frappe.db.set_single_value(SETTINGS, "api_key", API_KEY)
        frappe.db.set_single_value(SETTINGS, "subdomain", "api.exotel.com")
        frappe.db.set_single_value(SETTINGS, "account_sid", "account-1")
        set_encrypted_password(SETTINGS, SETTINGS, WEBHOOK_KEY, "webhook_verify_token")
        set_encrypted_password(SETTINGS, SETTINGS, API_TOKEN, "api_token")
        frappe.clear_document_cache(SETTINGS, SETTINGS)

    def tearDown(self):
        for db_call in self.db_calls:
            db_call.stop()
        frappe.db.rollback(save_point="exotel_secrets")
        frappe.clear_document_cache(SETTINGS, SETTINGS)

    def receive(self, sid, **call):
        """Play a webhook as Exotel sends it, and return the row it leaves in the request log."""
        call = {"CallSid": sid, "CallFrom": "+15550000000", "Status": "busy", **call}
        request = SimpleNamespace(
            args={"key": WEBHOOK_KEY}, headers={"Host": "site.example.com"}
        )
        with (
            patch.object(frappe.local, "request", request, create=True),
            patch("frappe.publish_realtime"),
            as_role("Guest"),
        ):
            handler.handle_request(key=WEBHOOK_KEY, **call)
        (row,) = frappe.get_all(
            "Integration Request",
            filters={
                "integration_request_service": "Exotel",
                "data": ["like", f"%{sid}%"],
            },
            fields=["status", "data", "request_headers", "output", "error"],
        )
        return row

    def test_the_webhook_key_is_not_in_the_request_log(self):
        row = self.receive("exotel-secret-1")

        self.assertNotIn(WEBHOOK_KEY, json.dumps(row))
        self.assertEqual(row.status, "Completed")
        # what the log is for is still there: the call itself
        self.assertEqual(
            json.loads(row.data),
            {
                "CallSid": "exotel-secret-1",
                "CallFrom": "+15550000000",
                "Status": "busy",
            },
        )
        self.assertTrue(frappe.db.exists("TP Call Log", {"id": "exotel-secret-1"}))

    def test_nor_in_the_logs_of_a_webhook_that_fails(self):
        with (
            patch.object(
                handler,
                "create_call_log",
                side_effect=RuntimeError("the call was not written"),
            ),
            patch.object(frappe, "log_error", wraps=frappe.log_error) as log_error,
        ):
            row = self.receive("exotel-secret-2")

        self.assertEqual(row.status, "Failed")
        self.assertIn("the call was not written", row.error)
        self.assertNotIn(WEBHOOK_KEY, json.dumps(row))
        self.assertTrue(log_error.called)
        errors = frappe.get_all(
            "Error Log",
            filters={"error": ["like", "%the call was not written%"]},
            pluck="error",
        )
        self.assertTrue(errors)
        self.assertNotIn(WEBHOOK_KEY, "".join(errors))

    def test_a_call_exotel_refuses_does_not_tell_the_api_token(self):
        sent = []

        def refuse(_adapter, request, **_kwargs):
            sent.append(request)
            response = requests.Response()
            response.status_code, response.reason = 401, "Unauthorized"
            response.url, response.request = request.url, request
            response._content = json.dumps(
                {"RestException": {"Status": 401, "Message": "Authentication failed"}}
            ).encode()
            return response

        # the traceback of a developer's site shows the variables too
        for developer_mode in (0, 1):
            with (
                self.subTest(developer_mode=developer_mode),
                patch.dict(frappe.local.conf, {"developer_mode": developer_mode}),
                patch.object(requests.adapters.HTTPAdapter, "send", refuse),
                patch.object(handler, "_check_outgoing_call"),
                patch.object(
                    handler, "get_all_exophones", return_value=["+15550000001"]
                ),
            ):
                try:
                    handler.make_a_call("+15550000002", "+15550000003", "+15550000001")
                except Exception:
                    traceback = frappe.get_traceback(with_context=True)
                else:
                    self.fail("the refusal of Exotel was not told")

                self.assertIn("401", traceback)
                self.assertNotIn(API_TOKEN, traceback)
                self.assertNotIn(API_KEY, traceback)

        # Exotel still receives who calls: the same basic authentication, in its header
        for request in sent:
            self.assertEqual(
                request.headers["Authorization"],
                requests.auth._basic_auth_str(API_KEY, API_TOKEN),
            )
            self.assertEqual(
                request.url,
                "https://api.exotel.com/v1/Accounts/account-1/Calls/connect.json?details=true",
            )
        self.assertEqual(len(sent), 2)
