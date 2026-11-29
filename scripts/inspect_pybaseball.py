from pybaseball import playerid_lookup, statcast_batter_expected_stats


def main():
    player_matches = playerid_lookup("judge", "aaron")
    print("Player ID matches:")
    print(player_matches.to_string(index=False))

    season_stats = statcast_batter_expected_stats(2025, minPA=1)
    print("\nAvailable stat columns:")
    print(season_stats.columns.tolist())

    print("\nFirst three season-stat rows:")
    print(season_stats.head(3).to_string(index=False))


if __name__ == "__main__":
    main()