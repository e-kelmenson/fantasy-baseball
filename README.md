# StatLine

A web application to track stats for fantasy baseball.

# Personal Fantasy Baseball Manager

A personal fantasy baseball roster management and player analysis web app. The project is being built as a backend and database portfolio project.

## Project status

This is an active prototype. The app supports user accounts, player browsing, player profiles, roster management, a batting lineup, and player comparison. It has not been deployed yet.

## Features

- Create an account, sign in, and sign out.
- Search and filter the player database by name, position, and season.
- View player profiles with biographical details and available batting or pitching stats.
- Compare two hitters or two pitchers side by side.
- Add players to a personal roster and remove them later.
- View roster size and position coverage.
- Set a nine-player batting order from players on the user’s roster.
- View a personal dashboard with roster information.

The app is a personal roster management tool. It does not currently run a competitive league, calculate league scoring, or update player data automatically.

## Screenshots

The Dashboard is the home page view for logged in users. It shows a brief summary of your roster, with links to Manage Roster or Browse Players.
![Dashboard](docs/screenshots/Dashboard.png)

The Players page shows a table of available players in a table with basic stats for the selected season.
![Players](docs/screenshots/Players.png)

The user can choose to display Hitters or Pitchers, filter the table by Position, and search by Name.
![Players Filter and Search](docs/screenshots/Players_filter.png)

Clicking on a player brings up the Player Detail page. This page shows biographical information about a player such as Height/Weight, and more advanced statistics.
![Player profile](docs/screenshots/Player_Detail.png)

The Player Comparison page allows the user to compare two hitters or two pitchers to help make decisions about who to add to the roster.
![Player comparison](docs/screenshots/PlayerComparison1.png)

It shows a breakdown of both players' performance and highlights the leader in each category.
![Player comparison](docs/screenshots/PlayerComparison2.png)

The Roster page displays an overview of the user's roster, including roster size, the number of hitters/pitchers, and position coverage. It includes a full table of the players on the roster with a button to Remove players.
![My roster](docs/screenshots/My_Roster_Statline.png)

The Lineup page allows the user to set and update their Lineup using players from their Roster.
![Lineup](docs/screenshots/Lineup.png)

## Technology

- Python and Flask
- Flask-Login for session-based authentication
- Flask-SQLAlchemy and SQLAlchemy for database access
- Flask-Migrate and Alembic for schema migrations
- Jinja templates, Bootstrap, and custom CSS
- SQLite for local development
- pandas and pybaseball for data import and analysis
- pytest for automated tests

## Project structure

```text
app/
  models.py              Database models
  routes/                Flask route blueprints
  templates/             Jinja templates
  static/css/            Application styles
migrations/              Database migration history
scripts/                 Player and statistics import utilities
tests/                   Automated tests
run.py                   Local development entry point
seed_demo.py             Legacy development-only sample data helper
```

## Run Locally

These commands assume a Linux or WSL shell.

1. Clone the repository and enter the project directory:

```bash
  git clone <repository-url>
  cd fantasy-baseball
```

2. Create and activate a virtual environment:

```bash
  python3 -m venv venv
  source venv/bin/activate
```

In Windows PowerShell, activate it with:

```bash
  .\venv\Scripts\Activate.ps1
```

3. Install dependencies.

```bash
  python -m pip install --upgrade pip
  python -m pip install -r requirements.txt
```

4. Create a local `.env` file containing a random secret key. Generate one with:

```bash
  python -c 'import secrets; print(secrets.token_hex(32))'
```

Put the generated value in `.env`:

`SECRET_KEY=paste-your-generated-value-here`

`.env` is ignored by Git. Do not commit it.

5. Create or update the local database schema:

```bash
  python -m flask --app run.py db upgrade
```

6. Start the local development server:

```bash
  python run.py
```

Open http://127.0.0.1:5000 in a browser. `run.py` enables Flask’s debug development server; do not use `python run.py` as the production server command.

The app uses SQLite at `instance/database.db` by default. Set `DATABASE_URL` in the environment to point to a different database. The local `instance/` directory is ignored by Git and is not included when another person clones the project.

## Tests

Run the application test suite from the project root:

```bash
  python -m pytest -q tests
```

The tests create a separate temporary SQLite database for each test run. They do not use the local development database.

## Player Data

The app does not fetch live player data when a page loads. This is due to legal limitations regarding MLB's proprietary information and Stats API. Player and season data are added with manual import scripts.

The Lahman sample importer uses files placed in `data/lahman/`. That directory is ignored by Git, so a fresh clone will not contain the source CSV files. The importer can print a dry-run preview:

```bash
  python -m scripts.import_lahman_sample
```

After verifying the selected players and seasons, `--apply` writes them to the database configured by the environment:

```bash
  python -m scripts.import_lahman_sample --apply
```

Be sure `DATABASE_URL` points to the intended database before applying an import. The batting and pitching statistics scripts also retrieve data from external sources and currently use season values configured in the scripts. They are manual utilities, not scheduled updates.

`seed_demo.py` is a legacy development helper that creates fictional sample players and a sample MLB player. It does not create a demo user or provide a production data-seeding process. Do not use it to initialize a public production database.

## Security and configuration

- Set `SECRET_KEY` through the hosting environment in production. Do not use a development or test key.
- Set `DATABASE_URL` to the production database. Do not rely on a host’s local filesystem for persistent SQLite storage.
- Apply database migrations against the production database before starting the app:

```bash
  python -m flask --app run.py db upgrade
```

- User passwords are stored as password hashes.
- Roster and lineup actions are scoped to the signed-in user.
- The repository does not yet include a production server command, a PostgreSQL database adapter, or a reproducible production player-data seed process.

## Deployment readiness

Before deployment, the project still needs:

1. A production WSGI server and a documented start command.
2. A database driver for the selected production database.
3. A repeatable way to populate the production player and statistics tables without relying on ignored local files.
4. Production environment variables for `SECRET_KEY` and `DATABASE_URL`.
5. A deployment smoke test covering sign-up, login, player browsing, profiles, comparison, roster changes, and lineup changes.

The Docker files under `practice/flask_webapp/` belong to the separate practice notes app; they do not configure this project.

## Demo access

A dedicated employer demo account has not been set up yet. For now, visitors can create their own account after the deployed database has been populated with players.

A shared demo account would be easiest to try, but it should be read-only so one visitor cannot change the roster for the next visitor. That protection is not implemented yet. Before publishing demo credentials, add a demo-account flag or equivalent access rule, block roster and lineup changes for that account, and create an idempotent seed command for its sample roster. Never commit a private password or production secret. Any password intentionally published for a shared demo account should be treated as public and resettable.

## Future work

Possible extensions include monthly performance trends, player percentiles, player similarity, roster analysis, a watchlist, and scheduled data updates. These are not implemented in the current prototype.
