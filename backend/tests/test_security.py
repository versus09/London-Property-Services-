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

    async def test_rate_limit_rejects_eleventh_request(self):
        class Client:
            host = "203.0.113.10"
        class Request:
            client = Client()
        for _ in range(10):
            await enforce_rate_limit(Request())
        with self.assertRaises(HTTPException) as caught:
            await enforce_rate_limit(Request())
        self.assertEqual(caught.exception.status_code, 429)

if __name__ == "__main__":
    unittest.main()
