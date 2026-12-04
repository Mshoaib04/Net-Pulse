# Hands-on 9: Authentication and Secure Coding

[Lab PDF](https://github.com/Kaleakash/cicso_testing_repo/blob/main/Phase%204%20Demos/Security/09_Capstone_Hands-on_9_NetPulse_Secure_Coding_Learner.pdf)

This is a copy of the secured `fastapi-react/` application. It has Argon2
password hashes, expiring JWTs, admin/viewer authorization and a login-protected
React dashboard. The separate Django application is unchanged. Copies do not
update one another automatically.

## Run

Follow the [project setup](../README.md), substituting `Handson_9` for
`fastapi-react` in paths. Install the frontend dependencies separately inside
`Handson_9/frontend`. Before using an existing local database, back it up with
SQLite's backup command. Copy `.env.example` to `.env` in this folder and set
private values for `JWT_SECRET_KEY`, `DEMO_ADMIN_PASSWORD` and
`DEMO_VIEWER_PASSWORD`; do not commit them. From this folder, run
`../.venv/bin/python -m scripts.seed_users` before starting the API.
Accounts are `admin` and `viewer`; the seed does not overwrite existing users.

The [security assessment](SECURITY_ASSESSMENT.md) describes the controls and
limitations. Local HTTP, no MFA, revocation, refresh tokens, password reset or
production rate limiting mean this remains a learning application.

## Evidence

Screenshots were captured from the secured application with isolated demo data:

- [Login](screenshots/01-login.png)
- [Admin dashboard](screenshots/02-admin-dashboard.png)
- [Viewer dashboard](screenshots/03-viewer-dashboard.png)
- [Live 401/403 checks](screenshots/04-api-permissions.png): the check results
  were added to the page for capture after making actual API requests.
- [Refresh requires login](screenshots/05-refresh-requires-login.png)
- [Verification report](screenshots/06-verification-report.png): generated
  from actual API checks, the user seed, pytest and frontend build output.
- [Mobile login](screenshots/07-mobile-login.png)
