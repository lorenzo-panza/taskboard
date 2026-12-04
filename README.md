# taskboard
DevSecOps Lab - TaskBoard v0.1

# TaskBoard v0.1

![CI](https://github.com/lorenzo-panza/taskboards/actions/workflows/ci.yml/badge.svg?branch=main)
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

```bash
uvicorn app.main:app --reload
```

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

## Tests

```bash
pytest -v
```

The test suite contains 20 automated tests covering
CRUD operations and input validation.

## Environment variables

Copy `.env.example` to `.env`.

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
- Authentication and authorization are not implemented.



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
