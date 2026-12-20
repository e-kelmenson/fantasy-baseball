import pytest
from app import create_app, db



@pytest.fixture()
def limited_client(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'limit.db'}",
            "WTF_CSRF_ENABLED": False,
            "RATELIMIT_ENABLED": True,
            "RATELIMIT_STORAGE_URI": "memory://",
        }
    )
    
    with app.app_context():
        db.create_all()

    yield app.test_client()

    with app.app_context():
        db.session.remove()
        db.drop_all()


def test_login_is_rate_limited(limited_client):
    data = {"email": "nobody@example.com", "password": "wrong-password"}

    for _ in range(10):
        response = limited_client.post("/login", data=data)
        assert response.status_code == 200

    response = limited_client.post("/login", data=data)
    assert response.status_code == 429


def test_home_page_shows_for_guest_user(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Welcome to StatLine" in response.data


def test_signup_logs_user_in(client):
    response = client.post(
        "/sign-up",
        data={
            "email": "learner@example.com",
            "firstName": "Learner",
            "password1": "practice-password",
            "password2": "practice-password",
        },
        follow_redirects = True,
    )

    assert response.status_code == 200
    assert b"My Dashboard" in response.data

    # The roster requires login, so we can also check that signup logged us in.
    roster_response = client.get("/roster")
    assert roster_response.status_code == 200


def test_signup_rejects_missing_fields(client):
    response = client.post("/sign-up", data={})

    assert response.status_code == 200
    assert b"Please fill out all fields." in response.data


def test_login_rejects_missing_password(client):
    response = client.post(
        "/login",
        data={
            "email": "learner@example.com",
        },
    )

    assert response.status_code == 200
    assert b"Please enter your email and password." in response.data


def test_logout_rejects_get(client):
    response = client.get("/logout")
    # The logout route should only accept POST requests, so we expect a redirect or method not allowed.
    assert response.status_code in (302, 405)


def test_signup_rejects_short_password(client):
    response = client.post(
        "/sign-up",
        data={
            "email": "short@example.com",
            "firstName": "Short",
            "password1": "short-pw",
            "password2": "short-pw",
        },
    )

    assert response.status_code == 200
    assert b"Password must be at least 10 characters" in response.data


def test_post_without_csrf_token_is_rejected(app):
    app.config["WTF_CSRF_ENABLED"] = True
    client = app.test_client()

    response = client.post(
        "/login",
        data={
            "email": "csrf@example.com",
            "password": "practice-pwd",
        }
    )

    assert response.status_code == 400

