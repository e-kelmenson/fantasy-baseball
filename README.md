# StatLine

A fantasy baseball roster management andplayer analysis app built with Flask.

**Live Demo:**
[Open StatLine](https://statline-2bxm.onrender.com/)

> **Hosting note:** This app runs on Render's free web service. After 15 minutes without incoming traffic, Render spins the service down. The first visit after it has been idle may take about one minute while the service starts up.

## About the project

Statline is a portfolio prototype for browsing MLB players, comparing hitters and pitchers, and managing a personal roster. It is not a competitive fantasy league platform and does not automatically refresh player statistics.

## Features

- Create an account, sign in, and sign out.
- Search and filter players by name, player type, position, and season.
- View player profiles with biographical details and available batting or pitching statistics.
- Compare two hitters or two pitchers side by side.
- Add players to and remove players from a personal roster.
- View roster size, hitter and pitcher counts, and position coverage.
- Set and update a nine-player batting order using players on the user’s roster.
- View a personal dashboard with roster information.

## Screenshots

### Dashboard

The dashboard summarizes the signed-in user’s roster and links to player browsing and roster management.

![Dashboard](docs/screenshots/Dashboard.png)

### Players

Browse players in a table with statistics for the selected season.

![Players](docs/screenshots/Players.png)

Filter by hitter or pitcher, position, and name.

![Players Filter and Search](docs/screenshots/Players_filter.png)

### Player profile

View biographical information and available season statistics.

![Player profile](docs/screenshots/Player_Detail.png)

### Player comparison

Compare two hitters or two pitchers side by side. The page highlights the leader in each displayed category.

![Player comparison](docs/screenshots/PlayerComparison1.png)

![Player comparison](docs/screenshots/PlayerComparison2.png)

### My roster

View roster size, hitter and pitcher counts, position coverage, and rostered players.

![My roster](docs/screenshots/My_Roster_Statline.png)

### Batting lineup

Set and update a nine-player batting order from players on the roster.

![Lineup](docs/screenshots/Lineup.png)

## Technology

- Python and Flask
- Flask-Login for session-based authentication
- Flask-SQLAlchemy and SQLAlchemy for database access
- Flask-Migrate and Alembic for schema migrations
- Jinja templates, Bootstrap, and custom CSS
- SQLite for local development
- PostgreSQL on Neon for the deployed app
- Gunicorn as the production WSGI server
- pandas and pybaseball for data import utilities
- pytest for automated tests
- GitHub Actions for automated test runs
- Render for web hosting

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
.github/workflows/       GitHub Actions workflows
run.py                   Local development entry point
requirements.txt         Application dependencies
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

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

By default, the app uses SQLite at `instance/database.db`. The local `instance/` directory is ignored by Git. To use another database locally, set `DATABASE_URL` in `.env`. Do not put production database credentials in a development `.env` file.

`python run.py` starts the local development server. Render runs the app with Gunicorn.

## Tests

Run the test suite from the project root:

```bash
  python -m pytest -q tests
```

The tests use a temporary SQLite database and a test-only secret key. They do not use the local development database or the deployed Neon database.

GitHub Actions runs the tests for pull requests targeting `main` and for pushes to `main`. Render is configured to deploy from `main` after the CI checks pass.

## Player Data

The deployed database contains a selected set of MLB players and available season statistics. Data is imported manually; the app does not fetch live statistics when a page loads or automatically refresh the database.

The Lahman sample importer reads CSV files from `data/lahman/`. That directory is ignored by Git, so a fresh clone does not include those source files. The importer runs in dry-run mode by default:

```bash
python -m scripts.import_lahman_sample
```

Review the preview before writing to a database. To apply the import:

```bash
python -m scripts.import_lahman_sample --apply
```

Before using `--apply`, make sure `DATABASE_URL` points to the intended database. Import scripts for additional statistics are in `scripts/`; check the season configured in each script before running it.

The app uses data made available through the Lahman dataset and pybaseball-supported sources. Data coverage can be incomplete and is not automatically updated.

## Deployment and configuration

The deployed app uses Render for hosting and Neon PostgreSQL for its production database.

Render is configured with:

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn run:app`
- `SECRET_KEY`: a production-only secret set in Render’s environment settings
- `DATABASE_URL`: the pooled connection URL for the Neon production branch

Secrets and database URLs belong in the hosting provider’s environment settings, not in Git or this README. Database schema changes are managed with Alembic migrations.

## Accounts and demo access

There is no shared demo account. Visitors can create their own account from the live site. Roster and lineup operations are scoped to the signed-in user.

A shared employer demo account may be added later. It should be read-only so one visitor cannot change the roster or lineup for another visitor.

## Future work

Possible extensions include:

- Monthly performance trends
- Player percentile rankings and similarity profiles
- Roster analysis
- A player watchlist
- Scheduled player and statistics updates
- Additional visualizations and player imagery
