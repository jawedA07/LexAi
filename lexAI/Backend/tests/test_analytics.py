def test_analytics_stats(client):
    r = client.get("/api/analytics/stats")
    assert r.status_code == 200
    d = r.json()
    assert "total_documents" in d
    assert "total_drafts" in d


def test_patterns_empty(client):
    r = client.get("/api/analytics/patterns")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
