# Engineering report · CRSV / PS12

**24 December 2026 · local integration review**
Base `c17a2283bf333619fe476db13c9bb42c7a97943d` on the actual team repository. This is a scoped update to the merged modules. No production database, old credentials, independent project or external submission was used.

## What changed

| Original owner | Integration work to review |
| --- | --- |
| Rithwik · Agent A, PR #2 | Kept the correction grammar, three-field Gemini proposal, validation and publication contract. The optional publisher can send a local operator header. Integrated learning can pause on a committed pending row before verification. |
| Charan · verification and PostgreSQL | Replaced evaluation of user-supplied expression strings with bounded construction of SymPy objects. Validate rule text, tags and evidence. Keep origins, decisions and retirement times. Conflicts are quarantined, never silently overwritten. |
| Vaishnav · Agent B, PR #1 | Routed the standalone reader and grading service through PostgreSQL with the same parser. Scope before ranking. Check response completion, types and cited IDs. A fresh agent maintains a private recent lookup history. |
| Saketh · integrated API and evaluation, PR #3 | Kept the three primary routes, holdout and paired service interface. Added local authorization, repeat order balancing, a label audit, drift checks, timing, failures, dashboard evidence and a disposable launcher. |
| All four | Verify the live model and owner actions, review AI assistance, rehearse, record and approve any external release. |

## What actually ran

Fresh virtual environment, Linux x86-64, Python 3.12.16, PostgreSQL 16.2 from pgserver, FastAPI 0.141.1, psycopg 3.3.10, SymPy 1.14.0, google-genai 2.34.0 and pytest 9.2.0. Windows x64 Python 3.12 wheels resolved, including pgserver and psycopg. No Windows OS execution was available.

| Check | Evidence |
| --- | --- |
| Original main | 151 pytest cases passed on a disposable TCP cluster. Four legacy standalone fixture checks passed separately. |
| Integrated branch | [175 passed, no skips](evidence/tests.txt), plus four standalone checks. Tests cover a second disposable cluster, duplicate races, policy changes, wrong evidence, stale IDs, forged fields, blocked writes and missing keys. |
| Structured Gemini requests | Both agents' real SDK serializers and response parsers exercised against intercepted HTTP. The grader test verifies identical request settings and no labels in either model input. No live key was available. |
| Browser | [Chromium flow](evidence/browser.txt) on a running Uvicorn server at 1440, 820, 390 and 320 px. Included an abstention, retirement, subsequent exclusion and filters. |
| Smoke flow | [Recorded API trace and database reads](evidence/recording.json). Offline Agent A proposed the algebra. PostgreSQL stored L1 as pending with no approved rows. The verifier approved it. L2 was rejected as a conflict and the approved view still held only L1. |
| Other agent | B received no IDs OFF and L1, P1 ON for a different problem. Fresh C received L1, P1 on `-9*(3*x-4)` with zero corrections and zero previous lookups in 24.79 ms. This is one retrieval measurement. |

### Recovered issues

- Initial Unix socket creation was blocked by the workspace. That run had 12 setup errors. A password-protected loopback cluster in the same process group resolved it. A separate cross-command probe also could not reach the isolated server. The shipped launcher owns the complete lifetime.
- An early integration run had 10 failures because the approved view was created before the new origin column. Defining the columns before the view fixed the queries. The standalone tag reader had previously missed explicit multiplication and used an in-memory list.
- Browser checks exposed a missing OFF selector and a test that tried to retire a collapsed row. The selector and click sequence were fixed. The host Chromium launcher was incomplete, so the recorded run used an isolated Chromium executable with Playwright.
- No unresolved failures remain in the offline suite. No provider calls were attempted with stored or recovered credentials. Live performance, cost and model availability remain open.

## Evaluation

The original [holdout](../app/evaluation/holdout.json) is unchanged. All 12 labels agree with independent arithmetic and a check of the actual signed work. It contains seven correct final results and five wrong ones. Cases h08 and h10 show both products before a wrong final result. They earn one point. The training example and the two demo questions are separate from the holdout.

Only the fixed Agent A example and exact teacher policy qualify for a scored trial. The program checks the origin and disjointness, pins the approved context, refuses changed memory, and never passes labels to a grader. Both arms call the same grade function. The starting arm alternates. The live prompt asks for ordinary grading when the teacher policy is absent. OFF is never prompted to fail. The offline reference applies identical two-point arithmetic to both arms and checks any retrieved rule against a symbolic expansion. Its narrow work parser is separate from the label auditor.

