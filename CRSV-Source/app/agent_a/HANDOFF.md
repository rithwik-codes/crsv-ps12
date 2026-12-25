# Agent A integration handoff

> Historical PR #2 notes. The [current runbook](../../README.md) supersedes the startup commands and open issues below. The integrated server now requires an operator code, a policy table and the updated schema. Use the disposable launcher for tests.

Reviewed against private `main` at `edd3cebe8e9894c4874a0fbfc7d00359f899202e`. Run commands at the repository root. Only the new Agent A module and its tests are part of this change.

## Input and Python interface

The caller authenticates the teacher and supplies a correction tied to the same question and submission. A text field claiming teacher authority has no effect. Never pass names, secrets, raw conversations or grading instructions. Use a non-identifying question ID of 1–64 ASCII letters, digits, periods, underscores or hyphens, starting with a letter or digit.

[feedback.json](examples/feedback.json) is synthetic. Both verdicts describe the **student's answer**. `corrected_answer` is the teacher's correct expansion.

```json
{
  "question_id": "q1",
  "problem": "-2*(x-3)",
  "student_answer": "-2*x-6",
  "original_grade": "correct",
  "teacher_correction": "incorrect",
  "corrected_answer": "-2*x+6"
}
```

- For a wrong acceptance, the student's incorrect expression becomes `example.wrong`.
- For a wrong rejection, set `original_grade` to `"incorrect"`, `teacher_correction` to `"correct"` and provide the actual erroneous `original_grader_answer`. The student must be correct. Without genuine wrong evidence the result is `missing_wrong_example`.
- The caller can map a boolean `is_correct` to `"correct"` or `"incorrect"`. All other input keys are forbidden. The CLI also accepts a JSON document on stdin via `-`.

```python
import json
from pathlib import Path
from app.agent_a import Abstention, learn, publish

# learn(feedback: Feedback | dict, *, provider: Provider | None = None) -> Lesson | Abstention
# Provider is a callable (Example) -> str returning a JSON proposal.
# GeminiProvider(model: str | None = None) is the default.
# publish(lesson: Lesson, *, base_url: str, client: httpx.Client | None = None) -> Receipt

# Real model call with the already prepared, synthetic file.
record = json.loads(Path("app/agent_a/examples/feedback.json").read_text())
result = learn(record)
if isinstance(result, Abstention):
    print(result.reason)
else:
    print(result.model_dump_json(indent=2))
    # Only when explicitly authorized for the isolated local service
    # receipt = publish(result, base_url="http://127.0.0.1:8000")
```

`learn` never posts. Pass an authenticated record to `learn(record)`. If the result is an `Abstention`, log its reason and stop. Otherwise `result.model_dump(mode="json")` produces the exact request. Call `publish(result, base_url=origin)` only after an explicit decision to submit. An injected HTTP client stays open for its owner. No database connection is made by Agent A.

`ProviderError` indicates setup or transport failure. `PublishError` covers bad candidates, configuration, HTTP and receipt errors. No automatic retries or redirects. An ambiguous timeout can follow a successful insert. Ask Guru to check the source question before resending.

## Exact candidate and receipt

Expected replay output, also the [shared fixture](../../shared/lesson_example.json) and the entire `POST /lessons` body. JSON key order and whitespace are insignificant.

```json
{
  "topic_tags": ["distributive-property", "negative-sign"],
  "rule_text": "Multiply the outside number, including its sign, by every term inside the brackets.",
  "rule_from": "a*(b*x+c)",
  "rule_to": "a*b*x + a*c",
  "example": {"problem": "-2*(x-3)", "wrong": "-2*x-6", "correct": "-2*x+6"},
  "source": {"agent": "A", "question_id": "q1"}
}
```

Use `distributive-property` for all candidates. Agent A adds `negative-sign` if any of `a`, `b` or `c` is negative. The model proposes only `rule_from`, `rule_to` and `error_in`, which must agree with the incorrect coefficient, constant or both. No model prose or diagnosis crosses the API boundary. The local abstention shape, e.g. `{"status":"abstained","reason":"sound_original_grade"}`, is never a request.

Expect HTTP **201** and exactly `{"id":731,"status":"pending"}` with the server's actual positive integer in place of the mocked 731. Approval, confidence, relevance, conflict handling, duplicates, feedback and retirement remain with Guru. There is no approval method on Agent A.

## Runtime settings

| Setting | Example placeholder | Owner |
| --- | --- | --- |
| `GEMINI_API_KEY` | `<private-test-key>` | A for real extraction only |
| `AGENT_A_MODEL` | `<available-gemini-model>` | Optional override. CLI `--model` takes precedence, then this variable, then `gemini-3.5-flash-lite`. |
| `AGENT_A_TEST_POSTGRES` | `1` | Opt in to the disposable database test |
| `DATABASE_URL` | `<isolated-test-dsn>` | Guru's server only. Agent A never reads it. |

## Reproduce the isolated transfer without a model key

Use a non-root Linux account with the [README](README.md) environment active. The optional dependencies supply the team's FastAPI stack, SymPy, PostgreSQL driver and a test-only PostgreSQL binary. No running server or user database is needed.

```bash
python -m pip install -r app/agent_a/requirements-transfer.txt
AGENT_A_TEST_POSTGRES=1 python -m pytest -q tests/agent_a
AGENT_A_TEST_POSTGRES=1 python -m pytest -q -s tests/agent_a/test_transfer.py
```

