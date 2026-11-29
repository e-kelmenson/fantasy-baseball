from app import create_app, db
from app.models import Player, Team


app = create_app()

with app.app_context():
    team = Team.query.filter_by(name="Demo City").first()

    if team is None:
        team = Team(name="Demo City")
        db.session.add(team)
        db.session.flush()

    sample_players = [
        ("Casey Example", "OF"),
        ("Jordan Sample", "SP"),
        ("Riley Demo", "SS"),
    ]

    added_count = 0

    for name, position in sample_players:
        existing_player = Player.query.filter_by(
            name=name,
            team_id=team.id,
        ).first()

        if existing_player is None:
            player = Player(
                name=name,
                position=position,
                team=team,
            )
            db.session.add(player)
            added_count += 1

    yankees = Team.query.filter_by(name="New York Yankees").first()

    if yankees is None:
        yankees = Team(name="New York Yankees")
        db.session.add(yankees)
        db.session.flush()

    aaron_judge = Player.query.filter_by(mlbam_id=592450).first()

    if aaron_judge is None:
        aaron_judge = Player(
            name="Aaron Judge",
            position="OF",
            mlbam_id="592450",
            team=yankees,
        )
    db.session.add(aaron_judge)
    added_count += 1
    
    db.session.commit()
    print(f"Added {added_count} demo players.")