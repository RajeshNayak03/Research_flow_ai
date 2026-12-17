"""Account security: two-factor sign-in, audit log, quotas."""
from app import account, config, main
from conftest import signup


def _audit(client) -> list[str]:
    return [e["action"] for e in client.get("/api/v1/me/audit").json()["items"]]


def test_totp_matches_rfc_6238_test_vector():
    import base64
    secret = base64.b32encode(b"12345678901234567890").decode()
    assert account.totp(secret, 59) == "287082" and account.totp(secret, 1111111109) == "081804"


def test_two_factor_sign_in(client):
    main._failed_logins.clear()
    signup(client)
    secret = client.post("/api/v1/me/mfa/setup").json()["secret"]
    assert client.post("/api/v1/me/mfa/enable", json={"code": "000000"}).status_code == 400
    assert client.post("/api/v1/me/mfa/enable", json={"code": account.totp(secret)}).json() == {"mfa_enabled": True}
    client.post("/api/v1/auth/logout")
    creds = {"email": "a@x.com", "password": "password123"}
    assert client.post("/api/v1/auth/login", json=creds).status_code == 428  # password right, code needed
    assert client.post("/api/v1/auth/login", json=creds | {"code": "000000"}).status_code == 401
    r = client.post("/api/v1/auth/login", json=creds | {"code": account.totp(secret)})
    assert r.status_code == 200 and r.json()["mfa_enabled"] is True
    assert client.post("/api/v1/me/mfa/disable", json={"password": "password123", "code": "000000"}).status_code == 403
    assert client.post("/api/v1/me/mfa/disable", json={"password": "password123", "code": account.totp(secret)}).status_code == 200
    assert {"mfa.enabled", "mfa.disabled", "logout"} <= set(_audit(client))


def test_daily_quotas(client, monkeypatch):
    signup(client)
    pid = client.post("/api/v1/projects", json={"name": "P"}).json()["id"]
    monkeypatch.setattr(config, "QUOTA_RUNS_PER_DAY", 0)
    r = client.post("/api/v1/research", json={"project_id": pid, "question": "What is self attention?", "providers": ["web"]})
    assert r.status_code == 429 and "Daily limit of 0 research runs" in r.json()["detail"]
    monkeypatch.setattr(config, "QUOTA_CHATS_PER_DAY", 0)
    assert client.post("/api/v1/chat", json={"project_id": pid, "message": "hi there"}).status_code == 429
    monkeypatch.setattr(config, "QUOTA_UPLOAD_MB_PER_DAY", 0)
    r = client.post(f"/api/v1/projects/{pid}/documents/upload", files={"file": ("a.txt", b"hello world")})
    assert r.status_code == 429


def test_audit_records_deletions_and_privacy_changes(client):
    signup(client)
    pid = client.post("/api/v1/projects", json={"name": "Thesis"}).json()["id"]
    client.patch(f"/api/v1/projects/{pid}", json={"allow_cloud_for_documents": True})
    client.delete(f"/api/v1/projects/{pid}")
    items = client.get("/api/v1/me/audit").json()["items"]
    assert [(e["action"], e["detail"]) for e in items[:2]] == [("project.deleted", {"project": "Thesis"}),
                                                              ("privacy.cloud_allowed", {"project": "Thesis"})]
    assert client.get("/api/v1/me/export").json()["audit"][-1]["action"] == "account.exported"
