from app import db
from app.models import BatterSeasonStats, Player, Team


def test_player_comparison_shows_two_batters_stats(client, app):
    with app.app_context():
        team = Team(name="Comparison Test Team")

        judge = Player(
            name="Aaron Judge",
            position="OF",
            team=team,
        )
        soto = Player(
            name="Juan Soto",
            position="OF",
            team=team,
        )

        db.session.add_all([judge, soto])
        db.session.flush()

        judge_stats = BatterSeasonStats(
            player=judge,
            season=2025,
            batting_average=0.322,
            home_runs=53,
            runs_batted_in=114,
        )
        soto_stats = BatterSeasonStats(
            player=soto,
            season=2025,
            batting_average=0.263,
            home_runs=43,
            runs_batted_in=105,
        )

        db.session.add_all([judge_stats, soto_stats])
        db.session.commit()

        judge_id = judge.id
        soto_id = soto.id

    response = client.get(
        "/players/compare",
        query_string={
            "player1": judge_id,
            "player2": soto_id,
        },
    )

    assert response.status_code == 200
    assert b"Aaron Judge" in response.data
    assert b"Juan Soto" in response.data
    assert b"53" in response.data
    assert b"43" in response.data


def test_player_comparison_page_offers_players_to_select(client, app):
    with app.app_context():
        team = Team(name="Comparison Picker Test Team")
        judge = Player(
            name="Aaron Judge",
            position="OF",
            team=team,
        )
        soto = Player(
            name="Juan Soto",
            position="OF",
            team=team,
        )

        db.session.add_all([judge, soto])
        db.session.commit()

    response = client.get("/players/compare")

    assert response.status_code == 200
    assert b"Player Comparison" in response.data
    assert b"Aaron Judge" in response.data
    assert b'name="player1"' in response.data
    assert b'name="player2"' in response.data


def test_players_page_links_to_comparison_page(client):
    response = client.get("/players")

    assert response.status_code == 200
    assert b"Compare players" in response.data
    assert b'href="/players/compare"' in response.data