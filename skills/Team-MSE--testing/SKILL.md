---
name: Team-MSE--testing
description: How we test the Machine Software Engineering app (MSE) together - test session routine, capturing evidence from the app's trace and UI, writing a finding with reproduction steps in the shared TestingFeedback folder, Jira drafts, retests, and how testers and devs (and their Claudes) share that folder. - "MSE test session", "test the app", the MSE showed an error or did something odd, "document this for later", a retest after a new version, or a dev asking to look at a finding.
---

# Testing the MSE together

The goal of a test session is **to test the application and report back what happened, and how to reproduce it**. Claude is the tester's wingman: it watches, collects the evidence, and writes it down; the tester decides what is reported.

Shared folder (testers + devs): `D:\Automotion NV\Projecten - Documents\Automotion\Research & Development\Machine Software Engineering\TestingFeedback` (synced SharePoint; the path can differ per PC: ask once if it doesn't exist). Its `README.md` has the folder layout, status line and rules; follow them.

## Two places: the tester's own folder and the shared folder
Work happens in the **tester's own local test folder** (where Claude is started): session log `TestLog.md`, recorder transcripts, full traces and session logs, scratch. **Push up to the shared folder only what's ready to share:** a finding once the tester agrees it is one (Draft is fine), trimmed evidence, status updates, agreed skill/tool changes. Raw material (full traces, customer code, the model's thinking) stays local. If the tester has no own folder yet, help set one up (README → "Your own working folder") before the session starts; never use the shared folder as a scratch area.

## Tester side: a test session
1. **Jira sync** (project MSE, **the tester's own Atlassian account**, never a colleague's connector): what changed since the last session. Report briefly: items that became fixed / To Test → propose a retest; new bugs we recognise → propose a comment.
2. **Start the app in debug mode:** `Tools\Mse.ps1 start`, then `Mse.ps1 status` → `trace` must be `true`. If the app runs without debug, ask the tester to close it first.
3. **Start the recorder** in the background, session only: `Tools\Recorder.ps1 -Out <tester's session folder>\Session_<date>_transcript.md -Hours 3`. Never anything that keeps logging after the session.
4. **During the session** keep a short log per turn in the tester's own session log (time, what was asked, what happened, cost). Read the UI as text (recorder), not screenshots.
5. **Something goes wrong or looks odd** → capture it right away (below), while the trace export still exists.
6. **End (wrap-up):** `Mse.ps1 export`, stop the recorder, then:
   - **Guard the structure:** `Tools\Check-Findings.ps1` must print OK (template sections, known status words, Jira key on "Reported", every folder in `00_Index.md` and the other way round). Fix what it reports; keep `00_Index.md` and the status lines in step with Jira.
   - **Check whether a skill needs updating:** this skill and its references (new lessons, new trace signs, a rule that turned out wrong), the tools, and any other team skill a finding touches (e.g. a finding about how the MSE applies a skill). Propose the change to the tester; after the OK, edit and add a change-log line.
   - Summarise the session's findings for the tester.

Not every message the tester types is for Claude: they often have the MSE open next to it. If a remark only makes sense as an instruction for the MSE, ask before acting on it.

## Capturing a finding
Follow `references/capture-checklist.md`: export the trace, find the failing turn, read the error events, check the recorder at that minute, note version / conversation / turn / model / context size. Then write `Findings\<YYYY-MM-DD>_<slug>\finding.md` from `references/finding-template.md`, status `Draft`.
- Facts first (quotes from the trace and the UI), then the likely cause marked as likely, and what is still to check.
- Reproduction steps that someone else can follow; set the R-level honestly (R0 if not reproduced).
- Evidence: short excerpts, no customer code, no tokens/headers with secrets (see README rules). The full trace stays on the tester's PC unless it's from a non-customer test project.
- Tell the tester in a few lines what happened, what it means for them now (workaround), and where it's written.

## Jira
- Drafts first; **nothing goes to Jira (issue or comment) without the tester's OK.** Use the tester's own Atlassian MCP.
- **Language: Dutch** for new issues and comments (team preference, 27/11). Code names, tool names, paths and quoted English UI text stay as they are; existing English tickets are not translated. Findings in this folder stay English.
- Short: 2–4 bullets that show the result at a glance, then a link to the finding folder for details. In batches, with the source ("internal test session <date>").
- Issue types in MSE: Bug and Task (no Improvement type: use Bug with "Improvement:" in the title, Task for questions).
- Something someone else already reported: a comment on that issue, not a new one. Our analysis still gets a finding folder (`<date>_<slug>_MSE-xx`, status `Reported (comment on MSE-xx)`).
- Markdown pitfall: a backslash before `<` disappears (`exports\<project>` → `exports<project>`). Put paths in backticks; read the issue back after posting.
- Attachments of an issue can't be downloaded through the MCP: ask the tester to save them; unpack an archive into a new, empty folder and only read it.
- After posting: put the key (and comment id) in the finding's status line and in `00_Index.md`.

## Retest (new version)
Read the finding's reproduction steps, run them on the new version, add a line under **Retest** (date, version, pass/fail, what you saw), update the status line, and propose a short Jira comment.
- Check the code of the test build first (source map, see `references/test-tricks.md`), then test. Don't call something "not testable" because the cause is in the cloud: force the trigger (`/compact`, a helper job, a deferred tool) and read the trace. `references/test-tricks.md` has the recipes and how to drive the UI and the local API.
- Write the validation steps down per point in `Scenarios\<date>_<topic>_validation-steps.md`: setup, exact prompts and actions, checks (trace events, files, DOM), pass criterion, cost, what a script could automate. These are the input for a later automated pipeline (R2); capture them during the session, not afterwards from memory.
- A pass needs proof in the trace (events, counts), not only a good-looking answer. Say what wasn't covered (e.g. "triggered by hand, not at 500k").
- Jira workflow MSE: "In Review" = being reviewed to implement or not; transition **Done** = id 61 (same for every issue). After a retest round: comments + statuses in one batch with the tester's OK, then the Retest lines and `00_Index.md` in the findings.

## Dev side
A dev (or their Claude) reading a finding: start at the status line and the 2–4 bullet summary, then evidence. Add remarks only under **Dev notes** (date, name), don't rewrite the tester's text. Status, priority and fix version live in Jira; put the fix version in the finding as well when known. If the reproduction doesn't work for you, say so under Dev notes with what you tried.

## Working together in the folder
- One writer per file at a time (OneDrive conflict copies). Append to your own section.
- Changes to this skill or the tools: propose, agree, edit, and add a line to the change log below.

## Change log
- 2026-11-12: first version (Stijn + Claude), from the test sessions of 21/10–12/11.
- 2026-11-12: own local test folder vs shared folder (what stays, what goes up).
- 2026-11-12: capture checklist: checking where the MSE wrote, and the firewall-prompt recipe.
- 2026-11-12: wrap-up step (Check-Findings.ps1 + skill check), Jira lessons (issue types, comment instead of a duplicate, backslash pitfall, attachments), status words On hold / Dropped, session-log signs (30-min cut, context jump) in the capture checklist.
- 2026-11-26 (Stijn + Claude, agreed by Stijn): `references/test-tricks.md` (source map, /compact, deferred tools, bench switches, local API + token, driving the UI via CDP, data-location snapshot); retest lessons and Jira workflow in SKILL.md; capture checklist: `helper_wrap_up`, 1.8.0 output cap.
- 2026-11-27 (Stijn + Claude, agreed by Stijn): Jira language = Dutch (team preference; can be changed later).
