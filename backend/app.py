from __future__ import annotations
import asyncio, ipaddress, logging, os, re, time
from collections import OrderedDict, deque
from datetime import date, datetime, timezone
from typing import Any
from urllib.parse import quote
from uuid import uuid4
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

FORM_ID = "deca9d4f-46b5-4f3c-9c9f-74ec3c34306f"
HUBSPOT_BASE = "https://api.hubapi.com"
API_VERSION = "2026-09"
DEAL_TO_CONTACT_ASSOCIATION = 3
ALLOWED_ORIGIN = os.getenv("ALLOWED_ORIGIN", "https://london-property-services.onrender.com")
MAX_VALUE_LENGTH = 8000
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("lps-intake")
app = FastAPI(title="London Property Services — HubSpot Intake", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=[ALLOWED_ORIGIN], allow_credentials=False,
                   allow_methods=["POST", "OPTIONS", "GET"], allow_headers=["Content-Type"], max_age=600)
# Single instance: serializes duplicate checks. HubSpot is the system of record; no local customer-data store.
submission_lock = asyncio.Lock()
rate_limit_lock = asyncio.Lock()
# Render documents that inbound web-service traffic passes through its Cloudflare
# edge and recommends forwarded visitor IPs instead of the socket peer. Use the
# single-address CF-Connecting-IP value; never trust caller-supplied X-Forwarded-For.
rate_limit_buckets: OrderedDict[str, deque[float]] = OrderedDict()
RATE_LIMIT_REQUESTS = 10
RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_MAX_BUCKETS = 4096
RATE_LIMIT_CLEANUP_INTERVAL_SECONDS = 60
rate_limit_last_cleanup = 0.0
MAX_REQUEST_BODY_BYTES = 65536
TURNSTILE_ACTION = os.getenv("TURNSTILE_ACTION", "lps_enquiry")
TURNSTILE_HOSTNAME = os.getenv("TURNSTILE_EXPECTED_HOSTNAME", "london-property-services.onrender.com")

def get_rate_limit_client_ip(request: Request) -> str:
    raw_ip = request.headers.get("cf-connecting-ip", "").strip()
    try:
        if not raw_ip:
            raise ValueError("missing visitor IP")
        return str(ipaddress.ip_address(raw_ip))
    except ValueError:
        # Fail closed rather than grouping all visitors under the Render proxy
        # or accepting a spoofable X-Forwarded-For value.
        raise HTTPException(status_code=503, detail="Client address is unavailable")

async def enforce_rate_limit(request: Request) -> None:
    global rate_limit_last_cleanup
    client_ip = get_rate_limit_client_ip(request)
    now = time.monotonic()
    async with rate_limit_lock:
        if now - rate_limit_last_cleanup >= RATE_LIMIT_CLEANUP_INTERVAL_SECONDS:
            expired_before = now - RATE_LIMIT_WINDOW_SECONDS
            for key in list(rate_limit_buckets):
                bucket = rate_limit_buckets[key]
                while bucket and bucket[0] <= expired_before:
                    bucket.popleft()
                if not bucket:
                    del rate_limit_buckets[key]
            rate_limit_last_cleanup = now

        bucket = rate_limit_buckets.get(client_ip)
        if bucket is None:
            if len(rate_limit_buckets) >= RATE_LIMIT_MAX_BUCKETS:
                rate_limit_buckets.popitem(last=False)
            bucket = deque()
            rate_limit_buckets[client_ip] = bucket
        else:
            rate_limit_buckets.move_to_end(client_ip)

        while bucket and now - bucket[0] >= RATE_LIMIT_WINDOW_SECONDS:
            bucket.popleft()
        if len(bucket) >= RATE_LIMIT_REQUESTS:
            raise HTTPException(status_code=429, detail="Too many submissions; try again later")
        bucket.append(now)

async def verify_turnstile(token: str) -> None:
    secret = os.getenv("TURNSTILE_SECRET_KEY", "").strip()
    if not secret:
        raise HTTPException(status_code=503, detail="Anti-spam verification is not configured")
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=3.0)) as client:
            response = await client.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                data={"secret": secret, "response": token},
            )
            response.raise_for_status()
            result = response.json()
            if not isinstance(result, dict):
                raise ValueError("Unexpected verification response")
    except (httpx.HTTPError, ValueError):
        logger.error("Turnstile verification service unavailable")
        raise HTTPException(status_code=503, detail="Anti-spam verification is temporarily unavailable")
    if (
        result.get("success") is not True
        or result.get("hostname") != TURNSTILE_HOSTNAME
        or result.get("action") != TURNSTILE_ACTION
    ):
        raise HTTPException(status_code=403, detail="Anti-spam verification failed")

