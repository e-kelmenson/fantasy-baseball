import argparse
from pathlib import Path
from datetime import date
import pandas as pd
from pybaseball import chadwick_register

from app import create_app, db
from app.models import (
    BatterSeasonStats,
    PitcherSeasonStats,
    Player,
    Team,
)


DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "lahman"
SEASONS = (2023, 2024, 2025)
SAMPLE_SEASON = 2025
LEADER_LIMIT = 50

BATTING_COLUMNS = [
    "G", "AB", "R", "H", "2B", "3B", "HR",
    "RBI", "SB", "BB", "SO", "HBP", "SF", "SH",
]
PITCHING_COLUMNS = [
    "G", "GS", "W", "L", "SV", "IPouts",
    "H", "ER", "HR", "BB", "SO", "BFP",
]
POSITION_COLUMNS = {
    "C": "G_c",
    "1B": "G_1b",
    "2B": "G_2b",
    "3B": "G_3b",
    "SS": "G_ss",
    "OF": "G_of",
    "DH": "G_dh",
}


def season_totals(source, season, count_columns):
    """Return one totals row per player for the requested season."""
    rows = source[source["yearID"] == season].copy()

    for column in count_columns:
        rows[column] = pd.to_numeric(
            rows[column], errors="coerce"
        ).fillna(0)

    # If Lahman provides a TOT row for a traded player, use it instead
    # of adding that player's individual team rows a second time.
    total_rows = rows[rows["teamID"] == "TOT"]
    players_with_totals = set(total_rows["playerID"])
    team_rows = rows[
        (rows["teamID"] != "TOT")
        & (~rows["playerID"].isin(players_with_totals))
    ]

    team_totals = (
        team_rows.groupby("playerID")[count_columns]
        .sum()
        .reset_index()
    )
    selected_totals = total_rows[["playerID", *count_columns]]

    totals = pd.concat(
        [selected_totals, team_totals],
        ignore_index=True,
    )
    return totals.drop_duplicates("playerID").set_index("playerID")


def load_identity_table():
    """Join Lahman people to MLBAM IDs using their Baseball-Reference ID."""
    people = pd.read_csv(DATA_DIR / "People.csv")
    chadwick = chadwick_register()

    people["bbref_id"] = (
        people["bbrefID"].astype("string").str.strip().str.lower()
    )
    chadwick["bbref_id"] = (
        chadwick["key_bbref"].astype("string").str.strip().str.lower()
    )

    crosswalk = (
        chadwick[["bbref_id", "key_mlbam"]]
        .dropna(subset=["bbref_id", "key_mlbam"])
        .drop_duplicates(subset=["bbref_id"])
    )

    identity_columns = [
        "playerID",
        "nameFirst",
        "nameLast",
        "bbref_id",
        "birthYear",
        "birthMonth",
        "birthDay",
        "height",
        "weight",
        "bats",
        "throws",
    ]

    identity = people[identity_columns].merge(crosswalk, on="bbref_id", how="inner")

    return identity.drop_duplicates("playerID").set_index("playerID")


def primary_team_by_player():
    """Choose each player's 2025 team with the most appearances."""
    appearances = pd.read_csv(DATA_DIR / "Appearances.csv")
    appearances = appearances[
        appearances["yearID"] == SAMPLE_SEASON
    ].copy()
    appearances["G_all"] = pd.to_numeric(
        appearances["G_all"], errors="coerce"
    ).fillna(0)

    teams = pd.read_csv(DATA_DIR / "Teams.csv")
    teams = teams[teams["yearID"] == SAMPLE_SEASON][["teamID", "name"]]

    team_games = (
        appearances.groupby(
            ["playerID", "teamID"], as_index=False
        )["G_all"]
        .sum()
        .sort_values(
            ["playerID", "G_all", "teamID"],
            ascending=[True, False, True],
        )
        .drop_duplicates("playerID")
        .merge(teams, on="teamID", how="left")
    )

    return team_games.set_index("playerID")["name"]


def primary_positions(pitching_2025):
    """Choose a player's most-used position for the 2025 season."""
    appearances = pd.read_csv(DATA_DIR / "Appearances.csv")
    appearances = appearances[
        appearances["yearID"] == SAMPLE_SEASON
    ].copy()

    columns = [*POSITION_COLUMNS.values(), "G_p"]
    for column in columns:
        appearances[column] = pd.to_numeric(
            appearances[column], errors="coerce"
        ).fillna(0)

    totals = appearances.groupby("playerID")[columns].sum()
    positions = {}

    for player_id, row in totals.iterrows():
        best_position = max(
            POSITION_COLUMNS,
            key=lambda position: row[POSITION_COLUMNS[position]],
        )
        best_position_games = row[POSITION_COLUMNS[best_position]]

        pitcher_games = row["G_p"]
        pitcher_row = pitching_2025.loc[player_id] if player_id in pitching_2025.index else None
        started_games = 0 if pitcher_row is None else pitcher_row["GS"]

        if pitcher_games > best_position_games:
            positions[player_id] = "SP" if started_games > 0 else "RP"
        elif best_position_games > 0:
            positions[player_id] = best_position
        elif pitcher_row is not None:
            positions[player_id] = "SP" if started_games > 0 else "RP"

    return positions