The fixture creates a fresh password-protected loopback cluster, applies the team's schema, injects FastAPI's in-process test client and shuts the cluster down. A mock proposal goes through the real publisher. The test harness separately invokes Guru's verifier. Without the opt-in flag, the database test skips.

The combined run passed **128 tests**. The isolated trace was pending ID 1, empty approved lookup, verified ID 1, then retrieved ID 1. Google SDK requests were intercepted in the offline tests. No live Gemini, shared service, Agent B grading or memory benefit was tested. The team's six existing `tests/test_api.py` tests also passed separately on a second disposable database.

## One genuine local transfer with Guru and Saketh

Use the team's agreed Gemini model and a test key. For a claim about a real grading mistake, replace the sample with a captured incorrect verdict and authenticated teacher correction. Keep personal data out. The supplied sample exercises the real code with synthetic evidence. The CLI's publish command makes its own model call.

**1. Guru starts a fresh local verification service.** Use an empty disposable PostgreSQL database. An existing approved distribution rule can cause a legitimate duplicate rejection. Never point this at a shared or production database. These commands assume `psql` and a private test-only `DATABASE_URL` have already been configured in this terminal by Guru.

```bash
python -m pip install -r app/agent_a/requirements-transfer.txt uvicorn
psql -X -v ON_ERROR_STOP=1 -d "$DATABASE_URL" -f app/verification/schema.sql
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**2. Rithwik runs Agent A in a separate terminal** with `GEMINI_API_KEY` set privately. `AGENT_A_MODEL` is optional. Run the second command only for the approved local test. Do not use `--replay`. Copy the returned integer.

```bash
python -m app.agent_a app/agent_a/examples/feedback.json --dry-run
python -m app.agent_a app/agent_a/examples/feedback.json --publish http://127.0.0.1:8000
```

**3. Guru and Saketh run the following independent check.** It queries `GET /lessons` with repeated `tags` parameters, checks pending isolation, calls `POST /lessons/{id}/verify` once and matches the approved ID. If rejection occurs, inspect `reject_reason` and stop. Never force approval.

```bash
read -r -p "Pending ID from Agent A " LESSON_ID
LESSON_ID="$LESSON_ID" python - <<'PY'
import os
import httpx
lesson_id = int(os.environ["LESSON_ID"])
with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False, timeout=10) as api:
    def lookup():
        response = api.get("/lessons", params={
            "tags": ["distributive-property", "negative-sign"], "limit": 20
        })
        response.raise_for_status()
        return {row["id"]: row for row in response.json()}

    assert lesson_id not in lookup(), "Expected a fresh pending candidate"
    response = api.post(f"/lessons/{lesson_id}/verify")
    response.raise_for_status()
    decision = response.json()
    assert decision["id"] == lesson_id and decision["status"] == "approved", decision
    row = lookup()[lesson_id]
    assert row["source"]["agent"] == "A"
    print(row)
PY
```

**4. Vaishnav and Saketh test B on a new question.** Retrieve only via the approved endpoint. For `-3*(2*x-5)`, a student answer of `-6*x-15` is wrong and `-6*x+15` is correct. This is a demonstration case, so keep it out of the scored holdout. Compare the same grader, prompt, settings and fresh labeled questions with either no lessons or only approved retrieved rows. Record both outcomes, returned and used IDs, latency and the paired accuracy difference. Include ties and regressions. Do not weaken the baseline.

## Owner actions outside this branch

| Owner | Current finding | Coordination needed |
| --- | --- | --- |
| Vaishnav | `get_topic_tags("-3*(2*x-5)")` returned `[]`. The implicit form returns `distribution` and `negative_distribution`. | Support explicit `*` and canonical tags `distributive-property` and `negative-sign`. Replace the temporary list with approved API results. |
| Vaishnav and Saketh | The database returns integer IDs. `GradeResult.used_lesson_ids` expects strings and compares them with the IDs in the supplied rows. | Agree on one type at the grader boundary, e.g. pass copies with string IDs and preserve the database integers for API calls. The approved GET response omits `status` and already filters by approval. |
| Guru | `tests/test_verify.py` fails collection at `from verify import verify`. The fixture path also points to `tests/lesson_example.json`. | Use `app.verification.verify` and `shared/lesson_example.json` in the team suite. The existing verifier uses a SymPy string parser. Agent A sends only canonical strings from validated operations. Review other producers separately. |
| Repository maintainer | A tracked dotenv file exists upstream. | Keep it out of demos and exports. Handle removal from tracking and credential rotation privately. No secret file or history is part of this delivery. |

## Future teacher rubric

A grading policy has a different scope from a universal algebra identity. Coordinate a separate, authenticated, versioned policy record scoped by teacher, course and assignment. Give one point for the correct result and one independently for showing both products, e.g. `(-3)(2x) + (-3)(-5)`. A correct answer alone earns 1/2 under this policy. A correct step and answer earn 2/2.

The teacher reviews examples and authorizes a version. Guru verifies conflicts and activates only one approved version for that scope. B retrieves that exact version alongside the approved math, checks submitted work for evidence of the step and records the policy version with the grade. Retire superseded versions, keep an audit trail, and request review if scope or evidence is ambiguous. No policy fields, teacher IDs or rubric versions belong in the current lesson POST.