| 12 unique responses · 7 expressions · 3 repeats | OFF | ON | Improved | Tied | Worse |
| --- | ---: | ---: | ---: | ---: | ---: |
| Math classification | 36/36 | 36/36 | 0 | 36 | 0 |
| Exact rubric score | 36/36 | 36/36 | 0 | 36 | 0 |
| Median service time | 0.05 ms | 10.49 ms | — | — | — |
| Retrieved a lesson | 0/36 | 36/36 | — | — | — |

All 36 pairs completed in one run started from the recorded dashboard. The trial finished at `2026-12-24T04:07:58.306436+00:00`. No failed IDs. ON retrieved L1 and P1 every time. OFF retrieved none. [All rows](evidence/offline.json) include scores, predictions, retrieved and reported IDs, errors when present, order and elapsed times. The timing window includes retrieval, grading and validation, excluding HTTP rendering and the one-time learning step. Pair failures are reported separately and excluded symmetrically. A tie can mean two wrong outcomes. Both-wrong cases are listed in the summary.

**Interpretation.** The deterministic grader reached its ceiling without memory. The 0 percentage-point change verifies the harness and cannot estimate Gemini's benefit. ON carries both the teacher rule and the algebra lesson, so a future improvement could come from either. Repeated trials are correlated. The small, hand-authored set covers one family. A future study should include a policy-only arm, additional independently collected problems and graders, and measured time spent on rediscovery.

## Official PS12 audit

References are the supplied problem statements, pages 10–11 for PS12 and page 14 for submission, and the [organizer website](https://www.learningpanda.ai/hackathon). The scope below separates implemented behavior from unmeasured outcomes.

| Expected capability | Implementation and evidence | Boundary |
| --- | --- | --- |
| Shared repository | PostgreSQL lessons, approved view, versioned policies. See [verification schema](../app/verification/schema.sql). | Demo data is disposable. |
| Extract reusable experiences | Agent A checks the teacher's correction, generalizes signed coefficients and validates the model's error location. | One symbolic family. Live extraction pending. |
| Publish and retrieve | Pending receipt, verifier decision and same L1 retrieved on different problems. | B uses the shared service layer. |
| Verify before accepting | SymPy, bounded grammar, evidence and canonical rule wording. False proposals and inconsistent evidence fail. | Unsupported families are rejected. |
| Resolve contradictions | Advisory lock serializes competing proposals. Reject duplicates and conflicts. Teacher retires before reapproval. Versioned policies supersede older records. | Human judgment resolves replacement disputes. |
| Confidence and relevance | Explicit helpfulness with Laplace smoothing, whole-scope matching, tag count ranking then confidence. | Heuristics, not calibrated probabilities. |
| Individual and collective memory | C privately remembers recent IDs. B and C reread approved collective state. | Bounded in-process history, one local operator. |
| Suppress obsolete or false knowledge | Agent retrieval excludes pending, rejected, retired, superseded and out-of-scope items. OFF skips retrieval. | A request uses the state at its read snapshot. |
| Transfer to newcomers | Start C with no prior feedback. Compare its retrieved IDs with the teacher and lesson IDs. | Demonstrates retrieval, without establishing C's grading quality. |

| Evaluation criterion | Finding and remaining gap |
| --- | --- |
| Improvement across agents | B's offline delta is zero for both metrics. No population-wide or live improvement claim. |
| Transfer effectiveness | B returned L1 on 36/36 ON checks. C received L1 on its first lookup. Retrieval and model-reported use are distinct. |
| Reduction in duplicated work | One publication supported repeated retrieval, without another teacher example or extraction by B or C. Duplicate submissions were blocked. Human time saved was not measured. |
| New-agent adaptation speed | First successful lookup took 24.79 ms in the recorded dashboard run. No learning curve or model latency was measured. |
| Robustness against bad knowledge | Poison, wrong tag, duplicate race, contradiction, retirement, version change and no-leak tests pass. No production threat-model validation. |

For exact rerun commands see the [README](../README.md). For credential-owner and publication gates see [RELEASE.md](RELEASE.md).
