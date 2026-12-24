import unittest
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi import HTTPException
from app import Submission, FieldValue, verify_turnstile, enforce_rate_limit, rate_limit_buckets

class SecurityTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        rate_limit_buckets.clear()

    def test_submission_requires_turnstile_token(self):
        with self.assertRaises(Exception):
            Submission(
                formId="deca9d4f-46b5-4f3c-9c9f-74ec3c34306f",
                conversionId="conversion-123456",
                fields=[FieldValue(name="email", value="test@example.com")]
            )

    @patch.dict("os.environ", {}, clear=True)
    async def test_turnstile_fails_closed_without_secret(self):
        with self.assertRaises(HTTPException) as caught:
            await verify_turnstile("dummy-token")
        self.assertEqual(caught.exception.status_code, 503)

    @patch.dict("os.environ", {
        "TURNSTILE_SECRET_KEY": "test-secret",
        "TURNSTILE_EXPECTED_HOSTNAME": "london-property-services.onrender.com",
        "TURNSTILE_ACTION": "lps_enquiry",
    }, clear=True)
    async def test_turnstile_rejects_invalid_hostname(self):
        response = MagicMock()
        response.json.return_value = {
            "success": True,
            "hostname": "attacker.example",
            "action": "lps_enquiry",
        }
        response.raise_for_status = lambda: None
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.post = AsyncMock(return_value=response)
        with patch("app.httpx.AsyncClient", return_value=client):
            with self.assertRaises(HTTPException) as caught:
                await verify_turnstile("dummy-token")
        self.assertEqual(caught.exception.status_code, 403)

    @patch.dict("os.environ", {
        "TURNSTILE_SECRET_KEY": "test-secret",
        "TURNSTILE_EXPECTED_HOSTNAME": "london-property-services.onrender.com",
        "TURNSTILE_ACTION": "lps_enquiry",
    }, clear=True)
    async def test_turnstile_accepts_matching_verified_token(self):
        response = MagicMock()
        response.json.return_value = {
            "success": True,
            "hostname": "london-property-services.onrender.com",
            "action": "lps_enquiry",
        }
        response.raise_for_status = lambda: None
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.post = AsyncMock(return_value=response)
        with patch("app.httpx.AsyncClient", return_value=client):
            await verify_turnstile("dummy-token")

    @patch.dict("os.environ", {
        "TURNSTILE_SECRET_KEY": "test-secret",
        "TURNSTILE_EXPECTED_HOSTNAME": "london-property-services.onrender.com",
        "TURNSTILE_ACTION": "lps_enquiry",
    }, clear=True)
    async def test_turnstile_rejects_wrong_action(self):
        response = MagicMock()
        response.json.return_value = {
            "success": True,
            "hostname": "london-property-services.onrender.com",
            "action": "different_action",
        }
        response.raise_for_status = lambda: None
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.post = AsyncMock(return_value=response)
        with patch("app.httpx.AsyncClient", return_value=client):
            with self.assertRaises(HTTPException) as caught:
                await verify_turnstile("dummy-token")
        self.assertEqual(caught.exception.status_code, 403)

    @patch.dict("os.environ", {"TURNSTILE_SECRET_KEY": "test-secret"}, clear=True)
    async def test_turnstile_siteverify_http_error_fails_closed(self):
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.post = AsyncMock(side_effect=__import__("httpx").ConnectError("network unavailable"))
        with patch("app.httpx.AsyncClient", return_value=client):
            with self.assertRaises(HTTPException) as caught:
                await verify_turnstile("dummy-token")
        self.assertEqual(caught.exception.status_code, 503)

    @patch.dict("os.environ", {"TURNSTILE_SECRET_KEY": "test-secret"}, clear=True)
    async def test_turnstile_invalid_json_fails_closed(self):
        response = MagicMock()
        response.raise_for_status = lambda: None
        response.json.side_effect = ValueError("invalid JSON")
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.post = AsyncMock(return_value=response)
        with patch("app.httpx.AsyncClient", return_value=client):
            with self.assertRaises(HTTPException) as caught:
                await verify_turnstile("dummy-token")
        self.assertEqual(caught.exception.status_code, 503)

    def test_body_limit_rejects_payload_over_64_kib(self):
        from fastapi.testclient import TestClient
        from app import app
        client = TestClient(app)
        response = client.post(
            "/api/hubspot/form-submission",
            content=b"x" * (65536 + 1),
            headers={"Content-Type": "application/json", "Origin": "https://london-property-services.onrender.com"},
        )
        self.assertEqual(response.status_code, 413)

    def test_body_is_available_to_downstream_validation(self):
        from fastapi.testclient import TestClient
        from app import app
        client = TestClient(app)
        payload = {
            "formId": "deca9d4f-46b5-4f3c-9c9f-74ec3c34306f",
            "conversionId": "conversion-123456",
            "fields": [{"name": "email", "value": "test@example.com"}],
            "turnstileToken": "dummy-token",
        }
        response = client.post(
            "/api/hubspot/form-submission",
            json=payload,
            headers={"Origin": "https://not-the-allowed-origin.example"},
        )
        # 403 means Pydantic parsed the body and the route executed after middleware.
        self.assertEqual(response.status_code, 403)

    @patch.dict("os.environ", {"HUBSPOT_SERVICE_KEY": "test-key"}, clear=True)
    async def test_unique_deal_upsert_creates_then_associates_contact(self):
        from app import upsert_deal_and_associate, API_VERSION
        with patch("app.hubspot_request", new_callable=AsyncMock) as request:
            request.side_effect = [
                {"status": "COMPLETE", "results": [{"id": "deal-123", "new": True}]},
                {},
            ]
            deal_id, created = await upsert_deal_and_associate(
                MagicMock(), {"dealname": "Website enquiry conversion-123456"},
                "conversion-123456", "lps_conversion_id", "contact-456")
        self.assertEqual(deal_id, "deal-123")
        self.assertTrue(created)
        self.assertEqual(request.await_args_list[0].args[1:3],
                         ("POST", f"/crm/objects/{API_VERSION}/0-3/batch/upsert"))
        self.assertEqual(request.await_args_list[1].args[1:3],
                         ("PUT", f"/crm/objects/{API_VERSION}/deals/deal-123/associations/default/contacts/contact-456"))

    async def test_unique_deal_upsert_marks_existing_record_as_duplicate(self):
        from app import upsert_deal_and_associate
        with patch("app.hubspot_request", new_callable=AsyncMock) as request:
            request.side_effect = [
                {"status": "COMPLETE", "results": [{"id": "deal-123", "new": False}]},
                {},
            ]
            deal_id, created = await upsert_deal_and_associate(
                MagicMock(), {"dealname": "Website enquiry conversion-123456"},
                "conversion-123456", "lps_conversion_id", "contact-456")
        self.assertEqual(deal_id, "deal-123")
        self.assertFalse(created)

    async def test_unique_deal_upsert_rejects_incomplete_batch(self):
        from app import upsert_deal_and_associate
        with patch("app.hubspot_request", new_callable=AsyncMock) as request:
            request.return_value = {"status": "PROCESSING", "results": []}
            with self.assertRaises(HTTPException) as caught:
                await upsert_deal_and_associate(
                    MagicMock(), {"dealname": "Website enquiry conversion-123456"},
                    "conversion-123456", "lps_conversion_id", "contact-456")
        self.assertEqual(caught.exception.status_code, 503)
        request.assert_awaited_once()

    async def test_unique_deal_upsert_retries_association_after_failure(self):
        from app import upsert_deal_and_associate
        with patch("app.hubspot_request", new_callable=AsyncMock) as request:
            request.side_effect = [
                {"status": "COMPLETE", "results": [{"id": "deal-123", "new": True}]},
                HTTPException(status_code=503, detail="association unavailable"),
                {"status": "COMPLETE", "results": [{"id": "deal-123", "new": False}]},
                {},
            ]
            deal_id, created = await upsert_deal_and_associate(
                MagicMock(), {"dealname": "Website enquiry conversion-123456"},
                "conversion-123456", "lps_conversion_id", "contact-456")
        self.assertEqual(deal_id, "deal-123")
        self.assertTrue(created)
        self.assertEqual(request.await_count, 4)
        self.assertEqual(request.await_args_list[0].args[1], "POST")
        self.assertEqual(request.await_args_list[1].args[1], "PUT")
        self.assertEqual(request.await_args_list[2].args[1], "POST")
        self.assertEqual(request.await_args_list[3].args[1], "PUT")

    async def test_unique_deal_upsert_rejects_missing_new_flag(self):
        from app import upsert_deal_and_associate
        with patch("app.hubspot_request", new_callable=AsyncMock) as request:
            request.return_value = {"status": "COMPLETE", "results": [{"id": "deal-123"}]}
            with self.assertRaises(HTTPException) as caught:
                await upsert_deal_and_associate(
                    MagicMock(), {"dealname": "Website enquiry conversion-123456"},
                    "conversion-123456", "lps_conversion_id", "contact-456")
        self.assertEqual(caught.exception.status_code, 503)
        request.assert_awaited_once()

    @patch.dict("os.environ", {"HUBSPOT_SERVICE_KEY": "test-key"}, clear=True)
    async def test_hubspot_transport_failure_is_retryable(self):
        import httpx
        from app import hubspot_request
        client = AsyncMock()
        client.request.side_effect = httpx.ConnectError("network unavailable")
        with self.assertRaises(HTTPException) as caught:
            await hubspot_request(client, "POST", "/crm/test")
        self.assertEqual(caught.exception.status_code, 503)

    @patch.dict("os.environ", {"HUBSPOT_SERVICE_KEY": "test-key"}, clear=True)
    async def test_hubspot_validation_error_is_actionable_and_sanitized(self):
        from app import hubspot_request
        response = MagicMock()
        response.status_code = 400
        response.content = b'{"category":"VALIDATION_ERROR","message":"firstname is required","submitted_email":"private@example.com"}'
        response.json.return_value = {
            "category": "VALIDATION_ERROR",
            "message": "firstname is required",
            "submitted_email": "private@example.com",
        }
        client = AsyncMock()
        client.request.return_value = response
        with self.assertRaises(HTTPException) as caught:
            await hubspot_request(client, "POST", "/crm/test")
        self.assertEqual(caught.exception.status_code, 422)
        self.assertIn("submitted values", caught.exception.detail)
        self.assertNotIn("private@example.com", caught.exception.detail)
        self.assertNotIn("firstname", caught.exception.detail)

    @patch.dict("os.environ", {"HUBSPOT_SERVICE_KEY": "test-key"}, clear=True)
    async def test_hubspot_non_validation_400_is_generic_upstream_error(self):
        from app import hubspot_request
        response = MagicMock()
        response.status_code = 400
        response.content = b'{"category":"BAD_REQUEST","message":"private details"}'
        response.json.return_value = {"category": "BAD_REQUEST", "message": "private details"}
        client = AsyncMock()
        client.request.return_value = response
        with self.assertRaises(HTTPException) as caught:
            await hubspot_request(client, "GET", "/crm/test")
        self.assertEqual(caught.exception.status_code, 502)
        self.assertEqual(caught.exception.detail, "CRM rejected the request")
        self.assertNotIn("private", caught.exception.detail)

    @patch.dict("os.environ", {"HUBSPOT_SERVICE_KEY": "test-key"}, clear=True)
    async def test_hubspot_400_without_category_is_generic_upstream_error(self):
        from app import hubspot_request
        response = MagicMock()
        response.status_code = 400
        response.content = b'{"message":"invalid request"}'
        response.json.return_value = {"message": "invalid request"}
        client = AsyncMock()
        client.request.return_value = response
        with self.assertRaises(HTTPException) as caught:
            await hubspot_request(client, "PUT", "/crm/test")
        self.assertEqual(caught.exception.status_code, 502)

    @patch.dict("os.environ", {"HUBSPOT_SERVICE_KEY": "test-key"}, clear=True)
    async def test_hubspot_invalid_json_is_sanitized(self):
        from app import hubspot_request
        response = MagicMock()
        response.status_code = 200
        response.content = b"not-json"
        response.json.side_effect = ValueError("bad JSON")
        client = AsyncMock()
        client.request.return_value = response
        with self.assertRaises(HTTPException) as caught:
            await hubspot_request(client, "GET", "/crm/test")
        self.assertEqual(caught.exception.status_code, 502)

    @patch.dict("os.environ", {"TURNSTILE_SECRET_KEY": "test-secret"}, clear=True)
    async def test_turnstile_non_object_json_fails_closed(self):
        response = MagicMock()
        response.raise_for_status = lambda: None
        response.json.return_value = ["unexpected"]
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.post = AsyncMock(return_value=response)
        with patch("app.httpx.AsyncClient", return_value=client):
            with self.assertRaises(HTTPException) as caught:
                await verify_turnstile("dummy-token")
        self.assertEqual(caught.exception.status_code, 503)

    async def test_rate_limit_rejects_eleventh_request_for_same_visitor(self):
        class Request:
            headers = {"cf-connecting-ip": "203.0.113.10"}
        for _ in range(10):
            await enforce_rate_limit(Request())
        with self.assertRaises(HTTPException) as caught:
            await enforce_rate_limit(Request())
        self.assertEqual(caught.exception.status_code, 429)

    async def test_rate_limit_ignores_spoofed_x_forwarded_for(self):
        class Request:
            headers = {
                "cf-connecting-ip": "203.0.113.10",
                "x-forwarded-for": "198.51.100.99",
            }
        for _ in range(10):
            await enforce_rate_limit(Request())
        with self.assertRaises(HTTPException) as caught:
            await enforce_rate_limit(Request())
        self.assertEqual(caught.exception.status_code, 429)
        self.assertIn("203.0.113.10", rate_limit_buckets)
        self.assertNotIn("198.51.100.99", rate_limit_buckets)

    async def test_rate_limit_fails_closed_when_visitor_ip_header_missing_or_invalid(self):
        for headers in ({}, {"cf-connecting-ip": "not-an-ip"},
                        {"cf-connecting-ip": "203.0.113.10, 198.51.100.1"}):
            class Request:
                pass
            request = Request()
            request.headers = headers
            with self.assertRaises(HTTPException) as caught:
                await enforce_rate_limit(request)
            self.assertEqual(caught.exception.status_code, 503)

    async def test_rate_limit_cleans_expired_buckets(self):
        from collections import deque
        from unittest.mock import patch
        import app as app_module
        app_module.rate_limit_buckets["198.51.100.20"] = deque([1.0])
        app_module.rate_limit_last_cleanup = 0.0
        class Request:
            headers = {"cf-connecting-ip": "203.0.113.10"}
        with patch("app.time.monotonic", return_value=1000.0):
            await enforce_rate_limit(Request())
        self.assertNotIn("198.51.100.20", rate_limit_buckets)

    async def test_rate_limit_bucket_count_is_bounded(self):
        import app as app_module
        app_module.RATE_LIMIT_MAX_BUCKETS = 2
        try:
            for ip in ("203.0.113.1", "203.0.113.2", "203.0.113.3"):
                class Request:
                    headers = {"cf-connecting-ip": ip}
                await enforce_rate_limit(Request())
            self.assertLessEqual(len(rate_limit_buckets), 2)
            self.assertIn("203.0.113.3", rate_limit_buckets)
        finally:
            app_module.RATE_LIMIT_MAX_BUCKETS = 4096

if __name__ == "__main__":
    unittest.main()
