# ToDo Flask App

Minimal ToDo app using Flask and SQLite.

Setup (PowerShell):

```powershell
python -m venv venv; .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Run tests:

```powershell
.\venv\Scripts\Activate.ps1; pytest -q
```

API notes

- Task fields: `title` (required), `description`, `due_date` (ISO8601), `priority` (1=high,2=normal,3=low), `tags` (list or comma string), `reminder_minutes` (int)
- Endpoints:
	- GET `/api/tasks` list tasks, supports filters: `q`, `tag`, `done`, `priority`, `due_before`, `due_after`, `sort` (e.g. `due_asc`)
	- POST `/api/tasks` create task (JSON body)
	- PATCH `/api/tasks/<id>` update any field
	- DELETE `/api/tasks/<id>` delete
	- GET `/api/search?q=...` (alias to `/api/tasks` with q)
	- GET `/api/reminders?window=60` tasks whose reminder time falls within next `window` minutes

Example create request:

```http
POST /api/tasks
Content-Type: application/json

{
	"title": "Comprar regalo",
	"description": "Comprar regalo para Ana",
	"due_date": "2025-11-10T15:00:00Z",
	"priority": 1,
	"tags": ["shopping", "personal"],
	"reminder_minutes": 120
}
```
