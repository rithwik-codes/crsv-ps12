# crsv-ps12
CRSV’s LearningPanda Hackathon project (Track 2, PS12): Two AI algebra tutors share verified lessons from grading mistakes. We test whether shared memory helps them grade new answers more accurately.

## Run it
Copy `.env.example` to `.env` and fill it in. Never commit `.env`.

```bash
pip install -r requirements.txt
psql "$DATABASE_URL" -f app/verification/schema.sql    # fresh database only
psql "$DATABASE_URL" -f app/integration/policy.sql
python -m uvicorn app.main:app
```
`psql` needs `DATABASE_URL` set in your shell. Then, in a second terminal:

```bash
curl -X POST localhost:8000/learn -H "Content-Type: application/json" -d @app/agent_a/examples/feedback.json
curl -X POST localhost:8000/policy -H "Content-Type: application/json" \
  -d '{"rule_text":"Give 1 point for the correct final result and 1 point, independently, for showing both distribution products."}'
python -m app.evaluation.run --repeats 3
```
The teacher rule is typed in by the teacher; Agent A does not propose it.