class FieldValue(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    value: str | list[str] | None = None
    @field_validator("value")
    @classmethod
    def limit_value(cls, value):
        if isinstance(value, str) and len(value) > MAX_VALUE_LENGTH:
            raise ValueError("Field value is too long")
        if isinstance(value, list) and (len(value) > 100 or any(len(str(v)) > MAX_VALUE_LENGTH for v in value)):
            raise ValueError("Field value is too long")
        return value

class Submission(BaseModel):
    formId: str = Field(min_length=1, max_length=100)
    conversionId: str = Field(min_length=8, max_length=100)
    fields: list[FieldValue] = Field(min_length=1, max_length=40)
    turnstileToken: str = Field(min_length=1, max_length=2048)

def normalise_name(name: str) -> str:
    return name.rsplit("/", 1)[-1].strip().lower().replace("-", "_")

def clean_value(value) -> str:
    if value is None: return ""
    if isinstance(value, list): return ", ".join(str(x).strip() for x in value if str(x).strip())
    return value.strip()

def parse_fields(fields: list[FieldValue]) -> dict[str, str]:
    result = {}
    for item in fields:
        key, value = normalise_name(item.name), clean_value(item.value)
        if key and value: result[key] = value
    return result

def first(values: dict[str, str], *keys: str) -> str:
    return next((values[k].strip() for k in keys if values.get(k, "").strip()), "")

def service_category(raw: str) -> str:
    value = raw.lower()
    if any(x in value for x in ("clean", "pulizia", "deep", "tenancy")): return "pulizia"
    if any(x in value for x in ("garden", "gardening", "verde")): return "gestione_del_verde"
    if any(x in value for x in ("clearance", "waste", "rifiuti", "rubbish")): return "gestione_rifiuti"
    if any(x in value for x in ("maintenance", "painting", "decorating", "repair", "manutenzione")): return "manutenzione"
    if "integrated" in value or "multiple" in value: return "servizio_integrato"
    return "altro"

def service_frequency(raw: str) -> str | None:
    value = raw.lower().replace("-", " ").strip()
    if not value: return None
    if any(x in value for x in ("one off", "once", "one time", "una tantum")): return "una_tantum"
    if "daily" in value or "giornal" in value: return "giornaliera"
    if "weekly" in value or "settiman" in value: return "settimanale"
    if "monthly" in value or "mensil" in value: return "mensile"
    if any(x in value for x in ("recurr", "regular", "custom", "personalizz")): return "personalizzata"
    return None

def to_hubspot_date(raw: str) -> str | None:
    if not raw: return None
    try:
        d = date.fromisoformat(raw[:10])
        return str(int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() * 1000))
    except ValueError: return None

def build_deal_properties(values: dict[str, str], conversion_id: str) -> dict[str, str]:
    service = first(values, "service_required", "service", "tipologia_di_intervento", "service_type")
    frequency = first(values, "service_frequency", "frequency", "frequenza_del_servizio")
    customer_type = first(values, "customer_type", "client_type")
    property_type = first(values, "property_type", "tipo_immobile")
    property_size = first(values, "property_size", "size", "dimensioni")
    description = first(values, "job_description", "message", "description", "details")
    postcode = first(values, "zip", "postcode", "postal_code")
    preferred_date = first(values, "preferred_date", "data_preferita", "data_prevista_di_avvio_del_servizio")
    first_name, last_name = first(values, "firstname", "first_name"), first(values, "lastname", "last_name")
    deal_name = f"Website enquiry {conversion_id}"
    lines = [
        f"Website form conversion: {conversion_id}",
        f"Customer: {' '.join(x for x in (first_name, last_name) if x)}",
        f"Customer type: {customer_type or 'Not provided'}",
        f"Service requested: {service or 'Not provided'}",
        f"Property type: {property_type or 'Not provided'}",
        f"Property size: {property_size or 'Not provided'}",
        f"Postcode: {postcode or 'Not provided'}",
        f"Preferred date: {preferred_date or 'Not provided'}",
        f"Service frequency: {frequency or 'Not provided'}",
        "Job description:", description or "Not provided"
    ]
    props = {"dealname": deal_name, "dealstage": "appointmentscheduled", "pipeline": "default",
             "description": "\n".join(lines)[:MAX_VALUE_LENGTH]}
    if service: props["tipologia_di_intervento"] = service_category(service)
    mapped_frequency = service_frequency(frequency)
    if mapped_frequency: props["frequenza_del_servizio"] = mapped_frequency
    date_value = to_hubspot_date(preferred_date)
    if date_value: props["data_prevista_di_avvio_del_servizio"] = date_value
    return props

