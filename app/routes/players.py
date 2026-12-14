from flask import Blueprint, abort, render_template, request
from sqlalchemy import and_

from .. import db
from ..models import BatterSeasonStats, PitcherSeasonStats, Player

players_bp = Blueprint("players", __name__)

@players_bp.route("/players")
def show_players():
    search = request.args.get("search", "").strip()
    player_type = request.args.get("player_type", "hitter").strip().lower()
    position = request.args.get("position", "").strip()
    requested_season = request.args.get("season", type=int)

    if player_type not in {"hitter", "pitcher"}:
        player_type = "hitter"

    if player_type == "pitcher":
        stats_model = PitcherSeasonStats
        position_options = ("SP", "RP")
    else:
        stats_model = BatterSeasonStats
        position_options = ("C", "1B", "2B", "3B", "SS", "OF", "DH")

    seasons = [
        row[0]
        for row in (
            db.session.query(stats_model.season)
            .distinct()
            .order_by(stats_model.season.desc())
            .all()
        )
    ]

    if requested_season in seasons:
        season = requested_season
    else:
        season = seasons[0] if seasons else None

    if position not in position_options:
        position = ""

    query = (
        db.session.query(Player, stats_model)
        .outerjoin(
            stats_model,
            and_(
                stats_model.player_id == Player.id,
                stats_model.season == season,
            ),
        )
        .filter(Player.position.in_(position_options))
    )


    if search:
        query = query.filter(Player.name.ilike(f"%{search}%"))

    if position:
        query = query.filter(Player.position == position)

    player_rows = query.order_by(Player.name).all()

    return render_template(
        "players.html", 
        player_rows=player_rows, 
        search=search, 
        player_type=player_type,
        position=position,
        position_options=position_options,
        seasons=seasons,
        season=season,
    )


@players_bp.route("/players/<int:player_id>")
def show_player(player_id):
    player = db.session.get(Player, player_id)

    if player is None:
        abort(404)

    return render_template("player_detail.html", player=player)


@players_bp.route("/players/compare")
def compare_players():
    players = Player.query.order_by(Player.name).all()

    player1_id = request.args.get("player1", type=int)
    player2_id = request.args.get("player2", type=int)
    season = request.args.get("season", default=2025, type=int)

    if season is None:
        abort(400)

    player1 = db.session.get(Player, player1_id) if player1_id else None
    player2 = db.session.get(Player, player2_id) if player2_id else None

    if player1_id and player1 is None:
        abort(404)

    if player2_id and player2 is None:
        abort(404)

    # With no two-player selection yet, show the selection form.
    if player1 is None or player2 is None:
        return render_template(
            "player_comparison.html",
            players=players,
            player1=player1,
            player2=player2,
            player1_stats=None,
            player2_stats=None,
            season=season,
            is_pitcher=False,
            comparison_ready=False,
        )

    if player1.id == player2.id:
        abort(400, description="Choose two different players.")

    pitcher_positions = {"SP", "RP"}
    player1_is_pitcher = player1.position in pitcher_positions
    player2_is_pitcher = player2.position in pitcher_positions

    validation_error = None

    if player1.id == player2.id:
        validation_error = "Choose two different players."
    elif player1_is_pitcher != player2_is_pitcher:
        validation_error = "Choose two pitchers or two hitters."

    # if player1_is_pitcher != player2_is_pitcher:
    #     abort(400, description="Choose two hitters or two pitchers.")

    if validation_error:
        return render_template(
            "player_comparison.html",
            players=players,
            player1=player1,
            player2=player2,
            player1_stats=None,
            player2_stats=None,
            season=season,
            is_pitcher=player1_is_pitcher,
            comparison_ready=False,
            error_message=validation_error,
        )
  

    if player1_is_pitcher:
        player1_stats = PitcherSeasonStats.query.filter_by(
            player_id=player1.id,
            season=season,
        ).first()

        player2_stats = PitcherSeasonStats.query.filter_by(
            player_id=player2.id,
            season=season,
        ).first()

    else:
        player1_stats = BatterSeasonStats.query.filter_by(
            player_id=player1.id,
            season=season,
        ).first()

        player2_stats = BatterSeasonStats.query.filter_by(
            player_id=player2.id,
            season=season,
        ).first()

    return render_template(
        "player_comparison.html",
        players=players,
        player1=player1,
        player2=player2,
        player1_stats=player1_stats,
        player2_stats=player2_stats,
        season=season,
        is_pitcher=player1_is_pitcher,
        comparison_ready=True,
    )