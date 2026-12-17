from app import db
from app.models import LineupEntry, Player, RosterEntry, Team, User



def sign_up(client, email="lineup-tester@example.com"):
    response = client.post(
        "/sign-up",
        data={
            "email": email,
            "firstName": "Lineup Tester",
            "password1": "test-password",
            "password2": "test-password",
        },
    )
    assert response.status_code == 302


def add_rostered_players(app, email, names):
    """Create players and add them to the named user's roster."""
    with app.app_context():
        user = User.query.filter_by(email=email).first()
        team = Team(name=f"{email} Test Team")
        db.session.add(team)
        db.session.flush()

        players = [
            Player(name=name, position="OF", team=team)
            for name in names
        ]
        db.session.add_all(players)
        db.session.flush()

        db.session.add_all(
            [
            RosterEntry(user=user, player=player)
             for player in players
            ]
        )
        db.session.commit()

        return [player.id for player in players]


def empty_lineup_form():
    """Represent the nine dropdowns, all left unassigned."""
    return {f"slot_{number}": "" for number in range(1, 10)}


def test_lineup_page_requires_login(client):
    response = client.get("/lineup")

    assert response.status_code == 302
    assert "/login" in response.location


def test_lineup_page_with_no_saved_lineup(client):
    sign_up(client)

    response = client.get("/lineup")

    assert response.status_code == 200
    assert b"No lineup set yet" in response.data
    assert b"0 out of 9 spots filled" in response.data
    assert b'name="slot_1"' in response.data
    assert b'name="slot_9"' in response.data


def test_user_can_save_a_partial_lineup(client, app):
    email = "partial-lineup@example.com"
    sign_up(client, email)
    player_ids = add_rostered_players(
        app,
        email,
        ["Lineup Player One", "Lineup Player Two"],
    )

    form_data = empty_lineup_form()
    form_data["slot_1"] = str(player_ids[0])
    form_data["slot_2"] = str(player_ids[1])

    response = client.post(
        "/lineup",
        data=form_data,
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Lineup Player One" in response.data
    assert b"Lineup Player Two" in response.data
    assert b"2 out of 9 spots filled" in response.data
    assert b"Open" in response.data


def test_lineup_rejects_same_player_in_multiple_slots(client, app):
    email = "duplicate-lineup@example.com"
    sign_up(client, email)
    player_ids = add_rostered_players(app, email, ["Only Player"])

    form_data = empty_lineup_form()
    form_data["slot_1"] = str(player_ids[0])
    form_data["slot_2"] = str(player_ids[0])

    response = client.post(
        "/lineup",
        data=form_data
    )

    assert response.status_code == 200
    assert b"Players can only be assigned to one slot." in response.data


def test_user_cannot_put_another_users_player_in_their_lineup(client, app):
    sign_up(client, "first-user@example.com")

    with app.app_context():
        other_user = User(
            email="other-user@example.com",
            first_name="Other User",
            password="unused-test-password",
        )
        team = Team(name="Other User Test Team")
        player = Player(
            name="Other User Player",
            position="OF",
            team=team,
        )
        db.session.add(RosterEntry(user=other_user, player=player))
        db.session.commit()
        other_player_id = player.id

    form_data = empty_lineup_form()
    form_data["slot_1"] = str(other_player_id)

    response = client.post("/lineup", data=form_data)

    assert response.status_code == 200
    assert b"Choose players from your roster only." in response.data


def test_removing_roster_player_clears_their_lineup_slot(client, app):
    email = "lineup-cleanup@example.com"

    sign_up(client, email)

    with app.app_context():
        user = User.query.filter_by(email=email).first()
        team = Team(name="Lineup Cleanup Test Team")
        player = Player(
            name="Lineup Cleanup Player",
            position="OF",
            team=team,
        )
        roster_entry = RosterEntry(user=user, player=player)
        db.session.add(roster_entry)
        db.session.flush()

        lineup_entry = LineupEntry(
            user_id=user.id,
            player_id=player.id,
            slot_number=1,
        )
        db.session.add(lineup_entry)
        db.session.commit()

        roster_entry_id = roster_entry.id
        player_id = player.id
        user_id = user.id

    remove_response = client.post(f"/roster/remove/{roster_entry_id}")
    assert remove_response.status_code == 302

    with app.app_context():
        remaining_assignments = LineupEntry.query.filter_by(
            user_id=user_id,
            player_id=player_id,
        ).count()

    assert remaining_assignments == 0


def test_sidebar_links_to_lineup(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Lineup" in response.data
    assert b'href="/lineup"' in response.data
