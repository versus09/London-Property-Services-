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

## Endpoints
- `GET /healthz`: process health.
- `GET /readyz`: verifies that the server secret is configured.
- `POST /api/hubspot/form-submission`: receives the form GUID, conversion ID and V4 field values.

## Data handling
HubSpot is the system of record. This service does not persist customer data on Render's filesystem or in a separate database. It retrieves the contact created by the native HubSpot form, creates a Deal associated with that contact, and stores the enquiry details in the Deal description plus existing Deal properties where values map to the portal's existing options.

The conversion ID is included in the Deal name and checked before creation. Requests are serialized within the single service instance to make retries idempotent. Do not scale to multiple instances without moving this lock to a shared store or adding a unique HubSpot property.

## Security
- Exact production origin is enforced by CORS and by the endpoint.
- Only the configured HubSpot form GUID is accepted.
- The Service Key is read from the server environment, never returned or logged.
- Request bodies and HubSpot error bodies are not logged.
- No payment-card or sensitive personal data is collected.
