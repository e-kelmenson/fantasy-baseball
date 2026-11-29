import pandas as pd
from pybaseball import statcast_batter_expected_stats

from app import create_app, db
from app.models import BatterSeasonStats, Player


SEASON = 2025

STAT_COLUMNS = {
    "plate_appearances": "pa",
    "balls_in_play": "bip",
    "batting_average": "ba",
    "expected_batting_average": "est_ba",
    "slugging_percentage": "slg",
    "expected_slugging_percentage": "est_slg",
    "woba": "woba",
    "expected_woba": "est_woba",
}


def import_batting_stats(season):
    source_rows = statcast_batter_expected_stats(season, minPA=1)

    players_by_mlbam_id = {
        player.mlbam_id: player
        for player in Player.query.filter(Player.mlbam_id.isnot(None)).all()
    }

    existing_stats = {
        stats.player_id: stats
        for stats in BatterSeasonStats.query.filter_by(season=season).all()
    }

    inserted_count = 0
    updated_count = 0

    for _, row in source_rows.iterrows():
        mlbam_id = int(row["player_id"])
        player = players_by_mlbam_id.get(mlbam_id)

        if player is None:
            continue

        stats = existing_stats.get(player.id)

        if stats is None:
            stats = BatterSeasonStats(
                player=player,
                season=season,
            )
            db.session.add(stats)
            existing_stats[player.id] = stats
            inserted_count += 1
        else:
            updated_count += 1

        for model_field, source_field in STAT_COLUMNS.items():
            value = row[source_field]

            if pd.isna(value):
                value = None
            elif hasattr(value, "item"):
                value = value.item()

            setattr(stats, model_field, value)

    db.session.commit()

    print(
        f"Season {season}: added stats for {inserted_count} player(s), "
        f"updated stats for {updated_count} player(s)."
    )


def main():
    app = create_app()

    with app.app_context():
        import_batting_stats(SEASON)


if __name__ == "__main__":
    main()