from flask import Blueprint, request, render_template

from ..models import Player

players_bp = Blueprint('players', __name__)

@players_bp.route('/players')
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