from flask import Flask
from flask import render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from dotenv import load_dotenv
import os



db = SQLAlchemy()
migrate = Migrate()

def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__)

    secret_key = os.getenv("SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SECRET_KEY is missing. Add it to the local .env files.")
    
    app.config['SECRET_KEY'] = secret_key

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

    if test_config is not None:
        app.config.update(test_config)

    db.init_app(app)
    migrate.init_app(app, db)

    from .models import User

    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(id):
        return User.query.get(int(id))

    # Register Blueprints
    from .routes.teams import teams_bp
    app.register_blueprint(teams_bp)

    from .routes.players import players_bp
    app.register_blueprint(players_bp)

    from .routes.roster import roster_bp
    app.register_blueprint(roster_bp)

    from .routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    from .routes.games import games_bp
    app.register_blueprint(games_bp)

    @app.route("/")
    def home():
        return render_template("home.html")  # Make a home.html template

    return app