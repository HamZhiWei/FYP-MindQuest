# MindQuest-1 Backend

Flask API for the storyline-v2 game (`/api/v1`).

## Quick start

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python run.py
```

Health check: `GET http://localhost:5000/api/v1/health`

Default DB is SQLite (`mindquest.db`). Set `DATABASE_URL` for Postgres.

## Game endpoints

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/v1/sessions/init` | Create anon session + profile |
| POST | `/api/v1/playthroughs/start` | Start 3-scenario journey |
| POST | `/api/v1/sessions` | Submit one scenario’s choices |
| GET | `/api/v1/playthroughs/:id/summary` | Journey summary |

Versions stamped on submit:

- `contentVersion`: `storyline-v2`
- `registryVersion`: `choice-registry-v2`

## Scoring

- Assignment / Sleep: `data/choice_registry_v2.py`
- Sleep clocks: `BED_HH:MM` / `WAKE_HH:MM` derived on server
- Social: A–D Likert → 4 indicators (`social_frequency`, `perceived_support`, `belonging`, `loneliness`)

Payload validation lives in `services/session_validation.py`.
