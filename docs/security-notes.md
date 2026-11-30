# TaskBoard — initial security notes

| Question | Our answer |
| --- | --- |
| What data does the application handle? | Task titles, descriptions, statuses and IDs. |
| Who should be able to create, update or delete a task? | Authenticated and authorized users. Currently, anyone can modify tasks. |
| Which inputs come from users? | JSON request bodies and task IDs in URL paths. |
| What abuses are possible today? | Unauthorized modifications, ID enumeration, excessive requests and memory exhaustion. |
| What secrets could appear in this project later? | Database credentials, API tokens, secret keys and cloud credentials. |
| Which controls already exist, and which test proves each? | Field validation (test_invalid_create), null rejection (test_null_update), ID validation (test_invalid_id), whitespace trimming (test_trim_title), unknown field rejection (test_unknown_field_update), branch protection and peer review. |
| What automated control should we add next? | CI pipeline, automated testing, SAST, SCA and secret scanning. |

## Repository hygiene

The .gitignore file must exist before the first git add
to prevent sensitive files and local configuration
from entering the Git history.