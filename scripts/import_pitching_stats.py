import pandas as pd
from pybaseball import (
    bwar_pitch, 
    pitching_stats_bref,
    statcast_pitcher_expected_stats,
)

from app import create_app, db
from app.models import PitcherSeasonStats, Player


SEASON = 2026

STATCAST_FIELDS = {
    "plate_appearances_faced": "pa",
    "balls_in_play_allowed": "bip",
    "batting_average_allowed": "ba",
    "expected_batting_average_allowed": "est_ba",
    "slugging_percentage_allowed": "slg",
    "expected_slugging_percentage_allowed": "est_slg",
    "woba_allowed": "woba",
    "expected_woba_allowed": "est_woba",
    "expected_era": "xera",
}

BASEBALL_REFERENCE_FIELDS = {
    "games_appeared": "G",
    "games_started": "GS",
    "wins": "W",
    "losses": "L",
    "saves": "SV",
    "hits_allowed": "H",
    "earned_runs_allowed": "ER",
    "walks_allowed": "BB",
    "strikeouts": "SO",
    "home_runs_allowed": "HR",
    "era": "ERA",
    "whip": "WHIP",
}

INTEGER_FIELDS = {
    "plate_appearances_faced",
    "balls_in_play_allowed",
    "games_appeared",
    "games_started",
    "wins",
    "losses",
    "saves",
    "outs_pitched",
    "hits_allowed",
    "earned_runs_allowed",
    "walks_allowed",
    "strikeouts",
    "home_runs_allowed",
}


def clean_value(value):
    """Convert pandas missing values and NumPy values to regular Python values."""
    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        return value.item()

    return value


def index_rows_by_player(data, id_column, season_column=None, season=None):
    """Return source rows keyed by MLBAM ID, keeping only the requested season."""
    rows_by_player = {}

    for _, row in data.iterrows():
        mlbam_id = clean_value(row.get(id_column))

        if mlbam_id is None:
            continue

        if season_column is not None:
            row_season = clean_value(row.get(season_column))

            if row_season is None or int(row_season) != season:
                continue

        rows_by_player[int(mlbam_id)] = row

    return rows_by_player


def get_bwar_by_player(data, season):
    """Combine a pitcher's bWAR rows for the requested season."""
    bwar_by_player = {}

    # season_rows = index_rows_by_player(
    #     data,
    #     id_column="mlb_ID",
    #     season_column="year_ID",
    #     season=season,
    # )

    # Indexing keeps one row per player, so group rows directly here instead.
    for _, row in data.iterrows():
        mlbam_id = clean_value(row.get("mlb_ID"))
        row_season = clean_value(row.get("year_ID"))

        if mlbam_id is None or row_season is None:
            continue

        if int(row_season) != season:
            continue

        mlbam_id = int(mlbam_id)
        values = bwar_by_player.setdefault(
            mlbam_id,
            {
                "outs_pitched": 0,
                "war": 0.0,
                "war_found": False,
                "era_plus_total": 0.0,
                "era_plus_weight": 0,
            },
        )

        outs_pitched = clean_value(row.get("IPouts"))
        war = clean_value(row.get("WAR"))
        era_plus = clean_value(row.get("ERA_plus"))

        if outs_pitched is not None:
            values["outs_pitched"] += int(outs_pitched)

        if war is not None:
            values["war"] += float(war)
            values["war_found"] = True

        if era_plus is not None:
            weight = int(outs_pitched) if outs_pitched is not None else 1
            values["era_plus_total"] += float(era_plus) * weight
            values["era_plus_weight"] += weight

    for values in bwar_by_player.values():
        if values["era_plus_weight"]:
            values["era_plus"] = (
                values["era_plus_total"] / values["era_plus_weight"]
            )
        else:
            values["era_plus"] = None

        if not values["war_found"]:
            values["war"] = None

    return bwar_by_player


def import_pitching_stats(season):
    statcast_data = statcast_pitcher_expected_stats(season, minPA=1)
    baseball_reference_data = pitching_stats_bref(season)
    bwar_data = bwar_pitch(return_all=True)

    statcast_by_player = index_rows_by_player(
        statcast_data,
        id_column="player_id",
        season_column="year",
        season=season,
    )
    baseball_reference_by_player = index_rows_by_player(
        baseball_reference_data,
        id_column="mlbID",
    )
    bwar_by_player = get_bwar_by_player(bwar_data, season)

    players_by_mlbam_id = {
        player.mlbam_id: player
        for player in Player.query.filter(Player.mlbam_id.isnot(None)).all()
    }

    existing_stats = {
        stats.player_id: stats
        for stats in PitcherSeasonStats.query.filter_by(season=season).all()
    }

    all_source_ids = (
        set(statcast_by_player)
        | set(baseball_reference_by_player)
        | set(bwar_by_player)
    )

    added_count = 0
    updated_count = 0

    for mlbam_id in all_source_ids:
        player = players_by_mlbam_id.get(mlbam_id)

        # Skip source players that aren't in the app's player table.
        if player is None:
            continue

        stats = existing_stats.get(player.id)

        if stats is None:
            stats = PitcherSeasonStats(player=player, season=season)
            db.session.add(stats)
            existing_stats[player.id] = stats
            added_count += 1
        else:
            updated_count += 1

        for source_row, field_map in (
            (statcast_by_player.get(mlbam_id), STATCAST_FIELDS),
            (baseball_reference_by_player.get(mlbam_id), BASEBALL_REFERENCE_FIELDS),
        ):
            if source_row is None:
                continue

            for model_field, source_field in field_map.items():
                value = clean_value(source_row.get(source_field))

                if value is None:
                    continue

                if model_field in INTEGER_FIELDS:
                    value = int(value)

                setattr(stats, model_field, value)

        bwar_values = bwar_by_player.get(mlbam_id)

        if bwar_values is not None:
            stats.outs_pitched = bwar_values["outs_pitched"]
            stats.war = bwar_values["war"]
            stats.era_plus = bwar_values["era_plus"]

    db.session.commit()

    print(
        f"Season {season}: added stats for {added_count} pitcher(s), "
        f"updated stats for {updated_count} pitcher(s)."
    )


def main():
    app = create_app()

    with app.app_context():
        import_pitching_stats(SEASON)


if __name__ == "__main__":
    main()