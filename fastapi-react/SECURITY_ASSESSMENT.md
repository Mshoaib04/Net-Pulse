# Security assessment

The original Hands-on 1–7 API had no authentication or authorization. Hands-on 9
adds the following controls to the FastAPI/React application; the independent
Django project is unchanged.

| Area | Assessment |
| --- | --- |
| Authentication | Argon2 password hashes and 30-minute HS256 tokens; generic login errors and dummy verification for unknown users. |
| Authorization | Active users and their current roles are loaded from SQLite on each request. Reads require a user; device creation and status updates require an admin. |
| Validation | Pydantic validates request data; validation errors do not echo submitted values. |
| SQL queries | SQLAlchemy expressions use parameterized values. |
| XSS | React escapes rendered values; no unsafe HTML rendering is used. |
| Errors and logging | Server errors are generic; structured logs omit request bodies and sensitive top-level fields are redacted. Avoid logging sensitive nested data. |
| Secrets | `.env` is ignored. The signing key and demo passwords must be supplied locally. An absent key is generated in memory and changes on restart. |
| CORS and headers | Explicit localhost frontend origins and needed methods/headers; `nosniff`, `DENY`, and `strict-origin-when-cross-origin`. |

This is a local learning application, not a production security deployment.
Local HTTP does not protect credentials or tokens in transit. HTTPS, a shared
managed signing secret, monitoring, production rate limiting, MFA, password
reset, token revocation and refresh mechanisms remain outside this lab.
Browser-held tokens are memory-only; refresh or restart requires sign-in.
