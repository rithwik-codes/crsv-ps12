# Agent A · Learning from a grading mistake

**Patibandla Rithwik · CRSV · Track 2, PS12**

Agent A checks a teacher's correction, asks Gemini to extract a general rule and prepares a candidate for the team's verifier. Only an explicit publish sends it to `POST /lessons`. Agent A stops at **pending**.

## Run from the repository root

Use Python 3.11 or newer. Tested on Python 3.12.16 with Bash. For the integrated app use the [root README](../../README.md). These are the module-only commands. These commands install Pydantic, HTTPX, the Google Gen AI SDK and pytest into a local environment.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r app/agent_a/requirements.txt
python -m pytest -q tests/agent_a --ignore=tests/agent_a/test_transfer.py
python -m app.agent_a app/agent_a/examples/feedback.json --replay app/agent_a/examples/mock_proposal.json
```

In Windows PowerShell activate with `.venv\Scripts\Activate.ps1`. The last command replays a **handwritten model fixture**. Its JSON matches [the team example](../../shared/lesson_example.json). Replay cannot publish. The same input and expected JSON appear in the [handoff](HANDOFF.md).

For a **real Gemini smoke test**, set `GEMINI_API_KEY` through a private shell or secret manager. The default model matches Agent B at the reviewed commit. Use `AGENT_A_MODEL` or `--model` to override it. Dry-run still contacts Gemini unless you use `--replay`.

```bash
# In Bash, enter a test key privately at the prompt. Never save it in the repo.
read -r -s -p "Gemini test key " GEMINI_API_KEY
echo
export GEMINI_API_KEY
python -m app.agent_a app/agent_a/examples/feedback.json --dry-run
```

Agent A never loads a dotenv file. No database credentials are needed. The integrated server requires `CRSV_TEACHER_TOKEN` for publication. Use the localhost origin and [current runbook](../../README.md). The CLI returns 0 on success, 2 on abstention or bad usage, and 1 on file, provider or publishing failure. JSON goes to stdout, diagnostics to stderr.

## What happens inside

1. [models.py](models.py) checks the fields. [algebra.py](algebra.py) converts each answer to two integers, its coefficient of `x` and its constant.
2. [learn.py](learn.py) checks the original decision and the teacher's verdict against `(a*b, a*c)`. A sound grade or unsupported correction stops here.
3. [provider.py](provider.py) sends only the canonical math example to Gemini. Agent A checks the proposed symbols and the wrong term, then uses the checked operation's fixed English wording.
4. [publisher.py](publisher.py) rechecks the candidate, posts once and validates the server's pending receipt. Approval, conflicts, confidence, storage and retirement belong to verification.

## Limits and results

The MVP supports only `a*(b*x+c)` with signed integer factors up to 1,000 in magnitude and expanded answers up to 1,000,000 per term. Expressions are capped at 100 characters. It accepts `−3(2x − 5)`, `-x` and `15-6x`. It abstains on fractions, powers, extra variables, nested expressions and free text. The calling system must authenticate the teacher. The module learns one kind of rule and never retrains a model.

**Tested on 23 December 2026 against main `edd3ceb`.** 127 offline tests passed, including 729 arithmetic combinations in one test. One additional isolated PostgreSQL transfer test passed. The mock publisher returned ID 731. The disposable database assigned ID 1. Gemini inference and Agent B's accuracy remain unmeasured. See the [integration notes](HANDOFF.md) and [one-minute jury guide](JURY.md).

**AI assistance disclosure.** OpenAI Codex generated and tested this new Agent A implementation, tests and documentation during the hackathon using the team's existing interfaces and Rithwik's requirements. Rithwik is responsible for reviewing, understanding and presenting the contribution.
