from app import app
from models import db

with app.app_context():
    db.drop_all()     # reset (important once)
    db.create_all()
    print("Tables created!")