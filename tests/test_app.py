def test_home_page_loads(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Welcome to StatLine" in response.data