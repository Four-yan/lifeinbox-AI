from app.models.user import User


def _register_and_login(client, *, email: str, username: str, password: str = "StrongPass123") -> tuple[dict, dict]:
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "password": password,
        },
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200
    token = login_response.json()["data"]["access_token"]
    return register_response.json()["data"], {"Authorization": f"Bearer {token}"}


def test_user_can_crud_and_archive_own_inbox_item(client):
    _, headers = _register_and_login(client, email="owner@example.com", username="owner_user")

    create_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "Water Bill July",
            "raw_content": "Pay before 2026-07-20",
            "source_type": "manual",
            "priority": "high",
        },
    )

    assert create_response.status_code == 201
    created_payload = create_response.json()
    assert created_payload["success"] is True
    item_id = created_payload["data"]["id"]
    assert created_payload["data"]["status"] == "processing"
    assert created_payload["data"]["source_type"] == "manual"

    detail_response = client.get(f"/api/v1/inbox/items/{item_id}", headers=headers)
    assert detail_response.status_code == 200
    assert detail_response.json()["data"]["title"] == "Water Bill July"

    update_response = client.put(
        f"/api/v1/inbox/items/{item_id}",
        headers=headers,
        json={
            "title": "Water Bill August",
            "priority": "medium",
            "status": "completed",
        },
    )
    assert update_response.status_code == 200
    assert update_response.json()["data"]["title"] == "Water Bill August"
    assert update_response.json()["data"]["priority"] == "medium"
    assert update_response.json()["data"]["status"] == "completed"

    archive_response = client.post(f"/api/v1/inbox/items/{item_id}/archive", headers=headers)
    assert archive_response.status_code == 200
    assert archive_response.json()["data"]["status"] == "archived"

    delete_response = client.delete(f"/api/v1/inbox/items/{item_id}", headers=headers)
    assert delete_response.status_code == 200
    assert delete_response.json()["message"] == "Inbox item deleted successfully."

    missing_response = client.get(f"/api/v1/inbox/items/{item_id}", headers=headers)
    assert missing_response.status_code == 404


def test_list_items_supports_filters_and_pagination(client):
    _, headers = _register_and_login(client, email="filters@example.com", username="filters_user")

    client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "Netflix Subscription",
            "raw_content": "Renews on 2026-07-18",
            "source_type": "manual",
            "item_type": "subscription",
            "priority": "low",
        },
    )
    client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "Passport Renewal Reminder",
            "raw_content": "Passport expires on 2026-08-01",
            "source_type": "upload",
            "item_type": "document",
            "priority": "high",
        },
    )

    list_response = client.get(
        "/api/v1/inbox/items",
        headers=headers,
        params={
            "keyword": "passport",
            "item_type": "document",
            "priority": "high",
            "page": 1,
            "page_size": 10,
        },
    )

    assert list_response.status_code == 200
    payload = list_response.json()["data"]
    assert payload["total"] == 1
    assert payload["items"][0]["title"] == "Passport Renewal Reminder"
    assert payload["page"] == 1
    assert payload["page_size"] == 10


def test_user_cannot_access_other_users_item_but_admin_can(client):
    _, owner_headers = _register_and_login(client, email="private-owner@example.com", username="private_owner")
    _, other_headers = _register_and_login(client, email="other@example.com", username="other_user")
    admin_user, admin_headers = _register_and_login(client, email="admin@example.com", username="admin_user")

    db = client.app.state.testing_session_local()
    try:
        admin = db.query(User).filter(User.id == admin_user["id"]).one()
        admin.role = "admin"
        db.add(admin)
        db.commit()
    finally:
        db.close()

    create_response = client.post(
        "/api/v1/inbox/items",
        headers=owner_headers,
        json={
            "title": "Private Contract",
            "raw_content": "Review before 2026-07-15",
            "source_type": "manual",
        },
    )
    item_id = create_response.json()["data"]["id"]

    forbidden_response = client.get(f"/api/v1/inbox/items/{item_id}", headers=other_headers)
    assert forbidden_response.status_code == 404

    admin_response = client.get(f"/api/v1/inbox/items/{item_id}", headers=admin_headers)
    assert admin_response.status_code == 200
    assert admin_response.json()["data"]["title"] == "Private Contract"


def test_list_items_treats_empty_query_strings_as_unset_filters(client):
    _, headers = _register_and_login(client, email="empty-filter@example.com", username="empty_filter")

    create_response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": "Bill item",
            "raw_content": "Pay before 2026-07-20",
            "source_type": "manual",
        },
    )
    assert create_response.status_code == 201

    list_response = client.get(
        "/api/v1/inbox/items",
        headers=headers,
        params={
            "keyword": "",
            "item_type": "",
            "status": "",
            "priority": "",
            "page": 1,
            "page_size": 10,
        },
    )

    assert list_response.status_code == 200
    payload = list_response.json()["data"]
    assert payload["total"] == 1
    assert payload["items"][0]["title"] == "Bill item"
