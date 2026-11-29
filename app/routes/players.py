from flask import Blueprint, abort, render_template, request

from .. import db
from ..models import Player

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
