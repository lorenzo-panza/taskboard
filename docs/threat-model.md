# TaskBoard threat model

## 1. Data flow diagram

Scope: TaskBoard as it will be deployed, including its delivery chain. The
baseline is `main` at `c780631ccb31d0a167f8e9b75e304eb429a704d8`.

The current API stores tasks in the process-local `_tasks` dictionary in
`app/routers/tasks.py`; tasks disappear on restart. The tasks database, Internet
deployment with HTTPS, persistent runtime logs and CI deployment below are
**targets**, not implemented capabilities. The existing CI runs Ruff and tests;
it does not deploy the application. No authentication or authorization currently
protects `/tasks`. `/health` is public.

```mermaid
flowchart LR
  subgraph internet [Internet, untrusted]
    client[API client]
  end
  subgraph runtime [TaskBoard runtime]
    api([TaskBoard API])
    db[(Tasks data store - target DB)]
    logs[(Runtime logs - target)]
  end
  subgraph delivery [Delivery chain]
    dev[Developer]
    repo[(GitHub repository)]
    ci([CI runner])
  end
  client -->|F1 HTTPS JSON requests - target transport| api
  api -->|F2 HTTPS JSON responses - target transport| client
  api -->|F3 Task reads and writes - target DB| db
  db -->|F4 Task records and results - target DB| api
  api -->|F5 Runtime log lines - target| logs
  dev -->|F6 Code and workflow changes via PR| repo
  repo -->|F7 Code and workflow for CI execution| ci
  ci -->|F8 Check results and test reports| repo
  ci -->|F9 Application deployment - target only| api
```

Rectangles denote external entities, rounded nodes processes, cylinders data
stores, arrows data flows, and subgraphs trust zones. The developer is external
to the application while belonging to the delivery zone. A zone groups related
components; it does not imply that every actor or workflow inside it is trusted.
In particular, PR changes and workflow inputs remain subject to review and
restricted CI permissions.

| Flow | From → To | What moves | Crosses a boundary? |
| --- | --- | --- | --- |
| F1 | API client → TaskBoard API | CRUD requests: JSON title, description, status; path task ID; optional status filter. HTTPS is a deployment target; no API key check exists yet. | Yes: Internet → runtime. |
| F2 | TaskBoard API → API client | JSON task IDs, titles, descriptions, statuses, health response or errors; HTTPS is a target. | Yes: runtime → Internet. |
| F3 | TaskBoard API → Tasks data store | Task queries and mutations. Target DB connection; currently dictionary access in the API process. | No zone crossing; a separate DB service would add a service boundary. |
| F4 | Tasks data store → TaskBoard API | Task records, query results and write outcomes. Target DB responses; currently dictionary access. | No zone crossing; a separate DB service would add a service boundary. |
| F5 | TaskBoard API → Runtime logs | Target runtime request/error metadata. Persistent logging and an application audit trail are not implemented. | No zone crossing in this model; reassess if logs move to an external service. |
| F6 | Developer → GitHub repository | Source code, tests, documentation and workflow changes proposed through PRs. | No zone crossing; workstation → hosted repository is still a control boundary. |
| F7 | GitHub repository → CI runner | Event-selected code and workflow, checked out to run Ruff and pytest. PR code can be untrusted. | No zone crossing; repository → runner execution is a control boundary. |
| F8 | CI runner → GitHub repository | Check conclusions and uploaded JUnit test reports. | No zone crossing; runner → hosted GitHub service is a control boundary. |
| F9 | CI runner → TaskBoard API | Target deployment of reviewed application code and runtime configuration; no deployment job currently exists. | Yes: delivery chain → runtime, target only. |

Current controls evidenced in `.github/workflows/ci.yml`: read-only contents
permission, checkout without persisted credentials, actions pinned by SHA,
job timeouts, Ruff, Python 3.11/3.12/3.13 tests and a coverage threshold of 80%.
They do not establish that runtime authentication, database controls, deployment
credentials or audit logging are already present. No real secret belongs in
the repository, CI reports or logs.

## 2. Threats

Student B will add the STRIDE assessment after reviewing the diagram.

## 3. Accepted risks

Acceptance decisions will be recorded with the threat ID, rationale and
condition for reassessment after the STRIDE assessment.
