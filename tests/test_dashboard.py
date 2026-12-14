from app import db
from app.models import Player, RosterEntry, Team, User


from app import db
from app.models import Player, RosterEntry, Team, User


def test_dashboard_shows_roster_summary_and_position_coverage(client, app):
    client.post(
        "/sign-up",
        data={
            "email": "dashboard-test@example.com",
            "firstName": "Dashboard Tester",
            "password1": "practice-password",
            "password2": "practice-password",
        },
    )

    with app.app_context():
        user = User.query.filter_by(
            email="dashboard-test@example.com"
        ).first()

        team = Team(name="Dashboard Test Team")
        outfielder = Player(
            name="Dashboard Test Outfielder",
            position="OF",
            team=team,
        )
        pitcher = Player(
            name="Dashboard Test Pitcher",
            position="SP",
            team=team,
        )

        db.session.add_all([outfielder, pitcher])
        db.session.flush()

        db.session.add_all(
            [
                RosterEntry(user=user, player=outfielder),
                RosterEntry(user=user, player=pitcher),
            ]
        )
        db.session.commit()

    response = client.get("/")

    assert response.status_code == 200
    assert b"My Dashboard" in response.data
    assert b"Roster size" in response.data
    assert b"Hitters" in response.data
    assert b"Pitchers" in response.data
    assert b"Dashboard Test Outfielder" in response.data
    assert b"Dashboard Test Pitcher" in response.data
    assert b"Positions with no rostered players" in response.data
    assert b"Not represented" in response.data
    assert b"2 players" in response.data
    assert b"1 hitter" in response.data
    assert b"1 pitcher" in response.data