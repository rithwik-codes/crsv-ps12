# Team CRSV | Two-minute demo and narration

**Track 2 · PS12 · 24 December 2026**
The MP4 is a silent screen recording with burned-in captions. Read the final column aloud for a voice-over. The supplied SRT contains the same words. The cursor follows scripted browser actions on the running app. The teacher’s inputs are human-authored synthetic examples. Agent A uses a mock proposal and B uses symbolic grading. FastAPI, the verifier, the database, lookups and trial are running locally.

## Before recording

Run `python -m scripts.local serve` in the installed environment. On a new empty cluster, open `http://127.0.0.1:8000`. Unlock privately and keep the terminal and code out of frame. Stay on **Transfer lab**. To show typing, clear the prefilled policy and corrected answer. Leave the original grade set to **Correct** and the teacher verdict set to **Incorrect**. Use these exact examples.

- Teacher policy — `Give 1 point for the correct final result and 1 point, independently, for showing both distribution products.`
- A — `-2*(x-3)` was incorrectly graded correct for `-2*x-6`. The teacher supplies `-2*x+6`.
- B — `-3*(2*x-5)` with `(-3)*(2*x) + (-3)*(-5) = -6*x-15`.
- C — `-9*(3*x-4)`. Start a new session.

## Timed script

| Time | Click or show | Narration |
| --- | --- | --- |
| 00:00 | Open Transfer lab after unlocking. | Can one teacher correction help a tutor who never saw the mistake? |
| 00:05 | Type the teacher’s exact rubric. | The teacher gives one point for the right result and a separate point for showing both products. |
| 00:11 | Click Save policy. | PostgreSQL saves this human decision as policy P1. |
| 00:15 | Show the original grade and teacher verdict. | The original grader accepted minus two x minus six. The teacher spots a sign error. |
| 00:21 | Enter `-2*x+6`. Tick Pause before verification. | Negative two times negative three is positive six. We enter that correction. |
| 00:26 | Click Publish candidate. Open Shared memory. | Agent A proposes a general rule. The database assigns lesson ID L1. |
| 00:31 | Expand L1. Point to its source and evidence. | L1 is pending. We can inspect the evidence, but graders cannot retrieve it yet. |
| 00:37 | Click Verify candidate and reopen L1. | SymPy checks the identity. The verifier checks the example and approves L1. |
| 00:43 | Return to Transfer lab. Show the formula. | The rule distributes the outside factor to both terms, including their signs. |
| 00:48 | Click Test bad rule. Then click Inspect memory. | Now we submit a bad rule that reverses the second sign. |
| 00:53 | Expand L2 and show its rejection reason. | The verifier rejects L2 for conflicting with L1. Only L1 stays available. |
| 00:58 | Return to Transfer lab and scroll to Compare grades. | Agent B gets a different question. This time, the outside factor is negative three. |
| 01:03.5 | Enter the work shown below. Click Compare OFF and ON. | The student shows both products but ends with minus fifteen instead of plus fifteen. |
| 01:09 | Compare the two scores. | Both graders award one point for the work and zero for the result. |
| 01:13.5 | Point to the retrieved IDs under each grade. | OFF retrieves nothing. ON retrieves L1 and P1. The rejected rule stays out. |
| 01:19 | Show the new question and click Start Agent C. | Agent C joins with a third problem, no past lookups and no teacher feedback. |
| 01:24.5 | Show the response and zero previous lookups. | On its very first lookup, C finds L1 and P1 without asking the teacher again. |
| 01:31 | Open Evaluation and click Run 3 offline repeats. | We run the same twelve held-out cases three times with memory off and on. |
| 01:37 | Show this session’s result and scroll to the table. | That gives us thirty-six pairs across twelve cases. Every pair completed. |
| 01:42 | Pause on h08 and the paired scores. | Case h08 shows why we check two things. The result is wrong, yet the work earns a point. |
| 01:49 | Return to the summary and point to both metrics. | Both arms matched all thirty-six labels on each metric. The offline grader already knows the rubric. |
| 01:55 | End on the summary and latencies. | We verified transfer. Accuracy tied. Live Gemini performance remains unmeasured. |

## Replacing the offline recording

1. Follow **Live Gemini on Windows** in the README. Run the smoke test and choose the trial repeat count before seeing labels. Save the completed `results/live.json` privately. Check model, timestamp, both metrics, failures, IDs and latencies. A CLI trial has its own database.
2. Run `Invoke-CrsvLive -Action serve`. Unlock before capturing the app window. Verify the live indicator. Use the same rubric and steps through C. Wait for the actual responses. Show the live Evaluation tab and identify the prior CLI run by timestamp. The offline trial button is intentionally unavailable in live mode.
3. Record a new take. Replace the offline narration, timing, labels, numbers and examples of success with what actually happened. If the provider abstains or fails, disclose it. Keep ties and regressions visible. Never relabel offline footage as live. Check that the capture contains no operator code, sessions, terminal, notifications or private student data.
4. Trim only dead time if needed, disclose any cuts and aim for two minutes. Review all 2–3 minutes with the team. After approval, verify the final hosted video in a signed-out window before using its link.
