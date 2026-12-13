import uuid

ADMIN = {"actor_id": "admin-1"}
METER = {"field_name": "meter_number", "field_type": "NUMBER", "is_required": True}


def _biller(client, name="ElectroCo"):
    res = client.post("/api/admin/billers", json={"name": name, **ADMIN})
    assert res.status_code == 201
    return res.json()["biller_id"]


def _service(client, biller_id, **over):
    body = {
        "biller_id": biller_id, "name": "Electricity Bill", "min_amount": "5",
        "max_amount": "10000", "fields": [METER], **ADMIN, **over,
    }
    return client.post("/api/admin/services", json=body)


def test_admin_creates_biller_and_service_and_customer_reads_them(client):
    biller_id = _biller(client)
    created = _service(client, biller_id)
    assert created.status_code == 201
    service_id = created.json()["service_id"]
    assert created.json()["min_amount"] == "5.00"

    billers = client.get("/api/billers").json()
    assert [b["name"] for b in billers] == ["ElectroCo"]

    services = client.get(f"/api/billers/{biller_id}/services").json()
    assert [s["name"] for s in services] == ["Electricity Bill"]

    fields = client.get(f"/api/services/{service_id}/fields").json()
    assert fields[0]["field_name"] == "meter_number" and fields[0]["is_required"] is True


def test_edit_and_disable_biller(client):
    biller_id = _biller(client)
    renamed = client.put(f"/api/admin/billers/{biller_id}", json={"name": "ElectroCo EG", **ADMIN})
    assert renamed.status_code == 200 and renamed.json()["name"] == "ElectroCo EG"

    disabled = client.patch(
        f"/api/admin/billers/{biller_id}/disable", json={**ADMIN, "reason": "Contract ended"}
    )
    assert disabled.status_code == 200 and disabled.json()["status"] == "DISABLED"
    assert client.get("/api/billers").json() == []
    assert client.get(f"/api/billers/{biller_id}/services").status_code == 404
    again = client.patch(f"/api/admin/billers/{biller_id}/disable", json={**ADMIN, "reason": "x"})
    assert again.status_code == 409


def test_edit_and_disable_service(client):
    biller_id = _biller(client)
    service_id = _service(client, biller_id).json()["service_id"]
    edited = client.put(f"/api/admin/services/{service_id}", json={"max_amount": "2000", **ADMIN})
    assert edited.status_code == 200 and edited.json()["max_amount"] == "2000.00"

    disabled = client.patch(
        f"/api/admin/services/{service_id}/disable", json={**ADMIN, "reason": "Retired"}
    )
    assert disabled.status_code == 200
    assert client.get(f"/api/billers/{biller_id}/services").json() == []
    assert client.get(f"/api/services/{service_id}/fields").status_code == 404


def test_error_codes(client):
    biller_id = _biller(client)
    assert client.post("/api/admin/billers", json={"name": "ElectroCo", **ADMIN}).status_code == 409
    assert client.post("/api/admin/billers", json={"name": "", **ADMIN}).status_code == 422
    assert _service(client, str(uuid.uuid4())).status_code == 404
    assert _service(client, biller_id, min_amount="500", max_amount="100").status_code == 422
    assert _service(client, biller_id, max_amount="50000").status_code == 422
    assert _service(client, biller_id, fields=[{**METER, "field_type": "BLOB"}]).status_code == 422
    _service(client, biller_id)
    assert _service(client, biller_id).status_code == 409  # same name in the same biller
    assert client.get(f"/api/services/{uuid.uuid4()}/fields").status_code == 404
    unknown = client.put(f"/api/admin/billers/{uuid.uuid4()}", json={"name": "X", **ADMIN})
    assert unknown.status_code == 404


def test_admin_actions_need_an_actor_for_the_audit_log(client):
    assert client.post("/api/admin/billers", json={"name": "ElectroCo"}).status_code == 422
