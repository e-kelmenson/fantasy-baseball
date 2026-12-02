import pandas as pd

from app import db
from app.models import PitcherSeasonStats, Player, Team
import scripts.import_pitching_stats as importer


def test_import_pitching_stats_creates_one_season_record(app, monkeypatch):
    mlbam_id = 123457
    season = 2026

    with app.app_context():
        team = Team(name="Pitcher Import Test Team")
        player = Player(
            name="Pitcher Import Test Player",
            position="SP",
            mlbam_id=mlbam_id,
            team=team,
        )
        db.session.add(player)
        db.session.commit()
        player_id = player.id

    statcast_rows = pd.DataFrame(
        [
            {
                "player_id": mlbam_id,
                "year": season,
                "pa": 894,
                "bip": 673,
                "ba": 0.248,
                "est_ba": 0.250,
                "slg": 0.389,
                "est_slg": 0.376,
                "woba": 0.306,
                "est_woba": 0.301,
                "era": 3.50,
                "xera": 3.81,
            }
        ]
    )

    baseball_reference_rows = pd.DataFrame(
        [
            {
                "mlbID": mlbam_id,
                "G": 30,
                "GS": 28,
                "W": 15,
                "L": 8,
                "SV": 0,
                "IP": 180.1,
                "H": 150,
                "ER": 70,
                "BB": 40,
                "SO": 200,
                "HR": 20,
                "ERA": 3.50,
                "WHIP": 1.05,
            }
        ]
    )

    bwar_rows = pd.DataFrame(
        [
            {
                "mlb_ID": mlbam_id,
                "year_ID": season,
                "IPouts": 541,
                "WAR": 4.2,
                "ERA_plus": 120.0,
            }
        ]
    )

    # Replace pybaseball's network calls with these small test dataframes.
    monkeypatch.setattr(
        importer,
        "statcast_pitcher_expected_stats",
        lambda year, minPA=1: statcast_rows,
    )
    monkeypatch.setattr(
        importer,
        "pitching_stats_bref",
        lambda year: baseball_reference_rows,
    )
    monkeypatch.setattr(
        importer, 
        "bwar_pitch",
        lambda return_all=True: bwar_rows,
    )

    with app.app_context():
        importer.import_pitching_stats(season)

        stats = PitcherSeasonStats.query.filter_by(
            player_id=player_id,
            season=season,
        ).one()

        assert stats.plate_appearances_faced == 894
        assert stats.expected_batting_average_allowed == 0.250
        assert stats.games_appeared == 30
        assert stats.games_started == 28
        assert stats.wins == 15
        assert stats.losses == 8
        assert stats.outs_pitched == 541
        assert stats.hits_allowed == 150
        assert stats.strikeouts == 200
        assert stats.era == 3.50
        assert stats.expected_era == 3.81
        assert stats.whip == 1.05
        assert stats.war == 4.2
        assert stats.era_plus == 120.0

        # A second import should update the existing row, not add a duplicate.
        importer.import_pitching_stats(season)

        record_count = PitcherSeasonStats.query.filter_by(
            player_id=player_id,
            season=season,
        ).count()

        assert record_count == 1