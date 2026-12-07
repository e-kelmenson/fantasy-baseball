from datetime import date

from app import db
from app.models import BatterSeasonStats, PitcherSeasonStats, Player, Team


def test_players_page_searches_by_name(client, app): 
    with app.app_context():
        team = Team(name="Search Test Team")
        player1 = Player(name="Sample Player", position="OF", team=team)
        player2 = Player(name="Other Player", position="OF", team=team)
        
        db.session.add_all([player1, player2])
        db.session.commit()

    response = client.get(
        "/players",
        query_string={"search": "Sample"},
    )

    assert response.status_code == 200
    assert b"Sample Player" in response.data
    assert b"Other Player" not in response.data


def test_players_page_filters_by_position(client, app):
    with app.app_context():
            team = Team(name="Position Test Team")
            player1 = Player(name="Aaron Judge", position="OF", team=team)
            
            player2 = Player(name="Cam Schlittler", position="SP", team=team)

            db.session.add_all([player1, player2])
            db.session.commit()

    response = client.get(
        "/players",
        query_string={"position": "OF"},
    )

    assert response.status_code == 200
    assert b"Aaron Judge" in response.data
    assert b"Cam Schlittler" not in response.data


def test_players_page_combines_search_and_position_filters(client, app):
    with app.app_context():
        team = Team(name="Combined Filter Test Team")
        player1 = Player(name="Aaron Judge", position="OF", team=team)
        player2 = Player(name="Aaron Hicks", position="SP",team=team)

        db.session.add_all([player1, player2])
        db.session.commit()
    
    response = client.get(
        "/players",
        query_string={"search": "Aaron", "position": "OF"},
    )

    assert response.status_code == 200
    assert b"Aaron Judge" in response.data
    assert b"Aaron Hicks" not in response.data


def test_player_detail_page_shows_player_info(client, app):
    with app.app_context():
        team = Team(name="Detail Page Test Team")
        player = Player(
            name="Detail Page Player",
            position="OF",
            team=team,
        )
        db.session.add(player)
        db.session.commit()
        player_id = player.id

    response = client.get(f"/players/{player_id}")

    assert response.status_code == 200
    assert b"Detail Page Player" in response.data
    assert b"OF" in response.data
    assert b"Detail Page Test Team" in response.data


def test_player_detail_page_returns_404_for_missing_player(client):
    response = client.get("/players/999")

    assert response.status_code == 404


def test_players_page_links_to_player_detail(client, app):
    with app.app_context():
        team = Team(name="Player Link Test Team")
        player = Player(
            name="Player Link Test",
            position="SS",
            team=team,
        )
        db.session.add(player)
        db.session.commit()
        player_id = player.id

    response = client.get("/players")

    assert response.status_code == 200
    assert f'href="/players/{player_id}"'.encode() in response.data


def test_player_can_have_batting_stats_for_a_season(app):
    with app.app_context():
        team = Team(name="Stats Test Team")
        player = Player(
            name="Stats Test Player",
            position="OF",
            mlbam_id=123456,
            team=team,
        )
        stats = BatterSeasonStats(
            player=player,
            season=2025,
            plate_appearances=650,
            balls_in_play=400,
            batting_average=0.300,
            expected_batting_average=0.280,
            slugging_percentage=0.600,
            expected_slugging_percentage=0.550,
            woba=0.400,
            expected_woba=0.380,
        )

        db.session.add(stats)
        db.session.commit()

        assert stats.player.mlbam_id == 123456
        assert player.batting_stats[0].season == 2025
        assert player.batting_stats[0].expected_woba == 0.380


