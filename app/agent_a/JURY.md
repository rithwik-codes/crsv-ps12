# Rithwik's 60-second jury demo

## What to say

> I'm Rithwik, and I built Agent A for team CRSV with AI coding assistance. A grader accepted minus two x minus six for minus two times the bracket x minus three. The teacher corrected the constant to plus six.
>
> My code checks both products with integers. Minus two times minus three is plus six. If the original grade was right or the correction fails, Agent A stops.
>
> Gemini proposes a general rule and identifies the wrong term. My code checks both, writes the explanation and sends a candidate. Only the verifier can approve it.
>
> Now take minus three times the bracket two x minus five. The same rule gives minus six x plus fifteen. A new agent can retrieve the verified rule. We measure whether that helps by grading fresh questions with memory off and on.

## What to show

| Time | On screen | Key point |
| --- | --- | --- |
| 0–15 s | [Example input](examples/feedback.json) | The student made a sign error. The **grader's** mistake was accepting it. |
| 15–30 s | [Expansion](algebra.py) and [checks](learn.py) | The expected pair is `(-2, 6)`. The student's pair is `(-2, -6)`. Only the constant differs. |
| 30–45 s | [Candidate](../../shared/lesson_example.json) and pending receipt | The general rule uses symbols. The numbers are evidence in the example. Only the server assigns an ID. |
| 45–60 s | Approved lookup and new problem | Substitute `a=-3, b=2, c=-5`. The two products are `-6` and `+15`. |

For a recorded replay, say **“The proposal is a fixture. The API and disposable PostgreSQL test are real.”** Use the [handoff](HANDOFF.md) for commands. Do not claim a real Gemini run, B adoption or an accuracy gain without those results.

## Questions to practise

**Why is this learning?** A previous mistake becomes reusable, externally stored knowledge. No model weights change. A new agent can use it once the verification service approves it.

**Why use Gemini if the math is simple?** A deterministic solver would suffice for this narrow class. We use the model to propose an abstraction and locate the error. Integer arithmetic and a strict rule check keep its output accountable. This MVP has one allowed rule family.

**How does the program prove two answers agree?** Every supported answer is `m*x+k`. If both `m` and `k` match, the two expressions agree for every `x`. Matching at one value can miss errors.

**What if the teacher or model is wrong?** Agent A abstains. It checks the teacher's verdict and expansion, both symbolic products and the model's diagnosis. Authentication belongs to the caller. A model outage raises an error and stops publication.

**What stops prompt injection?** Only bounded, parsed expressions are rendered and sent. IDs stay local to the handoff. Pydantic rejects unexpected fields and the program never executes math strings or publishes model prose.

**Why is a candidate pending?** An agent should not approve its own contribution. Guru's service checks it against existing knowledge and manages confidence, conflicts and retirement. B only queries approved memory.

**How do you prove transfer?** Show the same ID hidden while pending and returned after verification. Then show B's retrieved and used IDs on fresh questions. Compare the same model with memory off and on. Retrieval proves availability. Scored grading trials measure accuracy.

**What did AI help with?** OpenAI Codex generated and tested the Agent A code, tests and documentation from the team's existing contract and Rithwik's instructions. Walk through the sign check, the model proposal and the publication boundary yourself.