async def upsert_deal_and_associate(client: httpx.AsyncClient, deal_props: dict[str, str],
                                   conversion_id: str, id_property: str, contact_id: str) -> tuple[str, bool]:
    # HubSpot's unique-property upsert is the atomic create-or-update primitive.
    first_created: bool | None = None
    deal_id: str | None = None
    for attempt in range(2):
        upserted = await hubspot_request(client, "POST",
            f"/crm/objects/{API_VERSION}/0-3/batch/upsert",
            json={"inputs": [{"id": conversion_id, "idProperty": id_property, "properties": deal_props}]})
        if upserted.get("status") != "COMPLETE":
            raise HTTPException(status_code=503, detail="CRM could not confirm the enquiry record; retry required")
        results = upserted.get("results") or []
        if len(results) != 1 or not results[0].get("id") or not isinstance(results[0].get("new"), bool):
            raise HTTPException(status_code=503, detail="CRM could not confirm the enquiry record; retry required")
        current_deal_id = str(results[0]["id"])
        if deal_id is not None and current_deal_id != deal_id:
            raise HTTPException(status_code=503, detail="CRM returned an inconsistent enquiry record; retry required")
        deal_id = current_deal_id
        if first_created is None:
            first_created = results[0]["new"]
        try:
            await hubspot_request(client, "PUT",
                f"/crm/objects/{API_VERSION}/deals/{deal_id}/associations/default/contacts/{contact_id}")
            return deal_id, first_created
        except HTTPException:
            if attempt == 1:
                raise
            # Re-upsert the same unique conversion key, then retry the association once.
    raise HTTPException(status_code=503, detail="CRM could not confirm the enquiry association; retry required")


