def test_home_page_shows_for_guest_user(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Welcome to Fantasy Baseball" in response.data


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





