from flask import Flask
from flask import render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv
from werkzeug.middleware.proxy_fix import ProxyFix
import os



db = SQLAlchemy()
migrate = Migrate()
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address, default_limits=[])

def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__)
    
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    secret_key = os.getenv("SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SECRET_KEY is missing. Add it to the local .env files.")
    
    app.config['SECRET_KEY'] = secret_key

    is_production = os.getenv("APP_ENV") == "production"

    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=is_production,
        REMEMBER_COOKIE_HTTPONLY=True,
        REMEMBER_COOKIE_SAMESITE="Lax",
        REMEMBER_COOKIE_SECURE=is_production,
    )

    # Use DATABASE_URL from environment, otherwise fallback to SQLite
    database_url = os.getenv('DATABASE_URL')
    if database_url:
        # Required fix for SQLAlchemy with Postgres URI from Heroku-style env
        if database_url.startswith("postgres://"):
            database_url = database_url.replace("postgres://", "postgresql://", 1)
        app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    else:
        DB_NAME = "database.db"
        app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(app.instance_path, DB_NAME)}'
        os.makedirs(app.instance_path, exist_ok=True)  # ensures instance dir exists

    # Test each pooled connection before using it, so a connection that the
    # database closed while idle is replaced instead of causing a 500 error.
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }

    if test_config is not None:
        app.config.update(test_config)

    db.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    migrate.init_app(app, db)

    from .models import User

    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(id):
        return db.session.get(User, int(id))

    # Register Blueprints
    # from .routes.teams import teams_bp
    # app.register_blueprint(teams_bp)

    from .routes.players import players_bp
    app.register_blueprint(players_bp)

    from .routes.roster import roster_bp
    app.register_blueprint(roster_bp)

    from .routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    # from .routes.games import games_bp
    # app.register_blueprint(games_bp)

    from .routes.lineup import lineup_bp
    app.register_blueprint(lineup_bp)

    @app.route("/")
    def home():
        # Keep the existing public welcome page for logged-out visitors.
        if not current_user.is_authenticated:
            return render_template("home.html")

        from .models import Player, RosterEntry

        # Get only this user's roster entries and sort players by name.
        roster_entries = (
            RosterEntry.query
            .join(Player)
            .filter(RosterEntry.user_id == current_user.id)
            .order_by(Player.name)
            .all()
        )

        pitcher_positions = {"SP", "RP", "P"}
        tracked_positions = ("C", "1B", "2B", "3B", "SS", "OF", "DH", "SP", "RP")

        position_counts = {}
        for entry in roster_entries:
            position = entry.player.position
            position_counts[position] = position_counts.get(position, 0) + 1

        pitcher_count = sum(
            1 for entry in roster_entries if entry.player.position in pitcher_positions
        )
        hitter_count = len(roster_entries) - pitcher_count

        position_coverage = [
            {
                "position": position,
                "count": position_counts.get(position, 0),
            }
            for position in tracked_positions
        ]

        empty_positions = [
            item["position"]
            for item in position_coverage
            if item["count"] == 0
        ]

        return render_template(
            "home.html",
            roster_entries = roster_entries[:5],
            roster_size=len(roster_entries),
            hitter_count=hitter_count,
            pitcher_count=pitcher_count,
            position_coverage=position_coverage,
            empty_positions=empty_positions,
        )

    return app
