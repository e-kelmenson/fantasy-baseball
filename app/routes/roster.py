from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from .. import db
from ..models import LineupEntry, Player, RosterEntry


roster_bp = Blueprint("roster", __name__)

PITCHER_POSITIONS = {"SP", "RP", "P"}


@roster_bp.route("/roster")
@login_required
def show_roster():
    roster_entries = (
        RosterEntry.query
        .filter_by(user_id=current_user.id)
        .order_by(RosterEntry.id)
        .all()
    )

    position_counts = {}
    pitcher_count = 0

    for entry in roster_entries:
        position = entry.player.position
        position_counts[position] = position_counts.get(position, 0) + 1

        if position in PITCHER_POSITIONS:
            pitcher_count += 1

    roster_size = len(roster_entries)
    hitter_count = roster_size - pitcher_count
    tracked_positions = ("C", "1B", "2B", "3B", "SS", "OF", "DH", "SP", "RP", "P")
    position_counts = {
        position: position_counts.get(position, 0)
        for position in tracked_positions
    }

    return render_template(
        "roster.html", 
        roster_entries=roster_entries,
        roster_size=roster_size,
        hitter_count=hitter_count,
        pitcher_count=pitcher_count,
        position_counts=position_counts,
    )


@roster_bp.route("/roster/add/<int:player_id>", methods=["POST"])
@login_required
def add_player(player_id):
    player = db.session.get(Player, player_id)

    if player is None:
        abort(404)

    existing_entry = RosterEntry.query.filter_by(
        user_id=current_user.id,
        player_id=player.id,
    ).first()

    if existing_entry is not None:
        flash("That player is already on your roster.", category="error")
    else:
        entry = RosterEntry(
            user_id=current_user.id,
            player_id=player.id,
        )
        db.session.add(entry)
        db.session.commit()
        flash("Player added to your roster.", category="success")

    return redirect(url_for("players.show_players"))


@roster_bp.route("/roster/remove/<int:entry_id>", methods=["POST"])
@login_required
def remove_player(entry_id):
    entry = RosterEntry.query.filter_by(
        id = entry_id,
        user_id = current_user.id,
    ).first_or_404()

    LineupEntry.query.filter_by(
        user_id=current_user.id,
        player_id=entry.player_id,
    ).delete(synchronize_session=False)

    db.session.delete(entry)
    db.session.commit()
    flash("Player removed from your roster.", category="success")

    return redirect(url_for("roster.show_roster"))