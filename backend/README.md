# London Property Services — HubSpot intake backend

Receives the successful-submission event from the existing HubSpot Forms V4 embed and creates one associated HubSpot Deal. The native HubSpot form remains responsible for the form submission and contact creation/update.

## Render configuration
- Runtime: Python
- Root directory: `backend`
- Build: `pip install -r requirements.txt`
- Start: `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Health check: `/healthz`
- Required secret: `HUBSPOT_SERVICE_KEY` (set only in Render Environment; never commit it or expose it in browser code)
- Optional: `ALLOWED_ORIGIN` (defaults to the production static-site origin)
- Required for intake: `TURNSTILE_SITE_KEY` (public widget key) and `TURNSTILE_SECRET_KEY` (private Siteverify secret; never expose in browser code)
- Optional: `TURNSTILE_EXPECTED_HOSTNAME` (defaults to `london-property-services.onrender.com`) and `TURNSTILE_ACTION` (defaults to `lps_enquiry`)

## Endpoints
- `GET /healthz`: process health.
- `GET /readyz`: verifies HubSpot and Turnstile configuration is present.
- `POST /api/hubspot/form-submission`: receives the form GUID, conversion ID and V4 field values.

## Data handling
HubSpot is the system of record. This service does not persist customer data on Render's filesystem or in a separate database. It retrieves the contact created by the native HubSpot form, creates a Deal associated with that contact, and stores the enquiry details in the Deal description plus existing Deal properties where values map to the portal's existing options.

The conversion ID is included in the Deal name and checked before creation. Requests are serialized within the single service instance to make retries idempotent. Do not scale to multiple instances without moving this lock to a shared store or adding a unique HubSpot property.

The Turnstile check occurs after HubSpot Forms V4 emits its successful-submission event. It protects the backend endpoint and Deal creation, but does not prevent HubSpot from creating/updating the Contact first. Enable HubSpot's native spam protection separately in the form settings before public rollout.

## Security
- Exact production origin is enforced by CORS and by the endpoint (additional browser-origin check, not authentication).
- A valid Cloudflare Turnstile token is mandatory and verified server-side; success, hostname and action must match.
- Intake requests require a Content-Length header and are limited to 64 KiB.
- Intake requests are limited to 10 per client address per 60 seconds in this single process.
- Only the configured HubSpot form GUID is accepted.
- The Service Key is read from the server environment, never returned or logged.
- Request bodies and HubSpot error bodies are not logged.
- No payment-card or sensitive personal data is collected.
