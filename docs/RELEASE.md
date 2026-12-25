# Private release checklist · 24 December 2026

**Do not publish this repository while its history is sensitive.** The local integration removes the tracked dotenv file and compiled Python cache from the index without reading their contents. This change does not clean any prior commit, branch, pull request, tag, clone, fork or cached view. No remote changes were made.

## Before any public link

- [ ] **Gemini owner** must revoke the old key if real, review usage, confirm revocation privately and create a new restricted test key. Never send key values to the group.
- [ ] **Database owner** must rotate the old password if real, review access and confirm rotation privately. A replacement string in a later commit does not undo exposure.
- [ ] **Repository owner and all teammates** must coordinate any history remediation separately. Check all refs and copies, CI logs and artifacts, forks and cached diffs. Never display raw credential diffs in a review or recording. Do not force-push, rewrite history or change visibility without explicit consent. See [GitHub’s remediation guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).
- [ ] Review a sanitized release strategy that preserves attribution and compliance. Get owner sign-off on the safe public repository before sharing a link. A ZIP without history does not establish that GitHub is safe to expose.

## Integration status

- [x] Main pinned at `c17a2283bf333619fe476db13c9bb42c7a97943d`. PR #1, #2 and #3 were merged. Local branch `final-integration/crsv` only.
- [x] Disposable PostgreSQL, both schemas, 175 pytest cases, four standalone checks and local Chromium flow.
- [x] Pending, rejected, inconsistent, superseded, retired and irrelevant records tested. Approved L1 reached B and a new C.
- [x] Three offline repeats on the original 12 cases, with separate labels, IDs, latencies, failures and ties. No improvement claim.
- [x] README, AI disclosure, screenshots, report, two-minute captioned offline recording, narration script and jury guide in the private handoff.
- [ ] Run the Windows quick start. Run the real Gemini smoke test using the private prompt in the README. Verify that extraction is live, the ID is approved, B receives it on the other problem and the conflicting ID stays out.
- [ ] Run the planned live paired trial on a fresh cluster. Inspect `results/live.json` with its timestamp, model, prompt digest, per-arm labels, latencies, IDs, ties, regressions and failed pairs. Review sanitized evidence before adding it to the README. Keep offline and live evidence distinct.
- [ ] All four owners review code and assistance disclosures. Obtain approval before any push. After approval, open a private PR from `final-integration/crsv` to `main`, include evidence and limitations, request the four owners' review and wait for separate merge approval.

## Organizer handoff

- [ ] Confirm team acceptance, one team per person, event eligibility and that code was written inside the permitted window. Confirm Track 2 / PS12 and ownership. No reuse of old projects.
- [ ] Retain **25 December** as the team's internal target. The [public organizer page](https://www.learningpanda.ai/hackathon) lists the build window ending **27 December 2026 at 11:59 PM IST**. It requests a public GitHub link and a 2–3 minute video before the deadline. The supplied PDF and organizer email ask for two minutes. Aim for 2:00.
- [ ] Locate the actual submission form and confirm its cutoff in the authenticated organizer dashboard or official Discord announcements. No independent submission time or form link was confirmed in the public page or organizer email. Do not assume extra time.
- [ ] The organizer site showed a sign-in prompt. The lead must confirm the registered roster, team ID, who may submit, exact fields and length limits, any extra URLs, upload type and size, access permissions, declarations, time zone, edit rules and receipt process. These are checks, not asserted form requirements.
- [ ] Review the 2:00 silent captioned offline demo. Use [the script](DEMO.md) to narrate or replace it with verified live footage. Confirm acceptance of offline evidence with the organizer if necessary. Keep terminals, credentials, private details and session IDs out of frame.
- [ ] After explicit release approval, check the video and the cleared public code link in a signed-out browser. Verify opening, playback to the end, readable IDs, captions and narration if added.
- [ ] Obtain explicit team approval before submitting. The authorized lead submits through the official form and saves the receipt. No video upload, public repo or submission has been made by this handoff.
