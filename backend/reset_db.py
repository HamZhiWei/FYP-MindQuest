"""
Drop all tables and recreate the schema. Destructive — deletes all data.

Usage (from backend/, with venv active):
    python reset_db.py
"""
from app import create_app
from extensions import db

import models  # noqa: F401 — register all models before drop/create

app = create_app()

with app.app_context():
    print('Dropping all tables…')
    db.drop_all()
    print('Creating all tables…')
    db.create_all()
    print('Done. Restart the server — seed data will load on startup.')
