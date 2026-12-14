from datetime import date
import pandas as pd

from app.models import Player
from scripts import import_lahman_sample as importer



def test_identify_table_keeps_player_biographical_fields(monkeypatch):
    lahman_people = pd.DataFrame(
        [
            {
                "playerID": "sample01",
                "nameFirst": "Sample",
                "nameLast": "Player",
                "bbrefID": "sample01",
                "birthYear": 1992,
                "birthMonth": 4,
                "birthDay": 26,
                "height": 79,
                "weight": 282,
                "bats": "L",
                "throws": "R",
            }
        ]
    )

    chadwick_players = pd.DataFrame(
        [
            {
                "key_bbref": "sample01",
                "key_mlbam": 123456,
            }
        ]
    )

    # Substitute tiny test data for the Lahman file and the online ID lookup
    monkeypatch.setattr(
        importer.pd,
        "read_csv",
        lambda _path: lahman_people,
    )
    monkeypatch.setattr(
        importer,
        "chadwick_register",
        lambda: chadwick_players,
    )

    identity = importer.load_identity_table()
    player = identity.loc["sample01"]

    assert player["birthYear"] == 1992
    assert player["birthMonth"] == 4
    assert player["birthDay"] == 26
    assert player["height"] == 79
    assert player["weight"] == 282
    assert player ["bats"] == "L"
    assert player["throws"] == "R"
    assert player["key_mlbam"] == 123456


def test_apply_import_saves_player_biographical_info(app):
    candidate = {
        "player_id": "sample01",
        "mlbam_id": 123456,
        "name": "Sample Player",
        "position": "OF",
        "team_name": "Sample Team",
        "birth_year": 1992,
        "birth_month": 4,
        "birth_day": 26,
        "height": 79,
        "weight": 282,
        "bats": "L",
        "throws": "R",
    }

    empty_stats_by_season = {
        season : pd.DataFrame(index=pd.Index([], name="playerID"))
        for season in importer.SEASONS
    }

    with app.app_context():
        importer.apply_import(
            {"sample01": candidate},
            empty_stats_by_season,
            empty_stats_by_season,
        )

        player = Player.query.filter_by(mlbam_id=123456).first()

        assert player is not None
        assert player.birth_date == date(1992, 4, 26)
        assert player.height_inches == 79
        assert player.weight_pounds == 282
        assert player.bats == "L"
        assert player.throws == "R"