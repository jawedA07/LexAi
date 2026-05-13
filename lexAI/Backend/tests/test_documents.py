def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


def test_list_documents_empty(client):
    r = client.get("/api/documents/")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_upload_txt(client, tmp_path):
    content = b"This is a sample legal document. Plaintiff: John Doe. Defendant: Jane Smith."
    r = client.post(
        "/api/documents/upload",
        files={"file": ("sample.txt", content, "text/plain")},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["file_type"] == "txt"
    assert data["status"] in ("uploading", "processing", "ready")
