# Task 002 — Rebuild and improve the Notion Coursework Tracker (second job for web-orch + OpenCode)

> Shelved. Written for web-orch and OpenCode, both retired 2026-12-16. The brief below is the original.

**Owner:** OpenCode (build agent), routed through web-orch (`web/auto`); `/sidequest` for parallel analysis.
**Status:** READY — starts when the local-deep web-orch probation is recorded (2026-12-08). Task 001 is done.
**Goal:** read the Notion "Coursework Tracker", duplicate it, and see whether it can be made better — without ever touching the original.

## Source (read-only)
- Database `Coursework Tracker`, id `2a0555f8-85f4-4a80-96da-69549aca9235` (parent: workspace), 87 rows on 2026-12-06.
- Properties: Name (title), Class (select: CEG 3136, CEG 3155, ELG 3125, GNG 2101, MAT 2384), Grading Category (select: Exam, Quiz, Lab,
  Assignment, Project, Participation, Deliverable, Final Project), Workflow Status (status: Intake, Doing, Not Finished, Done),
  Due Date (date), Window (formula), WeekLabel (formula), Notes (rich text). 2 rows have no Class.
- Access: `$NOTION_TOKEN` from `~/.config/secrets/notion.env` (never print it; rotated 2026-12-08). Tool: `npx -y easy-notion` or the REST API.

## Hard rules
- NEVER update, archive or delete the original database or any of its rows. All writes go to the new copy.
- Every write is verified by re-reading Notion (row counts, field-by-field comparison). A claimed write that is not visible in Notion
  is a failure of the whole task. (An earlier agent reported Notion rows it never created — this task exists to prove that can't happen.)
- Notion writes need the user's approval (phone prompt) once the OpenCode ask-policy is live.

## Phase 0 — Read and export (read-only)
1. Export schema (incl. formula expressions) and all rows to JSON + CSV in `/var/mnt/storage/drive/Outbox/notion-tracker-<date>/`.
2. Data-quality report: rows missing Class/Due Date, duplicates, past-due items not Done, status oddities, naming inconsistencies.

## Phase 1 — Duplicate
1. Parent page: **Course Work V2** (`430278c6-a7c6-8020-aace-fce176223e66`, workspace level), shared with the "LLM"
   integration on 2026-12-08. Create the copy there and nowhere else.
2. Create "Coursework Tracker (copy)" with the same schema (formulas included), copy all rows, then prove equality (counts + per-row diff).

## Phase 2 — Propose improvements (then STOP for the user's choice)
Ideas to evaluate (keep what genuinely helps a student with 5 courses): a related Courses database with rollups (progress %, upcoming
count, next deadline), grade tracking (weight %, score, max, weighted contribution), days-until-due / overdue formulas, priority and
effort estimate, final-exam entries (MAT 2384 Dec 12, CEG 3136 Dec 15, ELG 3125 Dec 18, CEG 3155 Dec 21), cleaner status flow,
templates for labs/assignments. Note what the Notion API cannot do (e.g. creating views or reminders) and give manual click-steps instead.

## Phase 3 — Build the improved copy (after the user picks)
Apply the chosen improvements to the COPY only, verify by re-reading, and report links + a before/after summary.

## Definition of done
Original untouched (verify its row count and last-edited times are unchanged), improved copy live and verified, export + report in
Outbox, every step's evidence appended below.

## Launch (OpenCode)
Model `web/local-deep` (local Qwen3.6-35B through web-orch, 64k context). Start only after the local-deep probation run
is recorded in web-orch. Prompt:

> Do Task 002 from ~/homelab/docs/tasks/002-notion-tracker-rebuild.md, phases 0, 1 and 2, then stop.
> - Keep your context small: do the Notion work in Python scripts under ~/Workspace/task002/ that write JSON/CSV/markdown
>   to /var/mnt/storage/drive/Outbox/notion-tracker-2026-12-08/, and print only counts and short summaries.
>   Load the token in the script from ~/.config/secrets/notion.env; never print it.
> - Before any Notion write (phase 1), ask once on the phone: `~/.local/share/desk-phone/phone.py ask "Task 002: create
>   the copy?" "<what will be created, in Course Work V2>" yes no`, poll `phone.py check <id>` every minute, and only
>   continue on "yes". Never write to the original database or its rows.
> - Prove phase 1 by re-reading Notion: row count 87 in the copy, a field-by-field diff of every row (0 differences),
>   and the original's row count and last_edited_time unchanged (2026-11-16T20:53:00Z). Anything you claim must be in
>   the evidence files.
> - Phase 2: write the improvement options to the Outbox as a short markdown file, post them with `phone.py ask` as a
>   multi-choice question, and stop.
> - Post a `phone.py note` after each phase. Append the evidence to the Log section of the task file.

## Log

### 2026-12-08 run (OpenCode, `web/local-deep`, session ses_da7e16aacfferU4fUtuaN1Cjrv)
- Phase 0 (19:05-20:05): export + quality report in Outbox/notion-tracker-2026-12-08/. First report was thin; after a
  nudge it matched an independent Notion count exactly: 87 rows; 2 missing Class, 11 Due Date, 10 Grading Category;
  1 untitled; 3 duplicate names (4 extra rows); 5 unfinished without due date; 3 unfinished due within 7 days.
- Problems: printed the Notion token into the session twice (`cat` of notion.env, token as a CLI argument); one
  malformed tool call; slow (6-7 tok/s, 15k-token context per step).
- Phase 1: user approved on the phone. The 21:15 copy is complete (87 rows, both formulas, all options). The script
  was then re-run and made 3 more, EMPTY copies (21:44, 22:17, 22:23) despite a "don't re-run" note; the supervisor's
  watcher had lapsed (20:35), so nobody caught it for ~3 h. Session interrupted at 23:24; empty copies moved to
  Notion's trash with the user's OK.
- Original: not touched by OpenCode. Its last_edited_time moved to 20:17 because the user changed 5 statuses in
  Notion (editor = the user, not the integration). The copy's 5 statuses were synced; copy == original on all
  fields for all 87 rows (verified 2026-12-09 ~23:30).
- Not done yet: Phase 2 (improvement options).

### 2026-12-09 trial: planner `web/local-deep` + `doer` subagent on `web/auto` (Phase 0 only, read-only)
- 00:14-00:49 (34 min vs ~60 min for the solo run); 4 steps, 3 doer calls; output Outbox/notion-tracker-trial-2026-12-09/.
- Report correct on every count vs Notion: 87 rows; missing Class 2 / Due Date 11 / Grading Category 10; 1 untitled;
  3 duplicate names (4 extra rows); 1 unfinished without due date (after the user's own 20:17 edits); 3 due within
  7 days. The planner checked each doer result before the next step. It gave the doer a mistyped database id in
  step 1; the doer still exported the right database.
- Routing (web-orch): planner 29 requests on local/local-deep (9 errors, retried); doer 42 requests, 33 served by
  freellmapi/auto (cloud) and 9 by local-deep.
- Problem: the planner `cat`-ed notion.env (now denied) and the step-1 doer opened it with the read tool; that
  doer's later calls went to cloud providers, so the token left the machine -> rotate it. The read tool on secret
  files is denied since.
- Verdict: faster and accurate, but a cloud doer must never see secrets or private data it doesn't need.