def number(row, column):
    value = row.get(column, 0)
    return 0 if pd.isna(value) else int(value)


def rate(numerator, denominator):
    return numerator / denominator if denominator else None


def optional_integer(value):
    if pd.isna(value):
        return None
    return int(value)


def optional_text(value):
    if pd.isna(value):
        return None
    
    text = str(value).strip()
    return text or None


def birth_date_from_candidate(candidate):
    year = optional_integer(candidate.get("birth_year"))
    month = optional_integer(candidate.get("birth_month"))
    day = optional_integer(candidate.get("birth_day"))

    if year is None or month is None or day is None:
        return None

    try:
        return date(year, month, day)
    except ValueError:
        return None


def update_player_biographical_info(player, candidate):
    birth_date = birth_date_from_candidate(candidate)
    if birth_date is not None:
        player.birth_date = birth_date

    for candidate_key, player_field in (
        ("height", "height_inches"),
        ("weight", "weight_pounds"),
    ):
        value = optional_integer(candidate.get(candidate_key))
        if value is not None:
            setattr(player, player_field, value)

    for field in ("bats", "throws"):
        value = optional_text(candidate.get(field))
        if value is not None:
            setattr(player, field, value)


def build_candidates():
    batting_source = pd.read_csv(DATA_DIR / "Batting.csv")
    pitching_source = pd.read_csv(DATA_DIR / "Pitching.csv")

    batting_by_season = {
        season: season_totals(
            batting_source, season, BATTING_COLUMNS
        )
        for season in SEASONS
    }
    pitching_by_season = {
        season: season_totals(
            pitching_source, season, PITCHING_COLUMNS
        )
        for season in SEASONS
    }

    identity = load_identity_table()
    batting_2025 = batting_by_season[SAMPLE_SEASON]
    pitching_2025 = pitching_by_season[SAMPLE_SEASON]

    hitter_leaders = (
        batting_2025.reset_index()
        .merge(identity.reset_index(), on="playerID", how="inner")
        .nlargest(LEADER_LIMIT, "HR")
    )
    pitcher_leaders = (
        pitching_2025.reset_index()
        .merge(identity.reset_index(), on="playerID", how="inner")
        .nlargest(LEADER_LIMIT, "SO")
    )

    candidates = {}

    for _, row in hitter_leaders.iterrows():
        player_id = row["playerID"]
        candidate = candidates.setdefault(
            player_id,
            {
                "player_id": player_id,
                "mlbam_id": int(row["key_mlbam"]),
                "name": f"{row['nameFirst']} {row['nameLast']}".strip(),
                "batting": True,
                "pitching": False,
            },
        )
        candidate["batting"] = True

    for _, row in pitcher_leaders.iterrows():
        player_id = row["playerID"]
        candidate = candidates.setdefault(
            player_id,
            {
                "player_id": player_id,
                "mlbam_id": int(row["key_mlbam"]),
                "name": f"{row['nameFirst']} {row['nameLast']}".strip(),
                "batting": False,
                "pitching": True,
            },
        )
        candidate["pitching"] = True

    team_names = primary_team_by_player()
    positions = primary_positions(pitching_2025)

    for player_id, candidate in candidates.items():
        candidate["team_name"] = team_names.get(player_id)
        candidate["position"] = positions.get(player_id)

        identity_row = identity.loc[player_id]
        candidate["birth_year"] = identity_row["birthYear"]
        candidate["birth_month"] = identity_row["birthMonth"]
        candidate["birth_day"] = identity_row["birthDay"]
        candidate["height"] = identity_row["height"]
        candidate["weight"] = identity_row["weight"]
        candidate["bats"] = identity_row["bats"]
        candidate["throws"] = identity_row["throws"]


    return candidates, batting_by_season, pitching_by_season


