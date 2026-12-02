from fastapi.testclient import TestClient

from app.main import app, store

client = TestClient(app)


def setup_function() -> None:
    store._trips.clear()
    store._trip_seq = 0
    store._expense_seq = 0


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_trip_and_reject_non_positive_budget() -> None:
    ok_resp = client.post("/trips", json={"title": "Поездка в Москву", "budget": 25000})
    assert ok_resp.status_code == 201
    data = ok_resp.json()
    assert data["title"] == "Поездка в Москву"
    assert data["budget"] == 25000.0
    assert data["spent"] == 0.0
    assert data["remaining"] == 25000.0
    assert data["is_over_budget"] is False

    bad_resp = client.post("/trips", json={"title": "Ошибка", "budget": 0})
    assert bad_resp.status_code == 422

    neg_resp = client.post("/trips", json={"title": "Минус", "budget": -1000})
    assert neg_resp.status_code == 422


def test_expenses_over_budget_and_delete() -> None:
    trip_id = client.post("/trips", json={"title": "Выходные", "budget": 10000}).json()["id"]

    resp1 = client.post(
        f"/trips/{trip_id}/expenses",
        json={"title": "Билеты", "category": "transport", "amount": 6000},
    )
    assert resp1.status_code == 201
    assert resp1.json()["spent"] == 6000.0
    assert resp1.json()["remaining"] == 4000.0
    assert resp1.json()["is_over_budget"] is False

    resp2 = client.post(
        f"/trips/{trip_id}/expenses",
        json={"title": "Обед", "category": "food", "amount": 5500},
    )
    assert resp2.status_code == 201
    assert resp2.json()["spent"] == 11500.0
    assert resp2.json()["remaining"] == -1500.0
    assert resp2.json()["is_over_budget"] is True

    expense_id = resp2.json()["expenses"][1]["id"]
    del_resp = client.delete(f"/expenses/{expense_id}")
    assert del_resp.status_code == 204

    trip_after = client.get(f"/trips/{trip_id}").json()
    assert trip_after["spent"] == 6000.0
    assert trip_after["remaining"] == 4000.0
    assert trip_after["is_over_budget"] is False


def test_increase_budget_rules() -> None:
    trip_id = client.post("/trips", json={"title": "Поездка", "budget": 15000}).json()["id"]
    client.post(
        f"/trips/{trip_id}/expenses",
        json={"title": "Жильё", "category": "stay", "amount": 18000},
    )

    same_resp = client.patch(f"/trips/{trip_id}/budget", json={"new_budget": 15000})
    assert same_resp.status_code == 400

    lower_resp = client.patch(f"/trips/{trip_id}/budget", json={"new_budget": 12000})
    assert lower_resp.status_code == 400

    ok_resp = client.patch(f"/trips/{trip_id}/budget", json={"new_budget": 20000})
    assert ok_resp.status_code == 200
    assert ok_resp.json()["budget"] == 20000.0
    assert ok_resp.json()["remaining"] == 2000.0
    assert ok_resp.json()["is_over_budget"] is False