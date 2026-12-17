from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError

from .. import db
from ..models import LineupEntry, RosterEntry



lineup_bp = Blueprint("lineup", __name__)

PITCHER_POSITIONS = {"SP", "RP", "P"}


def render_lineup_page(roster_entries, selected_slots, error_message=None):
    return render_template(
        "lineup.html",
        roster_entries=roster_entries,
        selected_slots=selected_slots,
        lineup_count=len(selected_slots),
        error_message=error_message,
    )


@lineup_bp.route("/lineup", methods=["GET", "POST"])
@ login_required
def show_lineup():
    roster_entries = (
        RosterEntry.query
        .filter_by(user_id=current_user.id)
        .order_by(RosterEntry.id)
        .all()
    )

    # This first version treats the nine slots as a batting order.
    hitter_roster_entries = [
        entry
        for entry in roster_entries
        if entry.player.position not in PITCHER_POSITIONS
    ]
    available_player_ids = {
        entry.player_id for entry in hitter_roster_entries
    }

    saved_entries = LineupEntry.query.filter_by(user_id=current_user.id)

    saved_slots = {
        entry.slot_number: entry.player_id
        for entry in saved_entries
        if entry.player_id in available_player_ids
    }

    if request.method == "POST":
        submitted_slots = {}
        assigned_player_ids = set()
        error_message = None

        # Read and validate all nine dropdowns before changing saved data.
        for slot_number in range(1, 10):
            raw_player_id = (
                request.form.get(f"slot_{slot_number}") or "").strip(
            )

            if not raw_player_id:
                continue

            try:
                player_id = int(raw_player_id)
            except ValueError:
                error_message = "Choose a valid player for each filled slot."
                break

            submitted_slots[slot_number] = player_id

            if player_id not in available_player_ids:
                error_message = "Choose players from your roster only."
                break

            if player_id in assigned_player_ids:
                error_message = "Players can only be assigned to one slot."
                break

            assigned_player_ids.add(player_id)

        if error_message:
            return render_lineup_page(
                hitter_roster_entries,
                submitted_slots,
                error_message,
            )

        # Validation passed. Replace this user's saved assignments.
        LineupEntry.query.filter_by(user_id=current_user.id).delete(
            synchronize_session=False
        )

        new_entries = [
            LineupEntry(
                user_id=current_user.id,
                player_id=player_id,
                slot_number=slot_number,
            )
            for slot_number, player_id in submitted_slots.items()
        ]
        db.session.add_all(new_entries)

        try:
            db.session.commit()
        except IntegrityError:
            # The database constraints protect against conflicting writes in addition to the application constraints.
            db.session.rollback()
            return render_lineup_page(
                hitter_roster_entries,
                submitted_slots,
                error_message="We couldn't save the lineup. Please review it and try again.",
            )

        flash("Lineup saved.", category="success")
        return redirect(url_for("lineup.show_lineup"))

    return render_lineup_page(
        hitter_roster_entries,
        saved_slots,
    )
    