def upsert_batting_stats(player, season, row):
    stats = BatterSeasonStats.query.filter_by(
        player_id=player.id,
        season=season,
    ).first()

    if stats is None:
        stats = BatterSeasonStats(player=player, season=season)
        db.session.add(stats)

    at_bats = number(row, "AB")
    hits = number(row, "H")
    walks = number(row, "BB")
    hit_by_pitch = number(row, "HBP")
    sacrifice_flies = number(row, "SF")
    sacrifice_hits = number(row, "SH")
    doubles = number(row, "2B")
    triples = number(row, "3B")
    home_runs = number(row, "HR")

    total_bases = hits + doubles + (2 * triples) + (3 * home_runs)
    on_base_denominator = (
        at_bats + walks + hit_by_pitch + sacrifice_flies
    )

    stats.games = number(row, "G")
    stats.at_bats = at_bats
    stats.runs = number(row, "R")
    stats.hits = hits
    stats.doubles = doubles
    stats.triples = triples
    stats.home_runs = home_runs
    stats.runs_batted_in = number(row, "RBI")
    stats.walks = walks
    stats.strikeouts = number(row, "SO")
    stats.stolen_bases = number(row, "SB")
    stats.plate_appearances = (
        at_bats + walks + hit_by_pitch + sacrifice_flies + sacrifice_hits
    )
    stats.batting_average = rate(hits, at_bats)
    stats.on_base_percentage = rate(
        hits + walks + hit_by_pitch,
        on_base_denominator,
    )
    stats.slugging_percentage = rate(total_bases, at_bats)

    if (
        stats.on_base_percentage is not None
        and stats.slugging_percentage is not None
    ):
        stats.ops = stats.on_base_percentage + stats.slugging_percentage


def upsert_pitching_stats(player, season, row):
    stats = PitcherSeasonStats.query.filter_by(
        player_id=player.id,
        season=season,
    ).first()

    if stats is None:
        stats = PitcherSeasonStats(player=player, season=season)
        db.session.add(stats)

    outs = number(row, "IPouts")
    hits = number(row, "H")
    walks = number(row, "BB")
    earned_runs = number(row, "ER")

    stats.games_appeared = number(row, "G")
    stats.games_started = number(row, "GS")
    stats.wins = number(row, "W")
    stats.losses = number(row, "L")
    stats.saves = number(row, "SV")
    stats.outs_pitched = outs
    stats.hits_allowed = hits
    stats.earned_runs_allowed = earned_runs
    stats.walks_allowed = walks
    stats.strikeouts = number(row, "SO")
    stats.home_runs_allowed = number(row, "HR")
    stats.plate_appearances_faced = number(row, "BFP")
    stats.era = rate(earned_runs * 27, outs)
    stats.whip = rate((hits + walks) * 3, outs)


def apply_import(candidates, batting_by_season, pitching_by_season):
    added_players = 0
    updated_players = 0
    stats_records = 0

    try:
        for candidate in candidates.values():
            if not candidate["team_name"] or not candidate["position"]:
                print(f"Skipping incomplete profile: {candidate['name']}")
                continue

            team = Team.query.filter_by(
                name=candidate["team_name"]
            ).first()

            if team is None:
                team = Team(name=candidate["team_name"])
                db.session.add(team)
                db.session.flush()

            player = Player.query.filter_by(
                mlbam_id=candidate["mlbam_id"]
            ).first()

            if player is None:
                player = Player(
                    mlbam_id=candidate["mlbam_id"],
                    name=candidate["name"],
                    position=candidate["position"],
                    team=team,
                )
                db.session.add(player)
                db.session.flush()
                added_players += 1
            else:
                player.name = candidate["name"]
                player.position = candidate["position"]
                player.team = team
                updated_players += 1

            update_player_biographical_info(player, candidate)

            for season in SEASONS:
                player_id = candidate["player_id"]

                if player_id in batting_by_season[season].index:
                    upsert_batting_stats(
                        player,
                        season,
                        batting_by_season[season].loc[player_id],
                    )
                    stats_records += 1

                if player_id in pitching_by_season[season].index:
                    upsert_pitching_stats(
                        player,
                        season,
                        pitching_by_season[season].loc[player_id],
                    )
                    stats_records += 1

        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    print(
        f"Import complete: {added_players} new player(s), "
        f"{updated_players} existing player(s) updated, "
        f"{stats_records} season-stat record(s) inserted or updated."
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write the import to the configured development database.",
    )
    args = parser.parse_args()

    candidates, batting_by_season, pitching_by_season = build_candidates()

    print(f"Selected {len(candidates)} unique player(s):")
    for candidate in candidates.values():
        batting_seasons = [
            season for season in SEASONS
            if candidate["player_id"] in batting_by_season[season].index
        ]
        pitching_seasons = [
            season for season in SEASONS
            if candidate["player_id"] in pitching_by_season[season].index
        ]
        print(
            f"- {candidate['name']} ({candidate['position']}, "
            f"{candidate['team_name']}); batting {batting_seasons}; "
            f"pitching {pitching_seasons}"
        )

    if not args.apply:
        print("\nDry run only. Add --apply to write to the database.")
        return

    app = create_app()
    with app.app_context():
        apply_import(candidates, batting_by_season, pitching_by_season)


if __name__ == "__main__":
    main()