def test_player_detail_page_shows_batting_stats(client, app):
    with app.app_context():
        team = Team(name="Stats Detail Test Team")
        player = Player(
            name="Stats Detail Test Player",
            position="OF",
            mlbam_id=123456,
            team=team,
        )
        stats = BatterSeasonStats(
            player=player,
            season=2025,
            plate_appearances=650,
            balls_in_play=400,
            batting_average=0.300,
            expected_batting_average=0.280,
            slugging_percentage=0.600,
            expected_slugging_percentage=0.550,
            woba=0.400,
            expected_woba=0.380,
        )
        db.session.add(stats)
        db.session.commit()
        player_id = player.id

    response = client.get(f"/players/{player_id}")

    assert response.status_code == 200
    assert b"2025" in response.data
    assert b"650" in response.data
    assert b"0.300" in response.data
    assert b"0.280" in response.data
    assert b"0.380" in response.data


def test_player_detail_page_shows_pitching_stats(client, app):
    with app.app_context():
        team = Team(name="Pitching Stats Test Team")
        player = Player(
            name="Pitching Stats Test Player",
            position="SP",
            mlbam_id=123457,
            team=team
        )
        stats = PitcherSeasonStats(
            player=player,
            season=2026,
            plate_appearances_faced=894,
            balls_in_play_allowed=673,
            batting_average_allowed=0.248,
            expected_batting_average_allowed=0.250,
            slugging_percentage_allowed=0.389,
            expected_slugging_percentage_allowed=0.376,
            woba_allowed=0.306,
            expected_woba_allowed=0.301,
            era=3.87,
            expected_era=3.81,
        )
        db.session.add(stats)
        db.session.commit()
        player_id = player.id

    response = client.get(f"/players/{player_id}")

    assert response.status_code == 200
    assert b"Pitching stats by season" in response.data
    assert b"2026" in response.data
    assert b"3.87" in response.data
    assert b"3.81" in response.data


def test_players_page_shows_hitter_stats_in_a_table(client, app):
    with app.app_context():
        team = Team(name="Hitter Table Test Team")
        player = Player(
            name="Hitter Table Test Player",
            position="OF",
            team=team,
        )
        stats = BatterSeasonStats(
            player=player,
            season=2025,
            batting_average=0.300,
            home_runs=25,
            runs_batted_in=80,
            runs=70,
            stolen_bases=10,
            ops=0.900,
        )

        db.session.add_all([player, stats])
        db.session.commit()

    response = client.get(
        "/players",
        query_string={"player_type": "hitter", "season": 2025},
    )

    assert response.status_code == 200
    assert b"<table" in response.data
    assert b"Hitter Table Test Player" in response.data
    assert b"AVG" in response.data
    assert b"HR" in response.data
    assert b"0.300" in response.data
    assert b"25" in response.data


def test_players_page_shows_pitcher_stats_in_a_table(client, app):
    with app.app_context():
        team = Team(name="Pitcher Table Test Team")
        player = Player(
            name="Pitcher Table Test Player",
            position="SP",
            team=team,
        )
        stats = PitcherSeasonStats(
            player=player,
            season=2025,
            wins=12,
            losses=6, 
            strikeouts=180,
            era=3.50,
            whip=1.20,
        )

        db.session.add_all([player, stats])
        db.session.commit()

    response = client.get(
        "/players",
        query_string={"player_type": "pitcher", "season": 2025},
    )

    assert response.status_code == 200
    assert b"<table" in response.data
    assert b"Pitcher Table Test Player" in response.data
    assert b"SO" in response.data
    assert b"ERA" in response.data
    assert b"180" in response.data
    assert b"3.50" in response.data


def test_player_detail_page_shows_biographical_info(client, app):
    with app.app_context():
        team = Team(name="Biography Test Team")
        player = Player(
            name="Biography Test Player",
            position="OF",
            team=team,
            birth_date=date(1992, 4, 26),
            height_inches=79,
            weight_pounds=282,
            bats="L",
            throws="R",
        )
        db.session.add(player)
        db.session.commit()
        player_id = player.id

    response = client.get(f"/players/{player_id}")

    assert response.status_code == 200
    assert b"Born" in response.data
    assert b"April 26, 1992" in response.data
    assert b"Height" in response.data
    assert b"6 ft 7 in" in response.data
    assert b"282 lb" in response.data
    assert b"Bats" in response.data
    assert b"Left" in response.data
    assert b"Throws" in response.data
    assert b"Right" in response .data