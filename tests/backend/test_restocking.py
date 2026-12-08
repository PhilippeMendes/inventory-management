"""
Tests for the restocking endpoints:
- GET  /api/restocking/recommendations
- POST /api/restocking/orders
- GET  /api/restocking/orders
"""
from datetime import datetime

import pytest

import mock_data


@pytest.fixture(autouse=True)
def clear_submitted_orders():
    """Submitted orders live in memory; isolate each test."""
    mock_data.submitted_restock_orders.clear()
    yield
    mock_data.submitted_restock_orders.clear()


def get_recommendations(client, budget):
    response = client.get("/api/restocking/recommendations", params={"budget": budget})
    assert response.status_code == 200
    return response.json()


class TestRecommendations:
    def test_zero_budget_returns_no_items(self, client):
        data = get_recommendations(client, 0)
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["max_lead_time_days"] == 0

    def test_negative_budget_rejected(self, client):
        response = client.get("/api/restocking/recommendations", params={"budget": -1})
        assert response.status_code == 422

    @pytest.mark.parametrize("budget", [100, 1000, 5000, 12345.67, 1_000_000])
    def test_total_never_exceeds_budget(self, client, budget):
        data = get_recommendations(client, budget)
        assert data["total_cost"] <= budget
        assert data["remaining_budget"] == pytest.approx(budget - data["total_cost"], abs=0.01)
        assert data["total_cost"] == pytest.approx(sum(i["line_total"] for i in data["items"]), abs=0.01)

    def test_decreasing_and_covered_items_excluded(self, client):
        data = get_recommendations(client, 1_000_000)
        skus = {i["sku"] for i in data["items"]}
        assert "MTR-304" not in skus  # decreasing demand
        assert "PSU-501" not in skus  # stock already covers forecast
        assert all(i["trend"] != "decreasing" for i in data["items"])
        assert all(i["quantity"] >= 1 and i["gap"] > 0 for i in data["items"])

    def test_increasing_items_come_first(self, client):
        data = get_recommendations(client, 1_000_000)
        trends = [i["trend"] for i in data["items"]]
        assert trends == sorted(trends, key=lambda t: t != "increasing")

    def test_max_budget_covers_every_gap(self, client):
        data = get_recommendations(client, 0)
        full = get_recommendations(client, data["max_budget"])
        assert full["total_cost"] == pytest.approx(data["max_budget"], abs=0.01)
        assert all(i["quantity"] == i["gap"] for i in full["items"])

    def test_small_budget_gives_partial_quantity(self, client):
        data = get_recommendations(client, 100)
        assert len(data["items"]) >= 1
        first = data["items"][0]
        assert first["quantity"] < first["gap"]

    def test_max_lead_time_matches_items(self, client):
        data = get_recommendations(client, 20000)
        assert data["max_lead_time_days"] == max(i["lead_time_days"] for i in data["items"])


class TestCreateOrder:
    def test_happy_path(self, client):
        rec = get_recommendations(client, 5000)
        payload = {
            "budget": 5000,
            "items": [{"sku": i["sku"], "quantity": i["quantity"]} for i in rec["items"]],
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201
        order = response.json()

        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert order["total_value"] == pytest.approx(rec["total_cost"], abs=0.01)
        assert order["lead_time_days"] == rec["max_lead_time_days"]

        placed = datetime.fromisoformat(order["order_date"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert (expected - placed).days == order["lead_time_days"]

    def test_client_cannot_set_prices(self, client):
        rec = get_recommendations(client, 5000)
        item = rec["items"][0]
        payload = {
            "budget": 5000,
            "items": [{"sku": item["sku"], "quantity": 1, "unit_price": 0.01}],
        }
        order = client.post("/api/restocking/orders", json=payload).json()
        assert order["items"][0]["unit_price"] == item["unit_cost"]

    def test_unknown_sku_rejected(self, client):
        payload = {"budget": 5000, "items": [{"sku": "NOPE-000", "quantity": 1}]}
        assert client.post("/api/restocking/orders", json=payload).status_code == 400

    def test_excluded_sku_rejected(self, client):
        payload = {"budget": 100000, "items": [{"sku": "MTR-304", "quantity": 1}]}
        assert client.post("/api/restocking/orders", json=payload).status_code == 400

    @pytest.mark.parametrize("quantity", [0, -3])
    def test_invalid_quantity_rejected(self, client, quantity):
        rec = get_recommendations(client, 5000)
        payload = {"budget": 5000, "items": [{"sku": rec["items"][0]["sku"], "quantity": quantity}]}
        assert client.post("/api/restocking/orders", json=payload).status_code == 422

    def test_empty_items_rejected(self, client):
        assert client.post("/api/restocking/orders", json={"budget": 5000, "items": []}).status_code == 422

    def test_over_budget_rejected(self, client):
        rec = get_recommendations(client, 5000)
        item = rec["items"][0]
        payload = {"budget": 1, "items": [{"sku": item["sku"], "quantity": item["quantity"]}]}
        assert client.post("/api/restocking/orders", json=payload).status_code == 400
        assert client.get("/api/restocking/orders").json() == []

    def test_duplicate_sku_rejected(self, client):
        rec = get_recommendations(client, 5000)
        sku = rec["items"][0]["sku"]
        payload = {"budget": 5000, "items": [{"sku": sku, "quantity": 1}, {"sku": sku, "quantity": 1}]}
        assert client.post("/api/restocking/orders", json=payload).status_code == 400


class TestListOrders:
    def test_empty_by_default(self, client):
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_newest_first_and_separate_from_orders(self, client):
        rec = get_recommendations(client, 5000)
        sku = rec["items"][0]["sku"]
        before = len(client.get("/api/orders").json())
        for _ in range(2):
            client.post("/api/restocking/orders", json={"budget": 5000, "items": [{"sku": sku, "quantity": 1}]})

        listed = client.get("/api/restocking/orders").json()
        assert [o["id"] for o in listed] == ["2", "1"]
        assert len(client.get("/api/orders").json()) == before

    def test_demand_endpoint_still_works(self, client):
        data = client.get("/api/demand").json()
        assert len(data) == 9
        assert all("unit_cost" in d and "lead_time_days" in d for d in data)
