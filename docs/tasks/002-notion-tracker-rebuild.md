# Task 002 — Rebuild and improve the Notion Coursework Tracker (second job for web-orch + OpenCode)

**Owner:** OpenCode (build agent), routed through web-orch (`web/auto`); `/sidequest` for parallel analysis.
**Status:** BLOCKED — same gate as Task 001 (best local model passes ALL probation tests + web-orch built and deployed); runs after Task 001.
**Goal:** read the Notion "Coursework Tracker", duplicate it, and see whether it can be made better — without ever touching the original.

## Source (read-only)
- Database `Coursework Tracker`, id `2a0555f8-85f4-4a80-96da-69549aca9235` (parent: workspace), 87 rows on 2026-12-06.
- Properties: Name (title), Class (select: CEG 3136, CEG 3155, ELG 3125, GNG 2101, MAT 2384), Grading Category (select: Exam, Quiz, Lab,
  Assignment, Project, Participation, Deliverable, Final Project), Workflow Status (status: Intake, Doing, Not Finished, Done),
  Due Date (date), Window (formula), WeekLabel (formula), Notes (rich text). 2 rows have no Class.
- Access: `$NOTION_TOKEN` from `~/.config/secrets/notion.env` (never print it). Tool: `npx -y easy-notion` or the REST API.

## Hard rules
- NEVER update, archive or delete the original database or any of its rows. All writes go to the new copy.
- Every write is verified by re-reading Notion (row counts, field-by-field comparison). A claimed write that is not visible in Notion
  is a failure of the whole task. (An earlier agent reported Notion rows it never created — this task exists to prove that can't happen.)
- Notion writes need the user's approval (phone prompt) once the OpenCode ask-policy is live.

## Phase 0 — Read and export (read-only)
1. Export schema (incl. formula expressions) and all rows to JSON + CSV in `/var/mnt/storage/drive/Outbox/notion-tracker-<date>/`.
2. Data-quality report: rows missing Class/Due Date, duplicates, past-due items not Done, status oddities, naming inconsistencies.

## Phase 1 — Duplicate
1. The API can only create a database under a page the integration can access. If no suitable page is shared with the integration,
   STOP and ask the user to create/share one (e.g. "Coursework v2").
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

## Log
