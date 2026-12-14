# TaskBoard threat model

## 1. Data flow diagram

Scope: TaskBoard as it will be deployed, including its delivery chain. The
initial risk-scoring baseline is `main` at
`c780631ccb31d0a167f8e9b75e304eb429a704d8`. The reviewed implementation after
SR-1 is `main` at `6cc118a4a3f2e784083e2b17834d459826f22874` (PR #11).

The current API stores tasks in the process-local `_tasks` dictionary in
`app/routers/tasks.py`; tasks disappear on restart. The tasks database, Internet
deployment with HTTPS, persistent runtime logs and CI deployment below are
**targets**, not implemented capabilities. The existing CI runs Ruff and tests;
it does not deploy the application. A shared API key now protects `/tasks`
through the router dependency in `app/security.py`; per-user authorization
is not implemented. `/health` and the generated API documentation (`/docs`,
`/redoc`, `/openapi.json`) are public.

```mermaid
flowchart LR
  subgraph internet [Internet, untrusted]
    client[API client]
    pypi[PyPI package registry]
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
  client -->|F1 JSON requests with X-API-Key check - HTTPS target| api
  api -->|F2 HTTPS JSON responses - target transport| client
  api -->|F3 Task reads and writes - target DB| db
  db -->|F4 Task records and results - target DB| api
  api -->|F5 Runtime log lines - target| logs
  dev -->|F6 Code and workflow changes via PR| repo
  repo -->|F7 Code and workflow for CI execution| ci
  ci -->|F8 Check results and test reports| repo
  ci -->|F9 Application deployment - target only| api
  ci -->|F10 HTTPS dependency download requests| pypi
  pypi -->|F11 Python packages and metadata| ci
```

Rectangles denote external entities, rounded nodes processes, cylinders data
stores, arrows data flows, and subgraphs trust zones. The developer is external
to the application while belonging to the delivery zone. A zone groups related
components; it does not imply that every actor or workflow inside it is trusted.
In particular, PR changes and workflow inputs remain subject to review and
restricted CI permissions.

| Flow | From → To | What moves | Crosses a boundary? |
| --- | --- | --- | --- |
| F1 | API client → TaskBoard API | CRUD requests: JSON fields, task ID and optional status filter. All registered task routes check `X-API-Key` against runtime `TASKBOARD_API_KEY`: absent/invalid client key → 401, absent/empty server key → 503, valid key → normal behaviour. Health and generated documentation remain public. HTTPS is still a deployment target. | Yes: Internet → runtime. |
| F2 | TaskBoard API → API client | JSON task IDs, titles, descriptions, statuses, health response, generated API documentation (`/docs`, `/redoc`, `/openapi.json`) or errors; HTTPS is a target. | Yes: runtime → Internet. |
| F3 | TaskBoard API → Tasks data store | Task queries and mutations. Target DB connection; currently dictionary access in the API process. | No zone crossing; a separate DB service would add a service boundary. |
| F4 | Tasks data store → TaskBoard API | Task records, query results and write outcomes. Target DB responses; currently dictionary access. | No zone crossing; a separate DB service would add a service boundary. |
| F5 | TaskBoard API → Runtime logs | Target runtime request/error metadata. Persistent logging and an application audit trail are not implemented. | No zone crossing in this model; reassess if logs move to an external service. |
| F6 | Developer → GitHub repository | Source code, tests, documentation and workflow changes proposed through PRs. | No zone crossing; workstation → hosted repository is still a control boundary. |
| F7 | GitHub repository → CI runner | Event-selected code and workflow, checked out to run Ruff and pytest. PR code can be untrusted. | No zone crossing; repository → runner execution is a control boundary. |
| F8 | CI runner → GitHub repository | Check conclusions and uploaded JUnit test reports. | No zone crossing; runner → hosted GitHub service is a control boundary. |
| F9 | CI runner → TaskBoard API | Target deployment of reviewed application code and runtime configuration; no deployment job currently exists. | Yes: delivery chain → runtime, target only. |
| F10 | CI runner → PyPI package registry | HTTPS package resolution/download requests during `pip install -r requirements.txt` and `pip install ruff`. Actual requests can depend on the CI package cache. | Yes: delivery chain → Internet. |
| F11 | PyPI package registry → CI runner | Dependency metadata and Python packages, including transitive dependencies, installed and executed during CI. Versions and package hashes are not pinned. | Yes: Internet → delivery chain. |

Current controls evidenced in `.github/workflows/ci.yml`: read-only contents
permission, checkout without persisted credentials, actions pinned by SHA,
job timeouts, Ruff, Python 3.11/3.12/3.13 tests and a coverage threshold of 80%.
Runtime authentication is separately evidenced by `app/security.py` and
`tests/test_auth.py`. Database controls, deployment credentials and an audit
trail are not implemented. No real secret belongs in
the repository, CI reports or logs.

## 2. Threats

Scale: **L** 3 = easy for anyone on the Internet, 2 = access or skill
required, 1 = internal access or rare situation. **I** 3 = data of all users,
secrets or the whole service, 2 = one user or a degraded service, 1 = minor
nuisance. **Risk** = L × I. Scores reflect the controls present on `main` at
`c780631` and in the `main` ruleset as read through the GitHub API on
2026-12-14. A threat on a **target** component is scored as if that component
were deployed with no control beyond those listed as existing.

The scores, threat descriptions and baseline-control counts below preserve the
initial assessment and its top-five selection; they are not recalculated
residual scores after SR-1. Response cells explicitly labelled "Step 4 update"
and section 4 record the implemented mitigation and remaining risks.

Order: Risk descending; ties are broken, in this order, by (1) higher I,
(2) higher L, (3) weakness present today before weakness that needs a target
component, (4) fewer items listed as "Existing" in the Response cell (a ruleset
counts one item per active rule), (5) lowest flow number cited. IDs follow the
resulting order.

| ID | Element | STRIDE | Threat | L | I | Risk | Response |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | TaskBoard API, F1 | S | Anyone on the Internet sends `POST`, `PATCH` or `DELETE /tasks` over F1. The API checks no credential, so it treats every caller as a legitimate user; the attacker creates, rewrites or deletes any user's tasks. Lost: integrity and availability of all tasks. | 3 | 3 | 9 | **Mitigate.** Existing: none (Pydantic validation only constrains the format). Future: [SR-1](security-requirements.md#sr-1-every-tasks-request-is-authenticated), API key required on F1 (step 4). Step 4 update: SR-1 merged in PR #11 and verified by tests/test_auth.py. Residual: theft or sharing of the key (T6, T7); no individual authorization. |
| T2 | TaskBoard API, F2 | I | An anonymous client calls `GET /tasks`, or walks sequential IDs with `GET /tasks/{id}`, and receives over F2 every title, description and status stored by every user. Lost: confidentiality of all tasks. | 3 | 3 | 9 | **Mitigate.** Existing: none. Future: [SR-2](security-requirements.md#sr-2-task-data-is-readable-only-by-its-owner) adds per-owner access; SR-1 first limits reads to key holders. Step 4 update: SR-1 now blocks anonymous reads. Residual: any key holder still reads all tasks because `Task` has no owner field. |
| T3 | TaskBoard API, Tasks data store (F1, F3) | D | An anonymous script loops on `POST /tasks` with 200-character titles and 2,000-character descriptions. Nothing limits the request rate or the task count, so `_tasks` grows in process memory until the API slows down or is killed, and `GET /tasks` responses grow without pagination. The restart then wipes every task because the store is in memory. Lost: the whole service and all task data. | 3 | 3 | 9 | **Mitigate.** Existing: per-field length limits (`max_length` 200 and 2000). Future: [SR-3](security-requirements.md#sr-3-task-resource-use-is-bounded), rate limiting, quotas, pagination and persistent storage. Step 4 update: SR-1 blocks anonymous writes, but any valid-key holder can still exhaust memory. Residual: shared-key abuse and volumetric floods require the planned controls. |
| T4 | GitHub repository, F6 | I | A developer commits a real secret (target `DATABASE_URL` password, `SECRET_KEY`, future API or deployment token) hard-coded or in a file that `.gitignore` does not cover. The repository is public and can be forked: scrapers copy the secret within minutes and it stays in Git history. Lost: secrets, then all data. | 2 | 3 | 6 | **Mitigate.** Existing: `.gitignore` patterns for `.env`, `.env.*`, `*.pem`, `*.key`; `.env.example` holds only `change-me` placeholders. Future: [SR-4](security-requirements.md#sr-4-real-secrets-are-kept-out-of-git), secret scanning and push protection (current state not verified). Residual: a leaked secret must be revoked, not only deleted from history. |
| T5 | Developer, F6 | S | An attacker phishes a collaborator or steals a GitHub token from their workstation, then pushes branches, opens PRs and approves the other collaborator's PRs under that identity. Malicious code or workflow changes can reach `main`, then the runtime through F9 (target). Lost: the whole service. | 2 | 3 | 6 | **Mitigate.** Existing: `main` ruleset rules: PR with 1 approval; strict required checks `lint`, `test (3.11)`, `test (3.12)`, `test (3.13)`; no force push; no deletion. The ruleset requires a second account to approve the PR; its behaviour after later pushes remains unverified (T10). Future: [SR-5](security-requirements.md#sr-5-developer-identities-and-repository-changes-are-protected), 2FA or passkeys and short-lived scoped tokens. Residual: combined with T10, one stolen account may add a commit after approval. |
| T6 | API client ↔ TaskBoard API, F1/F2 | I | HTTPS is only a target. If the API is exposed over plain HTTP, an on-path attacker (shared Wi-Fi, compromised router) reads requests and responses: task contents and, after step 4, the SR-1 key sent with every F1 request, which then gives T1-level access. Lost: a secret, then all tasks. | 2 | 3 | 6 | **Mitigate.** Existing: none (Uvicorn serves plain HTTP). Future: TLS termination at deployment, HTTP to HTTPS redirect, HSTS. Residual: TLS misconfiguration; key exposure on the client side. |
| T7 | Runtime logs, F5 | I | When persistent logs exist (target), the API or a reverse proxy writes full request headers, the target `DATABASE_URL` or task descriptions to F5. Anyone with read access to the log store (operator, log service, backup) collects the SR-1 key and the database password. Lost: secrets, then all data. | 2 | 3 | 6 | **Mitigate.** Existing: none (no runtime logging yet). Future: allow-list of logged fields, redaction of API key headers and connection strings, restricted log access. Residual: secrets echoed in exception messages. |
| T8 | API client (F1, F5) | R | A client deletes or rewrites other users' tasks through F1, then denies it. F1 carries no identity and F5 is not implemented, so TaskBoard cannot show who acted, when or on which task. Lost: incident investigation for all users (the data loss itself is T1). | 3 | 2 | 6 | **Mitigate.** Existing: none. Future: SR-1 gives each request a key identity; persistent logs with timestamp, key identifier, method and task ID, stored append-only. Residual: a shared key identifies the key, not the person. |
| T9 | PyPI package registry → CI runner (F10, F11, then F9) | T | `requirements.txt` lists `fastapi`, `uvicorn[standard]`, `pytest`, `httpx`, `pytest-cov` and `ruff` without versions or hashes, and the lint job runs `pip install ruff`. Every CI run, and a future F9 deployment, installs what PyPI serves that day: a hijacked maintainer account or a malicious release runs code on the runner and ships in the deployed API. F10 requests the packages and F11 carries downloaded code across the Internet/delivery boundary during dependency installation. Lost: integrity of the whole service. | 1 | 3 | 3 | **Mitigate.** Existing: actions pinned by SHA (GitHub Actions only, not pip packages). Future: versions pinned with hashes (`pip install --require-hashes`), reviewed dependency updates, SCA. Residual: a malicious version accepted during an update review. |
| T10 | GitHub repository, F6 | T | The `main` ruleset requires one approval but sets `dismiss_stale_reviews_on_push: false` and `require_last_push_approval: false`. A collaborator, or an attacker holding a collaborator account (T5), gets a harmless PR approved, then pushes a new commit (application code, or tests and `ci.yml` weakened so the required checks still pass) and attempts to merge it under the earlier approval. Whether the extra approval option blocks this scenario has not been verified. Lost if successful: integrity of `main`, then the whole service. | 1 | 3 | 3 | **Mitigate.** Existing: `main` ruleset rules: PR with 1 approval; strict required checks; no force push; no deletion. Future: dismiss stale approvals on push, require approval of the most recent push, code-owner review on `.github/`. Residual: a malicious change hidden in a large approved diff. |
| T11 | Tasks data store (F3, F4) | E | `.env.example` ships `DATABASE_URL=postgresql://taskboard:change-me@...` and `SECRET_KEY=change-me`. If the target database is deployed with these placeholders, anyone who reaches the database port inside the runtime zone logs in as `taskboard` and reads or alters every record directly, bypassing the API and SR-1. Lost: all data. | 1 | 3 | 3 | **Mitigate.** Existing: none for the target database. Future: generated credentials kept in a secret manager, database unreachable from outside the runtime zone, application start refused on `change-me` values. Residual: credentials reused across environments. |
| T12 | CI runner → TaskBoard API, F9 | T | Target only: once a deployment job exists, an attacker who steals its long-lived deployment credential, or gets a workflow change merged, deploys their own build to the runtime. Lost: the whole service. | 1 | 3 | 3 | **Mitigate.** Existing: none (no deployment job and no deployment credential exist yet). Future: short-lived OIDC credentials, protected GitHub environment with required reviewers, deployment only from `main`. Residual: compromise of the approved `main` commit itself (T9, T10). |
| T13 | TaskBoard API, F2 | I | Any Internet client reads `/docs`, `/redoc` and `/openapi.json` (HTTP 200 without credentials, checked locally) and gets the full list of routes, parameters and schemas, which speeds up T1 to T3. The same information is already in the public repository. Lost: nothing beyond a minor reconnaissance gain. | 3 | 1 | 3 | **Accept** (section 3). Existing: none. Residual: the API surface stays public. |
| T14 | CI runner, F7 | E | Anyone can fork the public repository and open a PR that changes tests, `conftest.py` or `ci.yml`. The `pull_request` event runs that code on a GitHub-hosted runner, so the author gains code execution inside the delivery chain. With the current workflow this yields only a read-only token for an already public repository and the ability to falsify their own PR's checks and test reports on F8. | 2 | 1 | 2 | **Accept** (section 3). Existing: `permissions: contents: read`; `persist-credentials: false`; no secret referenced; `pull_request` rather than `pull_request_target`; ephemeral runner; job timeouts. Residual: depends on the fork-run approval setting, which is not readable with write permission. |

STRIDE coverage: S (T1, T5), T (T9, T10, T12), R (T8), I (T2, T4, T6, T7,
T13), D (T3), E (T11, T14). Elements: API client (T6, T8), TaskBoard API (T1,
T2, T3, T6, T12, T13), Tasks data store (T3, T11), Runtime logs (T7), Developer
(T5), GitHub repository (T4, T10), CI runner (T9, T12, T14), PyPI package
registry (T9). Delivery chain:
T4, T5, T9, T10, T12, T14.

### Scoring rationale

- **T1, T2, T3**: L3 because a single unauthenticated HTTP client is enough and
  no rate limit, credential or network filter exists; I3 because every user's
  tasks, or the whole service, are affected.
- **T4**: L2 because a developer error must happen first and `.gitignore`
  already blocks the usual file names; once pushed, exploitation needs nothing.
  I3 because the secrets protect all data.
- **T5**: L2 because phishing or token theft needs skill, and the ruleset still
  requires the other collaborator's approval. I3 because the result is code
  running in production.
- **T6, T7**: L2 because the attacker needs a network position or log access.
  I3 because the SR-1 key or the database password exposes all data.
- **T8**: L3 because denial costs nothing today. I2 because the loss is the
  ability to investigate, not the data itself (already counted in T1).
- **T9, T10, T11, T12**: L1 because each needs an upstream compromise, write
  access to the repository, access inside the runtime zone or a credential that
  does not exist yet. I3 because each ends in arbitrary code or full data access.
- **T13**: L3 because the pages are public; I1 because the content already
  appears in the public source.
- **T14**: L2 because a crafted PR must be opened and, depending on a setting
  not readable here, approved to run. I1 because the token is read-only and no
  secret is available.

### Top 5 and ties

Top 5: T1, T2, T3, T4, T5.

- T1, T2 and T3 share Risk 9, I3, L3 and are present today. T3 has one existing
  control (field lengths); T1 and T2 have none. T1 comes before T2 because F1
  comes before F2.
- Five threats share Risk 6, which straddles the top-5 boundary. T8 is last
  because its I is 2. T4 and T5 come before T6 and T7 because they are
  exploitable on the real repository today, whereas T6 needs an externally
  reachable deployment and T7 needs persistent logs, neither of which is
  implemented in this repository. T4 (two existing items) comes before T5
  (four ruleset rules). T6 comes before T7 because F1 comes before F5.
- Among Risk 3: T9 and T10 (present) come before T11 and T12 (target). T9 has
  one existing item, T10 four. T11 comes before T12 because F3 comes before F9.
  T13 follows them because its I is 1.

### Threat found during this review

T10 was not identified in section 1 or in `docs/security-notes.md`, which list
"branch protection and peer review" as existing controls. The ruleset values
come from `GET /repos/lorenzo-panza/taskboard/rules/branches/main` on
2026-12-14. The scenario was not tested with a real PR. The same rule also sets
`require_extra_approval_for_unattributed_changes: true`, an undocumented
preview parameter whose effect on a commit pushed after approval by the PR
author is unknown; Student A should confirm the behaviour before relying on it.

## 3. Accepted risks

| ID | Reason for acceptance | Reassess when |
| --- | --- | --- |
| T13 | The repository is public, so the OpenAPI schema reveals nothing that the source does not already show. The pages hold no task data and no secret, and the README documents Swagger UI as the way to try the API. | The repository becomes private; a route that must not be public is added; the documentation shows real data; or the deployment step exposes the API on the Internet. |
| T14 | The workflow grants `contents: read` only, persists no credentials, references no secret and runs on ephemeral GitHub-hosted runners under `pull_request`. A forked PR gains no access beyond what is already public, and falsified checks on its own PR still require one approval before any merge. | Any secret, write permission, self-hosted runner, `pull_request_target` or `workflow_run` trigger, or deployment job (F9) is added to CI; or the fork-run approval setting is confirmed to be off. |

No other threat is accepted. Residual risks of mitigated threats stay listed in
their Response cell until the future controls named there are merged.

## 4. Review

Reviewed implementation: `main` at
`6cc118a4a3f2e784083e2b17834d459826f22874`, after the documentation PR #10
and authentication PR #11. This section records the checks and the partner's
actual findings; it does not claim that planned controls are implemented.

### 1. Does the diagram match the code on main?

F1 now shows `X-API-Key` and the router-level key check. A missing/wrong client
key returns 401; missing/empty server configuration returns 503; health remains
public. The store is still in memory. HTTPS deployment, a database, persistent
logs and CI deployment remain explicitly marked targets. F10/F11 show external
dependency downloads actually used by the current CI; package versions and
hashes are still not pinned. The diagram describes the target while naming the
current implementation gaps, rather than asserting that deployment exists.

### 2. Did we cover STRIDE and every element?

Yes. The table contains 14 threats covering S, T, R, I, D and E. All eight
elements are referenced: client (T6/T8), API (T1/T2/T3/T6/T12/T13), task store
(T3/T11), logs (T7), developer (T5), repository (T4/T10), runner (T9/T12/T14)
and PyPI (T9). Six threats concern the delivery chain. The diagram contains
three trust zones and 11 numbered flows, each with a flow-table entry.

### 3. Is every risk of 6 or more addressed?

Yes, through an implemented mitigation or an explicit plan. The numbers remain
the initial risk scores, so a score of 9 is not a claim that the original
anonymous access is still possible after SR-1. No high risk is silently accepted.

| Threat | Baseline risk | Treatment after step 4 |
| --- | --- | --- |
| T1 | 9 | SR-1 implemented and verified in CI. Shared-key theft and lack of per-user rights remain residual risks. |
| T2 | 9 | Anonymous reads blocked by SR-1; owner-based access remains planned in SR-2. |
| T3 | 9 | Anonymous writes blocked by SR-1; rate limits, quotas, pagination and persistent storage remain planned in SR-3. Valid-key holders can still exhaust resources. |
| T4 | 6 | Existing ignore patterns/placeholders are partial controls; scanner and push protection remain planned in SR-4, with settings unverified. |
| T5 | 6 | PR/check rules are partial controls; account protection, scoped tokens and approval freshness remain planned in SR-5. |
| T6 | 6 | HTTPS termination and its verification are planned before Internet deployment. A shared key must not be sent over an untrusted plain-HTTP connection. |
| T7 | 6 | Field allow-list/redaction and log access control are planned before persistent logging is introduced. No audit logging was added as a bonus. |
| T8 | 6 | An audit trail is planned when individual identities and persistent logging are added. The shared key does not identify a person. |

T13/T14 are the only accepted risks; their rationale and reassessment conditions
remain in section 3. Acceptance is limited to the stated current configuration.

### 4. Is a mitigation verified by a test running in CI?

Yes: T1 → [SR-1](security-requirements.md#sr-1-every-tasks-request-is-authenticated)
→ [tests/test_auth.py](../tests/test_auth.py) → required CI checks.
The five test functions execute six cases because missing and empty server
configuration are both checked. The complete suite passes 30 cases with 100%
coverage on the restored version, above the 80% gate.

| Evidence | Commit | CI run | Observed result |
| --- | --- | --- | --- |
| Correct implementation | `05dd4ba20d0856bf895a97fd55628e41a8de4536` | [49263060772](https://github.com/lorenzo-panza/taskboard/actions/runs/49263060772) | Green: lint and Python 3.11/3.12/3.13 tests. |
| Temporary fail-open regression | `6e9a16dd3cd817e34e6701ed752ddb6725c61c05` | [49263235522](https://github.com/lorenzo-panza/taskboard/actions/runs/49263235522) | Completed red: the missing/empty cases of `test_server_without_api_key_fails_closed` get 200 instead of 503; 2 failed, 28 passed. |
| Revert of the regression | `15b0ead8f8141cb3463fe12dd45516e9d67a2ac9` | [49263406873](https://github.com/lorenzo-panza/taskboard/actions/runs/49263406873) | Green again; correct implementation restored. |
| Merge on main | `6cc118a4a3f2e784083e2b17834d459826f22874` | [49265244544](https://github.com/lorenzo-panza/taskboard/actions/runs/49265244544) | Green on the merged code. |

The regression only replaced the missing/empty-configuration rejection with a
return; no test was weakened. Its run finished before the revert was pushed.
The merge commit preserves the original implementation, regression and revert
in history. The final tree matches the original correct implementation.

Human review evidence is visible in
[Léo's documentation approval](https://github.com/lorenzo-panza/taskboard/pull/10#pullrequestreview-6328422613)
and [Lorenzo's corrected-authentication approval](https://github.com/lorenzo-panza/taskboard/pull/11#pullrequestreview-6328725195).

### 5. What would trigger a model update?

1. Adding users/accounts and task ownership: revisit authentication, object-level
   authorization, per-owner quotas and the identity recorded in the audit trail.
2. Adding Internet deployment, the persistent database or a CI deployment job:
   revisit TLS, runtime/database/log boundaries, secrets and deployment identity
   on F9, plus the assumptions behind accepted risks T13/T14.

### 6. Which threat did the partner find that was initially missed?

Léo identified T10 while reading the actual `main` ruleset during STRIDE:
`dismiss_stale_reviews_on_push` and `require_last_push_approval` are false.
The initial DFD/security notes mentioned branch protection and peer review but
did not examine approval freshness after a new push. Léo confirmed this finding
in his step-4 completion email on 2026-12-14. We retained it as a potential
tampering risk and linked the planned response to SR-5.

Neither partner attempted a bypass. The effect of
`require_extra_approval_for_unattributed_changes: true` remains unknown, and no
commit was pushed after the authentication approval. This lab therefore does
not demonstrate that T10 is exploitable. Léo also identified the shared-key
quota side effect while reviewing SR-3; that is a limitation of a proposed
control, now recorded as residual risk, rather than a newly proven exploit.
