from sqlalchemy import CheckConstraint, UniqueConstraint
from flask_login import UserMixin
from . import db


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    first_name = db.Column(db.String(150), nullable=False)

    roster_entries = db.relationship(
        "RosterEntry",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    lineup_entries = db.relationship(
        "LineupEntry",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class Team(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)

    players = db.relationship("Player", back_populates="team")


class Player(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    position = db.Column(db.String(10), nullable=False)
    team_id = db.Column(db.Integer, db.ForeignKey('team.id'), nullable=False)
    mlbam_id = db.Column(db.Integer, nullable=True)

    birth_date = db.Column(db.Date, nullable=True)
    height_inches = db.Column(db.Integer, nullable=True)
    weight_pounds = db.Column(db.Integer, nullable=True)
    bats = db.Column(db.String(1), nullable=True)
    throws = db.Column(db.String(1), nullable=True)

    team = db.relationship("Team", back_populates="players")
    roster_entries = db.relationship(
        "RosterEntry",
        back_populates="player",
        cascade="all, delete-orphan",
    )

    lineup_entries = db.relationship(
        "LineupEntry",
        back_populates="player",
        cascade="all, delete-orphan",
    )

    batting_stats = db.relationship(
        "BatterSeasonStats",
        back_populates="player",
        cascade="all, delete-orphan",
        order_by="BatterSeasonStats.season",
    )

    pitching_stats = db.relationship(
        "PitcherSeasonStats",
        back_populates="player",
        cascade="all, delete-orphan",
        order_by="PitcherSeasonStats.season"
    )

    __table_args__ = (
        UniqueConstraint("mlbam_id", name="unique_player_mlbam_id"),
    )


class BatterSeasonStats(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey("player.id"), nullable=False)
    season = db.Column(db.Integer, nullable=False)

    games = db.Column(db.Integer, nullable=True)
    at_bats = db.Column(db.Integer, nullable=True)
    runs = db.Column(db.Integer, nullable=True)
    hits = db.Column(db.Integer, nullable=True)
    doubles = db.Column(db.Integer, nullable=True)
    triples = db.Column(db.Integer, nullable=True)
    home_runs = db.Column(db.Integer, nullable=True)
    runs_batted_in = db.Column(db.Integer, nullable=True)
    walks = db.Column(db.Integer, nullable=True)
    strikeouts = db.Column(db.Integer, nullable=True)
    stolen_bases = db.Column(db.Integer, nullable=True)
    on_base_percentage = db.Column(db.Float, nullable=True)
    ops = db.Column(db.Float, nullable=True)

    plate_appearances = db.Column(db.Integer, nullable=True)
    balls_in_play = db.Column(db.Integer, nullable=True)
    batting_average = db.Column(db.Float, nullable=True)
    expected_batting_average = db.Column(db.Float, nullable=True)
    slugging_percentage = db.Column(db.Float, nullable=True)
    expected_slugging_percentage = db.Column(db.Float, nullable=True)
    woba = db.Column(db.Float, nullable=True)
    expected_woba = db.Column(db.Float, nullable=True)

    player = db.relationship("Player", back_populates="batting_stats")

    __table_args__ = (
        UniqueConstraint(
            "player_id",
            "season",
            name="unique_player_batter_season_stats",
        ),
    )


class PitcherSeasonStats(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey("player.id"), nullable=False)
    season = db.Column(db.Integer, nullable=False)

    plate_appearances_faced = db.Column(db.Integer, nullable=True)
    balls_in_play_allowed = db.Column(db.Integer, nullable=True)
    batting_average_allowed = db.Column(db.Float, nullable=True)
    expected_batting_average_allowed = db.Column(db.Float, nullable=True)
    slugging_percentage_allowed = db.Column(db.Float, nullable=True)
    expected_slugging_percentage_allowed = db.Column(db.Float, nullable=True)
    woba_allowed = db.Column(db.Float, nullable=True)
    expected_woba_allowed = db.Column(db.Float, nullable=True)
    era = db.Column(db.Float, nullable=True)
    expected_era = db.Column(db.Float, nullable=True)

    games_appeared = db.Column(db.Integer, nullable=True)
    games_started = db.Column(db.Integer, nullable=True)
    wins = db.Column(db.Integer, nullable=True)
    losses = db.Column(db.Integer, nullable=True)
    saves = db.Column(db.Integer, nullable=True)

    outs_pitched = db.Column(db.Integer, nullable=True)
    hits_allowed = db.Column(db.Integer, nullable=True)
    earned_runs_allowed = db.Column(db.Integer, nullable=True)
    walks_allowed = db.Column(db.Integer, nullable=True)
    strikeouts = db.Column(db.Integer, nullable=True)
    home_runs_allowed = db.Column(db.Integer, nullable=True)

    whip = db.Column(db.Float, nullable=True)
    war = db.Column(db.Float, nullable=True)
    era_plus = db.Column(db.Float, nullable=True)


    player = db.relationship("Player", back_populates="pitching_stats")

    __table_args__ = (
        UniqueConstraint(
            "player_id",
            "season",
            name="unique_player_pitcher_season_stats",
        ),
    )


class RosterEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    player_id = db.Column(db.Integer, db.ForeignKey("player.id"), nullable=False)

    user = db.relationship("User", back_populates="roster_entries")
    player = db.relationship("Player", back_populates="roster_entries")

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "player_id",
            name="unique_user_player_roster_entry",
        ),
    )


class LineupEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    player_id = db.Column(db.Integer, db.ForeignKey("player.id"), nullable=False)
    slot_number = db.Column(db.Integer, nullable=False)

    user = db.relationship("User", back_populates="lineup_entries")
    player = db.relationship("Player", back_populates="lineup_entries")

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "slot_number",
            name="unique_user_lineup_slot",
        ),
        UniqueConstraint(
            "user_id",
            "player_id",
            name="unique_user_lineup_player",
        ),
        CheckConstraint(
            "slot_number BETWEEN 1 AND 9",
            name="valid_lineup_slot_number",
        ),
    )
