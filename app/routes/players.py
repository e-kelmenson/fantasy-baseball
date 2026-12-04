from flask import Blueprint, abort, render_template, request

from .. import db
from ..models import BatterSeasonStats, PitcherSeasonStats, Player

players_bp = Blueprint("players", __name__)

@players_bp.route("/players")
def show_players():
    search = request.args.get("search", "").strip()
    position = request.args.get("position", "").strip()

    query = Player.query

    if search:
        query = query.filter(Player.name.ilike(f"%{search}%"))

    if position:
        query = query.filter(Player.position == position)

    players = query.order_by(Player.name).all()

    return render_template("players.html", players=players, search=search, position=position)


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

    if player1_is_pitcher != player2_is_pitcher:
        abort(400, description="Choose two hitters or two pitchers.")
  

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