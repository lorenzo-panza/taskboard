# TaskBoard security requirements

These requirements cover the top five risks in the
[STRIDE table](threat-model.md#2-threats): T1, T2, T3, T4 and T5, in that order.
The chapter names below follow the ASVS 5.0 table supplied in the Session 3 lab.
They are chapter mappings, not claims of full ASVS compliance.

Risk baseline: `main` at `c780631ccb31d0a167f8e9b75e304eb429a704d8`. SR-1 is
implemented on `main` at `6cc118a4a3f2e784083e2b17834d459826f22874` after
PR #11. The remaining requirements are planned controls;
this document does not claim that their tests, accounts, infrastructure or
repository settings have already been implemented or verified.

| Requirement | Threat | Baseline risk | Status after step 4 |
| --- | --- | --- | --- |
| SR-1 | T1, also reduces T2 | 9 | Implemented; five security test functions, six cases, green in CI. |
| SR-2 | T2 | 9 | Not implemented; user identities and ownership are future work. |
| SR-3 | T3 | 9 | Field lengths exist; aggregate resource limits and persistence are planned. |
| SR-4 | T4 | 6 | Ignore patterns and placeholders exist; automated secret detection not verified. |
| SR-5 | T5 | 6 | PR/check rules exist; identity controls and approval freshness need verification. |

## SR-1 Every tasks request is authenticated

- **Threat:** T1 (spoofing, risk 9); also blocks anonymous reads in T2.
- **Requirement:** Every registered route under `/tasks`, for all its supported
  methods, requires a valid `X-API-Key` header. The expected key is read from
  `TASKBOARD_API_KEY` at request time. If the variable is missing or empty, return
  HTTP 503 with detail `Server misconfigured` before processing any task or
  comparing a client key. Otherwise a missing or incorrect client key returns
  HTTP 401 with detail `Invalid or missing API key` and header
  `WWW-Authenticate: ApiKey`. A correct key preserves the existing route behaviour
  (including 200, 201, 204, 404 and validation responses). Compare encoded bytes
  with `secrets.compare_digest`. `GET /health` stays public and returns 200 even
  without a configured server key. No rejected request returns task data or
  changes storage. Never log the key.
- **ASVS 5.0:** V6 Authentication; V13 Configuration for the fail-closed setting.
- **Current control:** `require_api_key` in `app/security.py`, attached to the
  entire `/tasks` router by `Depends`. The environment is read inside the
  dependency on each request; server configuration is checked first.
- **Verified by:** [tests/test_auth.py](../tests/test_auth.py):
  `test_missing_api_key_returns_401`, `test_valid_api_key_returns_200`,
  `test_wrong_api_key_returns_401`, `test_health_is_public`, and
  `test_server_without_api_key_fails_closed` parameterized for missing/empty
  configuration. These are five functions and six executed cases. Fixtures
  preserve storage reset and use a fake key without any CI secret. The complete
  suite has 30 passing cases and 100% coverage on the corrected version, with
  Ruff passing; see the [final PR CI run](https://github.com/lorenzo-panza/taskboard/actions/runs/49263406873)
  and [merged-main CI run](https://github.com/lorenzo-panza/taskboard/actions/runs/49265244544).
  A local test-client check on Windows also exercised POST/PATCH/DELETE with
  absent and wrong keys: all six requests returned 401 with the ApiKey challenge
  and left seeded storage unchanged. Missing/empty server configuration returned
  503 while `/health` returned 200. This extra check was local, not an additional
  committed test or a claim of broader CI coverage.
  The preserved [red CI run](https://github.com/lorenzo-panza/taskboard/actions/runs/49263235522)
  demonstrates the fail-closed test catching the temporary fail-open change;
  the revert restores the correct code. See the [review evidence](threat-model.md#4-review).
- **Abuse story:** As an anonymous attacker, I send `GET /tasks` without a key
  to read all tasks. **Expected:** 401, the ApiKey challenge and no task data.
  If the server has no key configured, even a request carrying a client key
  receives 503 instead of being allowed through.
- **Residual risk:** A shared API key proves possession, not a person's identity
  or ownership. All key holders still have the same access until SR-2. HTTPS
  remains a deployment requirement (T6), outside this implementation step.

## SR-2 Task data is readable only by its owner

- **Threat:** T2 (information disclosure, risk 9).
- **Requirement:** Before introducing multiple user accounts, store an immutable
  owner identifier on every task and derive the caller identity from server-side
  authentication rather than a client-supplied owner field. A task list returns
  only that caller's tasks. Reading, updating or deleting another user's task by
  ID returns 404 with no task content and no mutation. Clients cannot assign or
  change a task owner. Anonymous callers remain subject to SR-1's 401/503 rules.
- **ASVS 5.0:** V8 Authorization; V4 API and Web Service.
- **Current control:** None. There are no users or owner fields; SR-1 alone
  does not satisfy this requirement.
- **Verified by:** Not yet; planned when accounts and task ownership are added.
  Tests will create users A/B and tasks for each, check filtered lists, cross-user
  GET/PATCH/DELETE responses and unchanged storage, and attempted owner injection.
- **Abuse story:** As user A with valid credentials, I request user B's task ID
  and then try to delete it. **Expected:** both requests return 404, reveal no
  task data, and B can still retrieve the unchanged task.

## SR-3 Task resource use is bounded

- **Threat:** T3 (denial of service, risk 9).
- **Requirement:** For a future deployed service, enforce a documented default
  limit of 60 `/tasks` requests per API key per rolling 60 seconds, returning 429
  with `Retry-After` for excess requests before mutating storage. Cap the total
  stored task count at 1,000: further creates return 429 without adding a task.
  Paginate lists with a default of 50 and a maximum of 100 tasks per response;
  reject invalid page sizes with 422. Retain the current title/description length
  limits. Before production use, successful creates and updates must survive an
  application restart in the target persistent store. These are proposed limits
  for later implementation and review, not current runtime settings.
- **ASVS 5.0:** V2 Validation and Business Logic; V4 API and Web Service.
- **Current control:** Pydantic limits titles to 200 characters and descriptions
  to 2,000. It does not bound task count, aggregate requests or response size.
- **Verified by:** Not yet; planned for the deployment/resource-control work.
  Use a controlled clock to test the 60/61-request boundary and recovery after
  the window; test the 1,000/1,001-task boundary with no extra write, page bounds
  and traversal, then restart the API against a disposable persistent store and
  verify previously acknowledged records remain. Do not load-test a live service.
- **Abuse story:** As an attacker with a leaked valid key, I loop on valid
  `POST /tasks` to fill memory and crash the API. **Expected:** requests over the
  rate or storage limit return 429 without extra writes; lists remain bounded
  and previously acknowledged records survive an application restart.
- **Residual risk:** Application limits cannot absorb every network flood;
  hosting/network protections still require a deployment decision. With SR-1's
  single shared key, one holder can consume the rate limit or fill the global
  task cap and deny service to other holders. Once SR-2 provides individual
  identities, add per-owner quotas and fair per-client limits; a global cap
  remains only a final capacity guard, not isolation between users.

## SR-4 Real secrets are kept out of Git

- **Threat:** T4 (information disclosure, risk 6).
- **Requirement:** Keep runtime credentials outside Git. `.env.example` contains
  placeholders only and tests contain explicitly fake keys. Before allowing a
  merge, an automated scanner must inspect introduced files and commits,
  including workflow files, and fail on detected secret material. Enable push
  protection where supported and examine scanner suppressions during review.
  If a real secret is exposed, revoke/rotate it before treating deletion as a
  remedy; record the incident without recording the secret value.
- **ASVS 5.0:** V13 Configuration.
- **Current control:** `.gitignore` excludes common secret file patterns and
  `.env.example` uses placeholders. Ignore patterns do not scan tracked files.
  Scanner and push-protection settings have not been verified.
- **Verified by:** Not yet for automated enforcement; manual review of
  `.gitignore`, `.env.example` and test fixtures supplies partial evidence only.
  When scanning is added, use a scanner-provided inert test fixture in a
  disposable local repository to confirm a finding fails the gate, and verify
  ordinary placeholders remain allowed. Never test with a real credential.
- **Abuse story:** As someone who can read the public repository, I search new
  commits for credentials to access the future database. **Expected:** the gate
  detects supported secret patterns and blocks their merge; reviewed repository
  files contain only placeholders or fake test credentials.
- **Residual risk:** Pattern-based scanners can miss arbitrary secret formats;
  manual review and runtime secret management remain necessary.

## SR-5 Developer identities and repository changes are protected

- **Threat:** T5 (spoofing, risk 6); also reduces the conditional T10 scenario.
- **Requirement:** Each collaborator uses an individual account with 2FA/passkey
  protection. Automation uses expiring, repository-scoped credentials with only
  the permissions required. Changes to `main` require a PR, a human approval
  from the other collaborator and successful required checks for the current
  head. New commits after approval must require renewed peer approval, including
  workflow/test changes. No bypass or direct push may substitute for this gate.
- **ASVS 5.0:** V6 Authentication; V13 Configuration for delivery settings.
- **Current control:** The active `main` ruleset requires one approval, strict
  checks `lint`, `test (3.11)`, `test (3.12)`, `test (3.13)`, and prevents force
  pushes/deletion. CI uses read-only contents permission and does not persist
  checkout credentials. This does not prove collaborators have 2FA or scoped
  expiring tokens. Stale-review dismissal and last-push approval are disabled;
  another extra-approval option exists, whose behaviour is not verified.
- **Verified by:** Manual ruleset review supplies partial evidence; not yet for
  identity settings and approval freshness. Plan an authorized settings review
  with each account owner, without collecting credentials or recovery codes.
  Verify that a later harmless commit requires fresh approval in a disposable
  repository with equivalent settings. Do not weaken this lab's protection or
  claim T10 has been exploited without evidence.
- **Abuse story:** As an attacker controlling one collaborator account, I push
  a workflow change after obtaining approval for a harmless commit, then try to
  merge using the earlier approval. **Expected:** merging is blocked until the
  other collaborator approves the current head and all required checks pass.
- **Residual risk:** A compromised account can still propose changes and deceive
  a reviewer; diff review and credential revocation remain essential.
