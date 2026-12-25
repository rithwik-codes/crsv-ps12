# Team CRSV · Verified lesson transfer for algebra tutors

**LearningPanda National AI Agents Hackathon 2026 · Track 2 · PS12**
Collective Intelligence and Knowledge Sharing Between Agents

When tutors keep separate histories, a grading error corrected in one session can recur in another. We test whether sharing a verified rule lets other agents reuse that correction.

A grader accepts `-2x-6` for `-2(x-3)`. A human teacher points out that the constant is **+6**. Can a second tutor use that correction on `-3(2x-5)` without seeing the teacher again?

Agent A turns the correction into a candidate rule. A verifier checks it and records a decision in PostgreSQL. Agent B can retrieve the approved lesson, and a new Agent C can find it on its first lookup. The human teacher separately defines the grading policy.

**What we verified on 24 December 2026**

All 175 pytest tests passed on Linux using disposable PostgreSQL. Four standalone retrieval checks also passed. The browser checks covered four viewport widths. The 12 held-out cases, repeated three times for 36 pairs, use a deterministic offline reference. Both arms tied on all cases. The measured offline change is zero. Live Gemini accuracy and its response to memory remain unmeasured.

[Two-minute demo script](docs/DEMO.md) · [Report and PS12 audit](docs/REPORT.md) · [Jury preparation](docs/JURY.md) · [Release checklist](docs/RELEASE.md)

![Offline transfer showing a verified ID, a conflict, paired grading and first lookup](docs/screenshots/lab-1440.png)

## Architecture and ownership

**Stack** · Python 3.12, FastAPI and Uvicorn, Pydantic, SymPy, PostgreSQL 16 via pgserver, psycopg 3, Google Gen AI SDK, HTML, CSS, JavaScript, pytest and optional Playwright. Serving the browser directly from FastAPI keeps the demo on one local origin with no second build tool.

| Owner | Responsibility on main | Current path |
| --- | --- | --- |
| Rithwik · PR #2 | Check teacher feedback, extract a proposed rule with Gemini, validate and publish candidates | `app/agent_a/` |
| Charan | Verify the identity and evidence, arbitrate conflicts, store and rank knowledge | `app/verification/` |
| Vaishnav · PR #1 | Question tagging, lesson retrieval and structured Gemini grading | `app/agent_b/` |
| Saketh · PR #3 | Connect the services and compare the 12 holdout cases | `app/integration/` and `app/evaluation/` |
| Team review | Final integration, dashboard, rehearsals and release decisions | `app/dashboard/`, `scripts/` and `docs/` |

```mermaid
flowchart TD
    T["Human teacher"] -->|Correction| A["Agent A"]
    T -->|Two independent points| P["Versioned policy"]
    A -->|Candidate| V["Verifier"]
    V -->|False, duplicate or conflict| R["Rejected audit row"]
    V -->|Valid identity and evidence| M["Approved PostgreSQL view"]
    M --> S["Scoped retrieval"]
    P --> S
    S --> B["Agent B, memory ON"]
    S --> C["New Agent C"]
    Q["Same student work"] --> B
    Q --> O["Agent B, memory OFF"]
    B --> E["Paired evaluation"]
    O --> E
```

- Agent A parses bounded signed integer distribution, confirms an actual grading error and checks Gemini's two products and error location. It renders one canonical English rule. It abstains when a correction is invalid or outside scope. There is no model retraining.
- The verification service creates a pending row first. SymPy checks expressions built from bounded inputs. Only the supported identity, wording, tags and valid evidence pass. A serialized decision rejects a duplicate or a conflicting rule. Retire an approved row before proposing a replacement.
- B reads a consistent snapshot of matching approved lessons and the current policy. An unrelated problem receives neither. Relevance counts matched tags. Confidence is `(times_helped + 1) / (times_used + 2)` using explicit feedback events. An initial 0.50 is a prior. Feedback updates the ratio.
- C starts with an empty private history. **Check again** tracks IDs seen previously and rereads current approval state. The console keeps up to 16 in-process C sessions with 32 recent events each. Ending the process clears individual histories.
- FastAPI serves plain HTML, CSS and JavaScript from the same origin. No frontend build, external scripts or CDN are required.

