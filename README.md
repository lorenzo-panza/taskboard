# taskboard
DevSecOps Lab - TaskBoard v0.1

# TaskBoard v0.1

![CI](https://github.com/lorenzo-panza/taskboard/actions/workflows/ci.yml/badge.svg?branch=main)
## Purpose

TaskBoard is a REST API for managing tasks, developed
as part of the ESIEE Paris DevSecOps lab.

The application supports creating, listing, retrieving,
updating and deleting tasks using in-memory storage.

## Requirements

- Python 3.11+
- Git

## Installation

Clone the repository:

```bash
git clone https://github.com/lorenzo-panza/taskboard.git
cd taskboard
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows (CMD):

```cmd
.venv\Scripts\activate
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run

The server reads the expected API key from the `TASKBOARD_API_KEY`
environment variable on every request. The application does not load `.env`
files by itself, so the variable must be present in the environment of the
server process. Choose your own local value; never reuse a real secret.

```bash
export TASKBOARD_API_KEY='replace-with-a-local-key'
uvicorn app.main:app --reload
```

Alternatively, after creating a local `.env` from `.env.example` and setting
your own value, pass it explicitly to Uvicorn:

```bash
uvicorn app.main:app --reload --env-file .env
```

If `TASKBOARD_API_KEY` is missing or empty, every `/tasks` request fails closed
with `503 Server misconfigured`; `/health` stays available.

Swagger UI: http://127.0.0.1:8000/docs

## API endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| POST | /tasks | Create a task |
| GET | /tasks | List all tasks |
| GET | /tasks/{task_id} | Get a task |
| PATCH | /tasks/{task_id} | Update a task |
| DELETE | /tasks/{task_id} | Delete a task |
| GET | /health | Check API health |

Every `/tasks` request requires the `X-API-Key` header. A missing or wrong key
returns `401 Invalid or missing API key` with `WWW-Authenticate: ApiKey`.
`/health` is public.

```bash
curl -H "X-API-Key: $TASKBOARD_API_KEY" http://127.0.0.1:8000/tasks
```

## Tests

```bash
pytest -v
```

The test suite contains 30 automated tests covering
CRUD operations, input validation and API key authentication.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `TASKBOARD_API_KEY` | API key expected in the `X-API-Key` header of `/tasks` requests. Required. |

`.env.example` contains placeholders only. Copying it to `.env` does not set
any variable: export the values in your shell or start Uvicorn with
`--env-file .env` as shown above.

Never commit the `.env` file or real secrets.

The current version uses in-memory storage and
does not require a database.

## Project structure

```text
taskboard/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── schemas.py
│   └── routers/
│       ├── __init__.py
│       └── tasks.py
├── tests/
│   ├── __init__.py
│   └── test_tasks.py
├── docs/
├── .gitignore
├── .env.example
├── README.md
└── requirements.txt
```

## Known limitations

- Tasks are lost when the server restarts.
- A single shared API key authenticates clients; there are no user accounts
  and no per-user authorization yet.



## Input validation

The API validates user inputs using Pydantic and FastAPI.

| Field | Validation rules |
| --- | --- |
| title | Required on creation, trimmed, 1–200 characters, never null |
| description | Optional, maximum 2000 characters |
| status | todo, in_progress or done. Default: todo. Never null |
| task_id | Positive integer |
| Unknown fields | Rejected |

Invalid inputs return HTTP 422.
Unknown tasks return HTTP 404.

PATCH requests only update the provided fields.

## Task filtering

Tasks can be filtered by status using a query parameter.

Examples:
- GET /tasks?status=todo
- GET /tasks?status=in_progress
- GET /tasks?status=done

Invalid status values return HTTP 422.
Without a filter, all tasks are returned.