async def hubspot_request(client: httpx.AsyncClient, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
    token = os.getenv("HUBSPOT_SERVICE_KEY", "").strip()
    if not token: raise HTTPException(status_code=503, detail="CRM integration is not configured")
    try:
        response = await client.request(method, f"{HUBSPOT_BASE}{path}",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, **kwargs)
    except (httpx.TimeoutException, httpx.TransportError):
        logger.error("HubSpot API transport failure method=%s path=%s", method, path)
        raise HTTPException(status_code=503, detail="CRM is temporarily unavailable; retry required")
    if response.status_code >= 400:
        logger.error("HubSpot API error status=%s path=%s", response.status_code, path)
        if response.status_code == 404: raise HTTPException(status_code=404, detail="CRM record not found")
        if response.status_code in (401, 403): raise HTTPException(status_code=502, detail="CRM authorization failed")
        if response.status_code == 400:
            # Only classify documented HubSpot validation errors as client/data validation.
            # The same helper serves reads, writes and associations, so not every 400 is
            # evidence of a missing required Deal property. Never expose upstream details.
            try:
                error_payload = response.json()
            except (ValueError, TypeError):
                error_payload = None
            if isinstance(error_payload, dict) and error_payload.get("category") == "VALIDATION_ERROR":
                raise HTTPException(status_code=422,
                                    detail="CRM rejected the enquiry data; check the submitted values and portal validation rules")
            raise HTTPException(status_code=502, detail="CRM rejected the request")
        if response.status_code == 429: raise HTTPException(status_code=503, detail="CRM is temporarily rate limited")
        raise HTTPException(status_code=502, detail="CRM could not save the enquiry")
    if response.status_code == 204 or not response.content: return {}
    try:
        result = response.json()
    except ValueError:
        logger.error("HubSpot API returned invalid JSON method=%s path=%s", method, path)
        raise HTTPException(status_code=502, detail="CRM returned an invalid response")
    if not isinstance(result, dict):
        logger.error("HubSpot API returned an unexpected response type method=%s path=%s", method, path)
        raise HTTPException(status_code=502, detail="CRM returned an invalid response")
    return result

@app.middleware("http")
async def limit_intake_body(request: Request, call_next):
    if request.url.path == "/api/hubspot/form-submission" and request.method == "POST":
        raw_length = request.headers.get("content-length")
        if raw_length is None:
            return JSONResponse(status_code=411, content={"detail": "Content-Length is required"})
        try:
            declared_length = int(raw_length)
        except ValueError:
            return JSONResponse(status_code=400, content={"detail": "Invalid content length"})
        if declared_length < 0:
            return JSONResponse(status_code=400, content={"detail": "Invalid content length"})
        if declared_length > MAX_REQUEST_BODY_BYTES:
            return JSONResponse(status_code=413, content={"detail": "Request body is too large"})
        body = await request.body()
        if len(body) != declared_length:
            return JSONResponse(status_code=400, content={"detail": "Content length mismatch"})
    return await call_next(request)

@app.get("/security-config")
async def security_config():
    sitekey = os.getenv("TURNSTILE_SITE_KEY", "").strip()
    if not sitekey:
        raise HTTPException(status_code=503, detail="Anti-spam verification is not configured")
    return {"sitekey": sitekey, "action": TURNSTILE_ACTION}

@app.get("/healthz")
async def healthz(): return {"status": "ok", "service": "lps-hubspot-intake"}

@app.get("/readyz")
async def readyz():
    if not os.getenv("HUBSPOT_SERVICE_KEY", "").strip():
        raise HTTPException(status_code=503, detail="CRM integration is not configured")
    if not os.getenv("TURNSTILE_SITE_KEY", "").strip() or not os.getenv("TURNSTILE_SECRET_KEY", "").strip():
        raise HTTPException(status_code=503, detail="Anti-spam verification is not configured")
    return {"status": "ready"}

@app.post("/api/hubspot/form-submission")
async def receive_submission(payload: Submission, request: Request):
    if request.headers.get("origin", "") != ALLOWED_ORIGIN:
        raise HTTPException(status_code=403, detail="Origin not allowed")
    if payload.formId != FORM_ID: raise HTTPException(status_code=404, detail="Unknown form")
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,100}", payload.conversionId):
        raise HTTPException(status_code=422, detail="Invalid conversion identifier")
    await enforce_rate_limit(request)
    await verify_turnstile(payload.turnstileToken)
    values = parse_fields(payload.fields)
    email = first(values, "email").lower()
    if not email or "@" not in email or len(email) > 254:
        raise HTTPException(status_code=422, detail="A valid email address is required")
    deal_props = build_deal_properties(values, payload.conversionId)
    # This property must first exist in HubSpot as a unique-value Deal property.
    id_property = os.getenv("HUBSPOT_DEAL_IDEMPOTENCY_PROPERTY", "lps_conversion_id").strip()
    if not id_property:
        raise HTTPException(status_code=503, detail="CRM idempotency property is not configured")
    deal_props[id_property] = payload.conversionId
    request_id = str(uuid4())
    async with submission_lock:
        async with httpx.AsyncClient(timeout=httpx.Timeout(12.0, connect=5.0)) as client:
            # Native HubSpot V4 submission creates/updates the contact first. Read it; do not overwrite it here.
            encoded_email = quote(email, safe="")
            contact = None
            for attempt in range(4):
                try:
                    contact = await hubspot_request(client, "GET",
                        f"/crm/objects/{API_VERSION}/contacts/{encoded_email}",
                        params={"idProperty": "email", "properties": "email,firstname,lastname"})
                    break
                except HTTPException as exc:
                    if exc.status_code != 404 or attempt == 3: raise
                    await asyncio.sleep(0.5 * (attempt + 1))
            if not contact or not contact.get("id"):
                raise HTTPException(status_code=503, detail="Contact is not yet available in CRM; retry required")
            deal_id, created_new = await upsert_deal_and_associate(
                client, deal_props, payload.conversionId, id_property, str(contact["id"]))
            logger.info("Enquiry recorded request_id=%s deal_id=%s", request_id, deal_id)
            return {"status": "ok", "duplicate": not created_new, "requestId": request_id}