## Run on Windows

Use 64-bit Python 3.12, a standard non-administrator PowerShell window and a short writable path. The Windows instructions have been syntax-checked. Execution on Windows is still pending. Extract `CRSV-Source.zip` and open PowerShell at the root containing `requirements-dev.txt`, or use the root of the reviewed Git worktree. The local launcher starts PostgreSQL for you. You need neither a shared database URL nor a dotenv file.

```powershell
$env:PYTHONUTF8 = '1'
py -3.12 -m venv .venv
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m pip install -r .\requirements-dev.txt
& $py -m pip check
& $py -m scripts.local test
& $py -m scripts.local serve
```

1. Open [127.0.0.1:8000](http://127.0.0.1:8000). Use `--port 8010` if that port is busy.
2. Click **Unlock**. Enter the temporary operator code from this terminal in the masked field. Keep the terminal out of recordings. The browser retains the code only in page memory.
3. Enter the teacher’s two-point rule exactly as shown below and click **Save policy**. Check the original grading mistake and the teacher’s correction. Tick **Pause before verification**, then click **Publish candidate**. A pending lesson is visible only for review.
4. Open **Shared memory**, expand **L1**, inspect the evidence and click **Verify candidate**. The same ID becomes approved. The default **Learn & verify** action combines the two steps.
5. Return to **Transfer lab**. Click **Test bad rule**. It proposes `abx − ac` for `a(bx+c)`. The conflict with L1 rejects L2. The audit record remains visible.
6. Click **Compare OFF and ON**. The work shows both products but gives `-6x-15` instead of `-6x+15`. Expect 1/2 on both sides offline. Only ON retrieves L1 and P1. Click **Start Agent C** to look up a third problem, `-9*(3*x-4)`. It gets those IDs with no previous lookups or corrections.
7. Click **Evaluation → Run 3 offline repeats**. Check the session timestamp, the two metrics and the failed-pair filter. This button runs the original holdout on the current offline memory. Live evaluations run from the CLI only.
8. Stop with Ctrl+C. A new launch creates a fresh database. Saved trial reports survive under git-ignored `results/`. The dashboard labels bundled and saved trials separately. IDs belong to that trial's database.

The default launcher runs **offline**. Agent A's proposal is simulated. Agent B uses a symbolic reference with identical scoring in both arms. The verifier, API and PostgreSQL are real. When revisiting an identical lesson, duplicate rejection is expected. To start a clean demonstration stop and restart the launcher.

### Reproduce the paired offline trial

```powershell
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
$rule = 'Give 1 point for the correct final result and 1 point, independently, for showing both distribution products.'
& $py -m scripts.local trial --teacher-policy $rule --repeats 3
Get-Content .\results\offline.json -Raw | ConvertFrom-Json | Select-Object -ExpandProperty summary
```

The command performs the smoke flow, then grades the original holdout. Refresh **Evaluation** in a running offline console. This report replaces the previous local offline report. Keep any report you need before rerunning.

### Live Gemini on Windows

Use a **new, private, restricted test key**. Never recover a key from Git. Only use synthetic inputs. Live mode sends the example or student work and any retrieved context to Gemini. API quota or charges may apply. Use a fresh PowerShell window, with no transcripts, in the project root. This block runs one end-to-end smoke test, including both grading arms. It clears the process key when the command ends.

```powershell
$env:PYTHONUTF8 = '1'
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
$rule = 'Give 1 point for the correct final result and 1 point, independently, for showing both distribution products.'
function Invoke-CrsvLive {
    param(
        [ValidateSet('smoke','trial','serve')][string]$Action = 'smoke',
        [ValidateRange(1,10)][int]$Repeats = 1
    )
    $privateKey = Read-Host 'Enter the NEW Gemini test key locally' -AsSecureString
    try {
        $env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new('', $privateKey).Password
        & $py -m scripts.local $Action --live --teacher-policy $rule --repeats $Repeats
        if ($LASTEXITCODE -ne 0) { throw 'CRSV run incomplete. Review the status before retrying.' }
    } finally {
        Remove-Item Env:GEMINI_API_KEY -ErrorAction SilentlyContinue
        $privateKey.Dispose()
    }
}
Invoke-CrsvLive -Action smoke
```

After checking `results\smoke-live.json` for the actual verdict, score and IDs, use the same window for the following commands. The function prompts privately each time. A trial includes a fresh smoke flow. A single repeat requests 3 smoke calls plus 24 grades. Three repeats request 3 plus 72, excluding any SDK retries. Choose the repeat count before viewing outcomes.

```powershell
Invoke-CrsvLive -Action trial -Repeats 1
$run = Get-Content .\results\live.json -Raw | ConvertFrom-Json
$run.summary | ConvertTo-Json -Depth 8
$run.rows | Where-Object { $_.off.error -or $_.on.error } | ConvertTo-Json -Depth 8
Invoke-CrsvLive -Action serve
```

For three planned repeats, change `-Repeats 1` to `-Repeats 3`. The live console displays live reports only. Verify the timestamp. If the model is unavailable, check account access, quota and the model name before starting a new run. Both agents default to `gemini-3.5-flash-lite`. Optional `$env:AGENT_A_MODEL` and `$env:AGENT_B_MODEL` select models before launch. Never change B's model between arms. There is no silent offline fallback. A completed smoke flow verifies transport and retrieval. Inspect model quality separately.

## Database, settings and API

`scripts.local` ignores inherited database settings. It creates a password-protected PostgreSQL cluster on a random loopback port, creates `crsv_demo` and `crsv_test`, applies [schema.sql](app/verification/schema.sql) then [policy.sql](app/integration/policy.sql), and removes its temporary cluster on normal exit. The test suite requires a marker placed in the disposable test database before any schema drops. The schema is for a **fresh** database, with no migration of existing data.

| Variable | Meaning |
| --- | --- |
| `CRSV_MODE` | Launcher sets `offline` unless `--live` was explicitly chosen. Direct use of the application defaults to live. |
| `GEMINI_API_KEY` | Process-only Gemini key for live runs. The masked prompt still passes plaintext to the process temporarily. |
| `AGENT_A_MODEL`, `AGENT_B_MODEL` | Optional per-agent overrides. |
| `DATABASE_URL`, `PGPASSWORD` | Disposable demo connection and random DB password set internally by the launcher. |
| `TEST_DATABASE_URL`, `CRSV_TEST_NONCE`, `AGENT_A_TEST_POSTGRES` | Generated test connection, guard and optional separate-cluster test. Leave them to the launcher. |
| `CRSV_TEACHER_TOKEN` | Fresh temporary code for POSTs. Never put it in a URL, screenshot or committed config. |

All write and model requests require an `X-Teacher-Token` header. Use only the local console, with no tunnelling, port forwarding or reverse proxy. Reads are local to the workstation. This is a single-operator demo, with no school-wide access control. The application never loads `.env`. The example file contains placeholders for reference only.

| Route | Purpose |
| --- | --- |
| `POST /policy` | Teacher supplies `rule_text`. Each save supersedes the prior version. Only the specified two-point policy is supported for offline scoring and the holdout. |
| `POST /learn` | [Teacher record](app/agent_a/examples/feedback.json) → abstention or pending receipt and verification result. Add `?pause=true` to wait for manual verification. |
| `POST /lessons`, `POST /lessons/{id}/verify` | Publish a [manual candidate](shared/lesson_example.json), then verify separately. |
| `GET /lessons?tags=negative-sign` | Approved tag search. B applies stricter whole-question scope matching. |
| `POST /lessons/{id}/feedback`, `POST /lessons/{id}/retire` | Record `{"helped":true}` or retire a lesson. Both require an approved ID. |
| `POST /grade` | Same `question` and `student_answer` with `memory_enabled` true or false. |
| `POST /join`, `POST /recall` | New C lookup using `question`, then another lookup with the returned `session_id`. |
| `POST /evaluation/offline` | Authorized, offline-only, three repeats against current verified context. |
| `GET /memory`, `GET /evaluation` | Local operator audit and saved trial. Agent B never consumes these endpoints. |

To try HTTP directly, start **a fresh server** first. Open a second PowerShell window in the project root. The temporary code is the server's operator code.

```powershell
$base = 'http://127.0.0.1:8000'
$code = Read-Host 'Local operator code' -AsSecureString
try {
    $headers = @{ 'X-Teacher-Token' = [System.Net.NetworkCredential]::new('', $code).Password }
    $post = @{ Method='Post'; Headers=$headers; ContentType='application/json' }
    $rule = 'Give 1 point for the correct final result and 1 point, independently, for showing both distribution products.'
    Invoke-RestMethod @post -Uri "$base/policy" -Body (@{rule_text=$rule} | ConvertTo-Json)
    Invoke-RestMethod @post -Uri "$base/learn" -Body (Get-Content .\app\agent_a\examples\feedback.json -Raw)
    foreach ($on in @($false,$true)) {
        $body = @{question='-3*(2*x-5)'; student_answer='(-3)*(2*x) + (-3)*(-5) = -6*x-15'; memory_enabled=$on}
        Invoke-RestMethod @post -Uri "$base/grade" -Body ($body | ConvertTo-Json)
    }
    Invoke-RestMethod @post -Uri "$base/join" -Body (@{question='-9*(3*x-4)'} | ConvertTo-Json) |
        Select-Object -Property @('agent', 'prior_lookups', 'feedback_received', 'retrieved_ids', 'latency_ms')
} finally {
    $code.Dispose()
    Remove-Variable -Name @('headers', 'post') -ErrorAction SilentlyContinue
}
```

## Evaluation and limits

The [original holdout](app/evaluation/holdout.json) contains 12 different student responses across 7 algebra expressions. The teacher gives one point for the correct final result and one independently for showing both distribution products. A correct result alone earns 1/2. Two correct products followed by a sign error also earn 1/2. The audit checks both signed factors. The expected labels stay outside model inputs. The evaluator checks labels independently, pins the approved context and stops scoring changed memory. The original mistake, B’s demonstration and C’s question are separate from the holdout.

The CLI and dashboard call the same grading service as `/grade`. Each pair shares the question, work, model, instructions and provider defaults. OFF skips retrieval. ON receives the verified rule and teacher policy together. Starting order alternates by case and repeat. IDs, latency, returned verdicts, scores, errors and ties are recorded. A failed pair is excluded from both denominators and reported. Repeats of a response count as one unique case. An ON improvement would measure the combined context, without isolating the effect of the algebra lesson.

| Offline reference · 3 repeats | OFF | ON |
| --- | ---: | ---: |
| Correct final-result classifications | 36/36 | 36/36 |
| Exact rubric matches | 36/36 | 36/36 |
| Median service time | 0.05 ms | 10.49 ms |
| Approved lesson retrieved | 0/36 | 36/36 |

The [recorded session](docs/evidence/recording.json) shows the API decisions and independent PostgreSQL reads. C’s first lookup took 24.79 ms in that run. This is one observation.

Both metrics had 36 ties, 0 improvements and 0 regressions. All 36 pairs completed. No IDs failed. The offline reference already implements the rubric. These are deterministic regression checks. See [full paired evidence](docs/evidence/offline.json) and the [report](docs/REPORT.md) for limitations and remaining work.

Supported problems have form `a*(b*x+c)` with signed integers bounded by 1,000. Expanded answers are linear in `x`. Offline product evidence uses `(a)*(b*x) + (a)*(c) = final` with signed values. Other valid notation may not receive the work point. A teacher must review ambiguous cases. Use synthetic data only.

### Browser test and screenshots

Optional browser regression in the same virtual environment, after the regular tests.

```powershell
& $py -m pip install playwright==1.62.0
& $py -m playwright install chromium
& $py -m scripts.ui_check
```

[Shared memory](docs/screenshots/memory-1440.png) · [Phone layout](docs/screenshots/memory-390.png) · [Paired results](docs/screenshots/evaluation-1440.png). These are actual Chromium captures of a separate browser test using synthetic examples in offline mode. Latencies vary across runs.

## AI assistance disclosure

Team CRSV used OpenAI ChatGPT/Codex for code generation, integration, debugging, tests, dashboard development, recording automation, evidence review and documentation, including Rithwik's earlier Agent A work. Gemini is the proposed runtime extraction and grading provider. No live Gemini performance is claimed in this snapshot. The ownership table credits the team's original modules. Every team member should review their contribution, confirm any other coding tools and be ready to explain the code.
