# AUDIT_REPORT.md

## Executive Summary
**Grade: C+**

Project Nook demonstrates a solid architectural foundation with a robust atomic storage engine ("The Vault") and a well-structured modern frontend. However, the system currently suffers from **Disconnect Logic Flaws** where implemented services (ACLs, Audit Logging) are not actually wired into the API routers. While the storage layer is secure against path traversal, the application is currently **unusable for collaboration** (Sharing) due to over-strict routing checks, and **vulnerable to CSRF** in the auth flow.

## Section 1: Static Code Analysis (Security & Quality)

### 1. Secret Management (CRITICAL)
- **Finding**: `backend/app/core/config.py` defaults `SECRET_KEY` to `"changethis"`.
- **Risk**: High. If deployed without explicit environment variables, sessions can be forged.
- **Remediation**: Remove the default value and raise a `ValueError` on startup if `SECRET_KEY` is missing or insufficient length.

### 2. Injection Vectors
- **SQL Injection**: **PASSED**. Uses SQLModel/SQLAlchemy correctly. No raw SQL found.
- **Path Traversal**: **PASSED**. `backend/app/services/storage.py` correctly uses `os.path.abspath` and explicitly checks that the resolved path starts with the vault base directory.
- **XSS**: **PASSED**. Frontend uses Svelte standard binding. Schedule-X handles rendering safely.

### 3. Content Security Policy (CSP)
- **Finding**: `backend/app/main.py` includes `'unsafe-inline'` and `'unsafe-eval'` in `script-src`.
- **Risk**: Low/Medium. Reduces protection against XSS.
- **Remediation**: Remove `'unsafe-eval'`. If `'unsafe-inline'` is needed for Svelte, use a Nonce-based policy.

## Section 2: Architectural & Logic Analysis

### 1. ACL Enforcement (The "Solid Wall" Flaw)
- **Finding**: `backend/app/api/routers/dav.py` strictly adheres to `if user.id != target_id: 403`.
- **Impact**: The sophisticated ACL service (`backend/app/services/acl.py`) and `Share` models are **never called**.
- **Result**: Sharing functionality is implemented in the database but **completely unreachable** in the API. User B cannot access User A's calendar even if a `Share` record exists.
- **Remediation**: Replace the manual ID check in `dav.py` with `await check_permission(...)` or the `RequirePermission` dependency.

### 2. Authentication & Session Management
- **Token Handling**: Good. Short-lived Access Tokens (30m) and HTTPOnly cookies.
- **CSRF / OIDC State**: **FAILED**.
    - `login_oidc` generates a `state` but does not store it (e.g., in a signed cookie).
    - `callback_oidc` does not receive or validate `state`.
    - **Risk**: An attacker can force a user to log in to the attacker's account.
- **Remediation**: Store a signed state cookie in `login` and verify it in `callback`.

### 3. Concurrency
- **File Locking**: **PASSED**. `storage.py` implements platform-specific locking (`msvcrt`/`fcntl`) and atomic `os.replace`.
- **Sync Integrity**: **WARNING**. No ETag (`ETag`, `If-Match`) support in `dav.py`. "Lost Updates" are possible if two clients sync rapidly.

## Section 3: Feature Verification

### 1. Audit Logging
- **Finding**: `backend/app/middleware/audit.py` exists but is **unused**.
- **Impact**: `auth.py` (Login) and `dav.py` (File Write) do not call `audit_logger`.
- **Result**: Zero visibility into security events. The "Keeper" phase promise is unfulfilled in practice.
- **Remediation**: Add `await audit_logger(...)` calls in `callback_oidc` and `dav_put`/`dav_delete`.

### 2. CalDAV Compliance
- **XML Structure**: Generally correct (checked in previous phases).
- **Discovery**: `/.well-known` endpoints redirects are present.

## Section 4: Test Coverage Gap Analysis

### Missing Happy Paths
- `auth.py`: No tests for `callback_oidc` logic (User creation from stub).

### Missing Edge Cases
- **Large Files**: No test for uploading a 2GB file to `dav_put`. (Potential RAM exhaustion as `await request.body()` loads fully into memory).
- **Malformed XML**: No test for sending garbage to `PROPFIND`.
- **Concurrent Shares**: No test verifying what happens when a Share is revoked while a user is syncing.

## Section 5: Recommendations
1.  **Wire up the ACLs**: Update `dav.py` to use `acl.py`.
2.  **Wire up the Audit Log**: Inject logging triggers in Auth and DAV.
3.  **Fix OIDC Security**: Implement State validation.
4.  **Enforce Config**: Remove default secrets.
5.  **Stream Uploads**: Modify `dav_put` to use `UploadFile` or stream processing instead of `await request.body()`.

**Status**: Audit Complete. Do not deploy until "Logic Flaws" are resolved.
