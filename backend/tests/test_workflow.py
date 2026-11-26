import pytest

from app.services.seed import SeedValidationError, _read_sources, _validate


def _token(client, username="operator", password="operator"):
    response = client.post("/api/v1/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def _seed(client, token):
    response = client.post("/api/v1/seed/import", headers=_headers(token))
    assert response.status_code == 200, response.text
    return response.json()


def test_seed_is_idempotent_and_facts_are_data_derived(client):
    token = _token(client)
    first = _seed(client, token)
    second = _seed(client, token)
    assert first["records"] == second["records"]
    assert first["exceptions_created"] == second["exceptions_created"] == 3

    exceptions = client.get("/api/v1/exceptions", headers=_headers(token)).json()["items"]
    stock = next(item for item in exceptions if item["type"] == "STOCK_SHORTAGE")
    assert stock["rule_id"] == "stock_shortage.v1"
    assert stock["updated_at"]
    assert stock["calculation"]["available"] == 18
    assert stock["calculation"]["open_demand"] == 42
    assert stock["calculation"]["shortage"] == 24
    assert {row["order_id"] for row in stock["calculation"]["included_orders"]} == {"SO-5001", "SO-5002"}

    delay = next(item for item in exceptions if item["type"] == "SUPPLIER_DELAY")
    assert delay["rule_id"] == "supplier_delay.v1"
    assert delay["calculation"]["promised_arrival"] == "2026-11-26"
    assert delay["calculation"]["revised_eta"] == "2026-11-29"
    assert delay["calculation"]["date_source"] == "supplier_message:MSG-9001"
    message_evidence = next(row for row in delay["evidence"] if row["source_type"] == "supplier_message")
    assert message_evidence["metadata"]["received_at"].endswith("+00:00")

    invoice = next(item for item in exceptions if item["type"] == "INVOICE_MISMATCH")
    assert invoice["rule_id"] == "invoice_mismatch.v1"
    assert invoice["calculation"]["invoice_unit_price"] == "1250.00"
    assert invoice["calculation"]["po_unit_price"] == "1200.00"
    assert invoice["calculation"]["unit_price_variance"] == "50.00"
    assert invoice["calculation"]["pre_tax_price_variance"] == "6000.00"


def test_investigation_action_requires_operator_for_state_changes_and_is_idempotent(client):
    _seed(client, _token(client))
    viewer = _token(client, "viewer", "viewer")
    operator = _token(client)

    investigation = client.post(
        "/api/v1/investigations",
        headers=_headers(viewer),
        json={"question": "Which orders may be at risk?", "time_horizon_hours": 72},
    )
    assert investigation.status_code == 200
    result = investigation.json()
    assert result["agent_mode"] == "mock_agent_mode"
    assert {item["order_id"] for item in result["at_risk_orders"]} == {"SO-5001", "SO-5002"}
    source_ids = {
        evidence["evidence_id"]
        for exception in client.get("/api/v1/exceptions", headers=_headers(operator)).json()["items"]
        for evidence in exception["evidence"]
    }
    assert all(set(finding["evidence_ids"]) <= source_ids for finding in result["findings"])
    assert client.get(
        f"/api/v1/investigations/{result['investigation_id']}", headers=_headers(viewer)
    ).json()["findings"]

    action_response = client.post(
        "/api/v1/actions",
        headers=_headers(viewer),
        json={
            "investigation_id": result["investigation_id"],
            "action_type": "DRAFT_SUPPLIER_EMAIL",
            "target_ref": "SUP-001",
            "payload": {"subject": "Confirm revised ETA", "body": "Please confirm."},
            "created_by": "forged-actor",
        },
    )
    assert action_response.status_code == 200
    action = action_response.json()
    assert action["created_by"] == "viewer"
    denied = client.post(
        f"/api/v1/actions/{action['action_id']}/decision",
        headers=_headers(viewer),
        json={"decision": "approve"},
    )
    assert denied.status_code == 403
    assert client.post(
        f"/api/v1/actions/{action['action_id']}/execute", headers=_headers(operator)
    ).status_code == 409

    decision_url = f"/api/v1/actions/{action['action_id']}/decision"
    approved = client.post(decision_url, headers=_headers(operator), json={"decision": "approve"})
    assert approved.status_code == 200
    assert client.post(decision_url, headers=_headers(operator), json={"decision": "approve"}).json()["status"] == "approved"
    execute_url = f"/api/v1/actions/{action['action_id']}/execute"
    executed = client.post(execute_url, headers=_headers(operator))
    again = client.post(execute_url, headers=_headers(operator))
    assert executed.json()["status"] == "executed"
    assert again.json()["execution_result"] == executed.json()["execution_result"]
    assert again.json()["execution_result"]["mode"] == "sandbox"

    logs = client.get(
        "/api/v1/audit-logs",
        headers=_headers(operator),
        params={"action_id": action["action_id"]},
    ).json()["items"]
    assert [row["event_type"] for row in reversed(logs)] == [
        "ACTION_PROPOSED", "ACTION_APPROVED", "ACTION_EXECUTED"
    ]


def test_health_and_seed_auth(client):
    assert client.get("/health").json() == {
        "status": "ok",
        "service": "opsbridge-api",
        "version": "0.1.0",
    }
    assert client.get("/api/v1/health").status_code == 200
    viewer = _token(client, "viewer", "viewer")
    assert client.post("/api/v1/seed/import", headers=_headers(viewer)).status_code == 403
    assert client.get("/api/v1/exceptions").status_code == 401


def test_rejected_action_cannot_be_executed(client):
    viewer = _token(client, "viewer", "viewer")
    operator = _token(client)
    action = client.post(
        "/api/v1/actions",
        headers=_headers(viewer),
        json={"action_type": "CREATE_FOLLOWUP_TASK", "payload": {"description": "Check PO"}},
    ).json()
    url = f"/api/v1/actions/{action['action_id']}/decision"
    rejected = client.post(url, headers=_headers(operator), json={"decision": "reject"})
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    assert client.post(
        f"/api/v1/actions/{action['action_id']}/execute", headers=_headers(operator)
    ).status_code == 409


def test_ingestion_alias_and_overview_contract(client):
    token = _token(client)
    imported = client.post("/api/v1/ingestion/import", headers=_headers(token))
    assert imported.status_code == 200
    assert imported.json()["exceptions_created"] == 3

    overview = client.get("/api/v1/overview", headers=_headers(token))
    assert overview.status_code == 200
    data = overview.json()
    assert data["open_exceptions"] == 3
    assert data["at_risk_orders"] == 2
    assert data["recent_activity"]
    supplier = next(row for row in data["supplier_performance"] if row["supplier_id"] == "SUP-001")
    assert supplier["delayed_purchase_orders"] == 1
    assert "historical on-time rate is not available" in supplier["performance_basis"]


def test_seed_validation_rejects_foreign_key_orphans():
    data = _read_sources()
    data["purchase_orders.csv"][0]["supplier_id"] = "SUP-DOES-NOT-EXIST"
    with pytest.raises(SeedValidationError, match="unknown supplier_id"):
        _validate(data)
