from sqlalchemy import UniqueConstraint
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

    team = db.relationship("Team", back_populates="players")
    roster_entries = db.relationship(
        "RosterEntry",
        back_populates="player",
        cascade="all, delete-orphan",
    )

    batting_stats = db.relationship(
        "BatterSeasonStats",
        back_populates="player",
        cascade="all, delete-orphan",
        order_by="BatterSeasonStats.season",
    )

    __table_args__ = (
        UniqueConstraint("mlbam_id", name="unique_player_mlbam_id"),
    )


class BatterSeasonStats(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey("player.id"), nullable=False)
    season = db.Column(db.Integer, nullable=False)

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
