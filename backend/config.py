import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        # Local default: SQLite file in backend/ (override with Postgres in .env)
        'sqlite:///mindquest.db',
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    FLASK_ENV = os.getenv('FLASK_ENV', 'development')

    _origins = os.getenv(
        'CORS_ORIGINS',
        'http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:4173',
    )
    CORS_ORIGINS = [o.strip() for o in _origins.split(',') if o.strip()]

    KEYCLOAK_URL = os.getenv('KEYCLOAK_URL', 'http://localhost:8180')
    KEYCLOAK_REALM = os.getenv('KEYCLOAK_REALM', 'mindquest')
    KEYCLOAK_CLIENT_ID = os.getenv('KEYCLOAK_CLIENT_ID', 'dashboard-app')

    # Missing admin token is accepted only when this is true. Keep it false
    # except on your own machine.
    DASHBOARD_DEV_OPEN = os.getenv('DASHBOARD_DEV_OPEN', 'false').lower() in ('1', 'true', 'yes')
