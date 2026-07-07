from io import BytesIO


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


def _create_item(client, headers, *, title="Attachment Item"):
    response = client.post(
        "/api/v1/inbox/items",
        headers=headers,
        json={
            "title": title,
            "raw_content": "Attachment target content",
            "source_type": "manual",
        },
    )
    assert response.status_code == 201
    return response.json()["data"]


def test_user_can_upload_list_get_and_delete_attachment(client):
    _, headers = _register_and_login(client, email="attach@example.com", username="attach_user")
    item = _create_item(client, headers)

    upload_response = client.post(
        f"/api/v1/inbox/items/{item['id']}/attachments",
        headers=headers,
        files={"file": ("bill.pdf", BytesIO(b"sample pdf content"), "application/pdf")},
    )

    assert upload_response.status_code == 201
    attachment = upload_response.json()["data"]
    attachment_id = attachment["id"]
    assert attachment["original_filename"] == "bill.pdf"
    assert attachment["file_type"] == "pdf"
    assert attachment["parse_status"] == "pending"
    assert "uploads/" in attachment["file_path"]

    list_response = client.get(f"/api/v1/inbox/items/{item['id']}/attachments", headers=headers)
    assert list_response.status_code == 200
    assert list_response.json()["data"][0]["id"] == attachment_id

    detail_response = client.get(f"/api/v1/attachments/{attachment_id}", headers=headers)
    assert detail_response.status_code == 200
    assert detail_response.json()["data"]["mime_type"] == "application/pdf"

    delete_response = client.delete(f"/api/v1/attachments/{attachment_id}", headers=headers)
    assert delete_response.status_code == 200
    assert delete_response.json()["message"] == "Attachment deleted successfully."

    missing_response = client.get(f"/api/v1/attachments/{attachment_id}", headers=headers)
    assert missing_response.status_code == 404


def test_attachment_permissions_and_admin_access(client):
    _, owner_headers = _register_and_login(client, email="owner-attach@example.com", username="owner_attach")
    _, other_headers = _register_and_login(client, email="other-attach@example.com", username="other_attach")
    admin_user, admin_headers = _register_and_login(client, email="admin-attach@example.com", username="admin_attach")
    item = _create_item(client, owner_headers, title="Private Attachment Item")

    db = client.app.state.testing_session_local()
    try:
        admin = db.query(client.app.state.user_model).filter_by(id=admin_user["id"]).one()
        admin.role = "admin"
        db.add(admin)
        db.commit()
    finally:
        db.close()

    upload_response = client.post(
        f"/api/v1/inbox/items/{item['id']}/attachments",
        headers=owner_headers,
        files={"file": ("photo.jpg", BytesIO(b"fake image bytes"), "image/jpeg")},
    )
    attachment_id = upload_response.json()["data"]["id"]

    forbidden_response = client.get(f"/api/v1/attachments/{attachment_id}", headers=other_headers)
    assert forbidden_response.status_code == 404

    admin_response = client.get(f"/api/v1/attachments/{attachment_id}", headers=admin_headers)
    assert admin_response.status_code == 200
    assert admin_response.json()["data"]["id"] == attachment_id


def test_attachment_upload_rejects_invalid_type_and_empty_file(client):
    _, headers = _register_and_login(client, email="invalid-attach@example.com", username="invalid_attach")
    item = _create_item(client, headers)

    invalid_type_response = client.post(
        f"/api/v1/inbox/items/{item['id']}/attachments",
        headers=headers,
        files={"file": ("notes.exe", BytesIO(b"fake exe"), "application/octet-stream")},
    )
    assert invalid_type_response.status_code == 400
    assert invalid_type_response.json()["detail"] == "File type is not supported."

    empty_response = client.post(
        f"/api/v1/inbox/items/{item['id']}/attachments",
        headers=headers,
        files={"file": ("empty.txt", BytesIO(b""), "text/plain")},
    )
    assert empty_response.status_code == 400
    assert empty_response.json()["detail"] == "File is empty."
