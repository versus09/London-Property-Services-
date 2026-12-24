# London Property Services — HubSpot intake backend

Receives the successful-submission event from the existing HubSpot Forms V4 embed and creates one associated HubSpot Deal. The native HubSpot form remains responsible for the form submission and contact creation/update.

## Render configuration
- Runtime: Python
- Root directory: `backend`
- Build: `pip install -r requirements.txt`
- Start: `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Health check: `/healthz`
- Required secret: `HUBSPOT_SERVICE_KEY` (set only in Render Environment; never commit it or expose it in browser code)
- Required CRM schema prerequisite for this branch's idempotent Deal flow: a Deal text property named `lps_conversion_id` with `hasUniqueValue: true`. It is not created automatically by this service. The property must exist before deploying this branch; otherwise HubSpot will reject the upsert.
- Optional: `ALLOWED_ORIGIN` (defaults to the production static-site origin)
- Required for intake: `TURNSTILE_SITE_KEY` (public widget key) and `TURNSTILE_SECRET_KEY` (private Siteverify secret; never expose in browser code)
- Optional: `TURNSTILE_EXPECTED_HOSTNAME` (defaults to `london-property-services.onrender.com`) and `TURNSTILE_ACTION` (defaults to `lps_enquiry`)

## Endpoints
- `GET /healthz`: process health.
- `GET /readyz`: verifies HubSpot and Turnstile configuration is present.
- `POST /api/hubspot/form-submission`: receives the form GUID, conversion ID and V4 field values.

## Data handling
HubSpot is the system of record. This service does not persist customer data on Render's filesystem or in a separate database. It retrieves the contact created by the native HubSpot form, creates a Deal associated with that contact, and stores the enquiry details in the Deal description plus existing Deal properties where values map to the portal's existing options.

The conversion ID is stored in the unique Deal property `lps_conversion_id`. The backend uses HubSpot's batch upsert endpoint to create or update exactly the Deal identified by that unique value, then applies the default Deal-to-Contact association with a PUT request. If association fails, a retry upserts the same Deal and retries the association. HubSpot's unique property is the cross-instance duplicate guard; the in-process lock remains useful to serialize contact lookup and local work but is not the uniqueness guarantee.

The Turnstile check occurs after HubSpot Forms V4 emits its successful-submission event. It protects the backend endpoint and Deal creation, but does not prevent HubSpot from creating/updating the Contact first. Enable HubSpot's native spam protection separately in the form settings before public rollout. The browser listener serializes the entire Turnstile-token/backend-forwarding/reset transaction to prevent concurrent submissions from sharing or resetting the same widget while another token is in use.

## Security
- Exact production origin is enforced by CORS and by the endpoint (additional browser-origin check, not authentication).
- A valid Cloudflare Turnstile token is mandatory and verified server-side; success, hostname and action must match.
- Intake requests require a Content-Length header and are limited to 64 KiB.
- Intake requests are limited to 10 per client address per 60 seconds in this single process. The visitor key is parsed and normalized from the single-address `CF-Connecting-IP` header; caller-supplied `X-Forwarded-For` is ignored. This depends on Render's documented managed Cloudflare edge being the only ingress path to the web service. If a direct-origin path, custom proxy, or Worker is introduced, authenticate that path before trusting visitor-IP headers; otherwise disable this IP-based key.
- Rate-limit buckets are periodically pruned and capped at 4,096 keys. At the cap, the least-recently-used bucket is evicted; this bounds memory but means per-IP throttling is a best-effort abuse control, not a hard global quota. Keep Turnstile as a separate mandatory control.
- If the expected `CF-Connecting-IP` value is absent or malformed, the endpoint fails closed with HTTP 503 instead of grouping visitors under the Render proxy address.
- Only the configured HubSpot form GUID is accepted.
- The Service Key is read from the server environment, never returned or logged.
- Request bodies and HubSpot error bodies are not logged.
- No payment-card or sensitive personal data is collected.
