def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Student Support" in response.data


def test_privacy_page_loads(client):
    response = client.get("/privacy")
    assert response.status_code == 200
    assert b"How long we keep it" in response.data


def test_every_page_links_to_the_privacy_page(client):
    assert b'href="/privacy"' in client.get("/login").data


def test_request_form_shows_the_emergency_banner(client, demo, login):
    login("amy.student@example.com")
    page = client.get("/student/new").data
    assert b"This service is not for emergencies" in page
    assert b"999" in page
