"""
Tests for tasks and purchase order API endpoints.
"""
import pytest

import mock_data


@pytest.fixture(autouse=True)
def reset_state():
    """Restore in-memory stores so tests stay independent."""
    original_pos = list(mock_data.purchase_orders)
    mock_data.tasks.clear()
    yield
    mock_data.tasks.clear()
    mock_data.purchase_orders[:] = original_pos


def valid_po(backlog_item_id="1", **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "ClearFlow Filters",
        "quantity": 350,
        "unit_cost": 11.2,
        "expected_delivery_date": "2026-01-15",
        "notes": "Rush order",
    }
    payload.update(overrides)
    return payload


class TestTasksEndpoints:
    """Test suite for task endpoints."""

    def test_get_tasks_initially_empty(self, client):
        """Test that the task list starts empty."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task."""
        response = client.post(
            "/api/tasks",
            json={"title": "Review shortages", "priority": "high", "dueDate": "2026-01-10"},
        )
        assert response.status_code == 201

        task = response.json()
        assert task["title"] == "Review shortages"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2026-01-10"
        assert task["status"] == "pending"
        assert task["id"]

    def test_get_tasks_newest_first(self, client):
        """Test that tasks are listed newest first."""
        for title in ("first", "second"):
            client.post("/api/tasks", json={"title": title, "dueDate": "2026-01-10"})

        titles = [t["title"] for t in client.get("/api/tasks").json()]
        assert titles == ["second", "first"]

    def test_create_task_invalid_priority(self, client):
        """Test that an unknown priority is rejected."""
        response = client.post(
            "/api/tasks",
            json={"title": "Bad", "priority": "urgent", "dueDate": "2026-01-10"},
        )
        assert response.status_code == 400

    def test_create_task_missing_title(self, client):
        """Test that a task without a title fails validation."""
        response = client.post("/api/tasks", json={"dueDate": "2026-01-10"})
        assert response.status_code == 422

    def test_toggle_task(self, client):
        """Test toggling a task between pending and completed."""
        task_id = client.post(
            "/api/tasks", json={"title": "Toggle me", "dueDate": "2026-01-10"}
        ).json()["id"]

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.json()["status"] == "pending"

    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist."""
        response = client.patch("/api/tasks/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_task(self, client):
        """Test deleting a task."""
        task_id = client.post(
            "/api/tasks", json={"title": "Delete me", "dueDate": "2026-01-10"}
        ).json()["id"]

        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert client.get("/api/tasks").json() == []

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    def test_create_purchase_order(self, client):
        """Test creating a purchase order for a backlog item."""
        response = client.post("/api/purchase-orders", json=valid_po())
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["backlog_item_id"] == "1"
        assert po["supplier_name"] == "ClearFlow Filters"
        assert po["quantity"] == 350
        assert abs(po["unit_cost"] - 11.2) < 0.01
        assert po["status"] == "Pending"
        assert po["notes"] == "Rush order"
        assert "created_date" in po

    def test_get_purchase_order_by_backlog_item(self, client):
        """Test fetching a purchase order by its backlog item ID."""
        created = client.post("/api/purchase-orders", json=valid_po("2")).json()

        response = client.get("/api/purchase-orders/2")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_get_nonexistent_purchase_order(self, client):
        """Test fetching a purchase order for a backlog item without one."""
        response = client.get("/api/purchase-orders/3")
        assert response.status_code == 404
        assert "no purchase order" in response.json()["detail"].lower()

    def test_backlog_reflects_purchase_order(self, client):
        """Test that /api/backlog exposes the new purchase order ID."""
        po = client.post("/api/purchase-orders", json=valid_po("1")).json()

        backlog = {b["id"]: b for b in client.get("/api/backlog").json()}
        assert backlog["1"]["has_purchase_order"] is True
        assert backlog["1"]["purchase_order_id"] == po["id"]
        assert backlog["2"]["has_purchase_order"] is False
        assert backlog["2"]["purchase_order_id"] is None

    def test_duplicate_purchase_order_rejected(self, client):
        """Test that a backlog item can only have one purchase order."""
        assert client.post("/api/purchase-orders", json=valid_po()).status_code == 201

        response = client.post("/api/purchase-orders", json=valid_po())
        assert response.status_code == 400
        assert "already exists" in response.json()["detail"].lower()

    def test_purchase_order_unknown_backlog_item(self, client):
        """Test creating a purchase order for a backlog item that doesn't exist."""
        response = client.post("/api/purchase-orders", json=valid_po("nonexistent-999"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize(
        "overrides",
        [
            {"quantity": 0},
            {"quantity": -5},
            {"unit_cost": 0},
            {"unit_cost": -1.5},
            {"supplier_name": ""},
        ],
    )
    def test_purchase_order_validation(self, client, overrides):
        """Test that invalid quantities, costs and suppliers fail validation."""
        response = client.post("/api/purchase-orders", json=valid_po(**overrides))
        assert response.status_code == 422

    def test_purchase_order_invalid_date(self, client):
        """Test that a malformed delivery date is rejected."""
        response = client.post(
            "/api/purchase-orders", json=valid_po(expected_delivery_date="15/01/2026")
        )
        assert response.status_code == 400
        assert "yyyy-mm-dd" in response.json()["detail"].lower()
