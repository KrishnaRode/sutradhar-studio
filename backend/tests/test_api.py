"""API + service smoke tests that do not require Ollama."""

from __future__ import annotations


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_project_lifecycle(client):
    r = client.post("/api/projects", json={"name": "Test Project", "requirement": "Do a thing"})
    assert r.status_code == 201
    spec = r.json()
    pid = spec["id"]
    assert spec["meta"]["slug"] == "test-project"

    # add a trigger + output and connect them
    t = client.post(f"/api/projects/{pid}/concepts",
                    json={"type": "trigger", "name": "start", "payload": {"kind": "manual"}})
    assert t.status_code == 200
    trigger_id = t.json()["concepts"]["triggers"][0]["id"]

    o = client.post(f"/api/projects/{pid}/concepts",
                    json={"type": "output", "name": "result", "payload": {"format": "json"}})
    output_id = o.json()["concepts"]["outputs"][0]["id"]

    conn = client.post(f"/api/projects/{pid}/connections",
                       json={"source": trigger_id, "target": output_id})
    assert conn.status_code == 200
    assert len(conn.json()["connections"]) == 1

    # validate runs deterministically
    v = client.post(f"/api/projects/{pid}/validate")
    assert v.status_code == 200
    assert v.json()["status"] in ("ok", "warnings", "errors")

    # delete
    assert client.delete(f"/api/projects/{pid}").status_code == 204
    assert client.get(f"/api/projects/{pid}").status_code == 404


def test_invoice_template_builds_and_validates(client):
    r = client.post("/api/templates/invoice-approval/instantiate")
    assert r.status_code == 201
    spec = r.json()
    assert spec["concepts"]["workers"]
    assert spec["concepts"]["humans"]
    # The threshold is a Rule, not an AI worker — core product promise.
    rule_names = [x["name"] for x in spec["concepts"]["rules"]]
    assert "amount_threshold" in rule_names
    # ERP update is a high-risk skill requiring approval.
    erp = next(s for s in spec["concepts"]["skills"] if s["name"] == "erp_update")
    assert erp["risk"] == "high" and erp["requires_approval"] is True
    assert spec["validation"]["status"] in ("ok", "warnings")


def test_resume_screener_template_builds(client):
    r = client.post("/api/templates/resume-screener/instantiate")
    assert r.status_code == 201
    spec = r.json()
    assert spec["validation"]["status"] in ("ok", "warnings")
    # A file-upload trigger + an AI scorer + a deterministic ranker.
    assert any(t["kind"] == "file-upload" for t in spec["concepts"]["triggers"])
    workers = {w["name"]: w["worker_type"] for w in spec["concepts"]["workers"]}
    assert workers.get("candidate_scorer") == "ai"
    assert workers.get("ranker") == "deterministic"
    # Output is a CSV (regression: csv must be a valid OutputFormat).
    assert spec["concepts"]["outputs"][0]["format"] == "csv"


def test_receipt_scanner_template_builds(client):
    r = client.post("/api/templates/receipt-scanner/instantiate")
    assert r.status_code == 201
    spec = r.json()
    assert spec["validation"]["status"] in ("ok", "warnings")
    assert any(t["kind"] == "file-upload" for t in spec["concepts"]["triggers"])
    assert any(w["worker_type"] == "ai" for w in spec["concepts"]["workers"])  # vision extractor
    assert any("amount" in (rule["expression"] or "") for rule in spec["concepts"]["rules"])


def test_portable_spec_roundtrips(client):
    created = client.post("/api/templates/invoice-approval/instantiate").json()
    portable = client.get(f"/api/projects/{created['id']}/spec").json()
    imported = client.post("/api/projects/import", json=portable)
    assert imported.status_code == 201
    # Import must not clobber the original (fresh id).
    assert imported.json()["id"] != created["id"]


def test_settings_roundtrip(client):
    r = client.put("/api/settings", json={"patch": {"theme": "light"}})
    assert r.json()["theme"] == "light"
    assert client.get("/api/settings").json()["theme"] == "light"
