from app import db
from app.models import Player, Team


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
         "players",
         query_string={"position": "OF"},
    )

    assert response.status_code == 200
    assert b"Aaron Judge" in response.data
    assert b"Cam Schlittler" not in response.data


def test_roster_page_search_and_filter(client, app):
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