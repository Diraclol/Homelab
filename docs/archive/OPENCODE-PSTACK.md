# pstack in OpenCode (fx504)

Added 2026-12-07. OpenCode v2.4.5, global config `~/.config/opencode/`.

## Source and license

- Source: https://github.com/backnotprop/pstack, commit `f9979ee` (2026-12-07). It mirrors `cursor/plugins/pstack` (upstream 0.15.51) by Lauren Tan.
- License: MIT. Copying and adapting is allowed if the notice stays. Every installed skill folder has a `LICENSE-pstack` file with the MIT text and a note on what changed.
- No upstream install script was run. pstack has no OpenCode adapter, and `npx skills add` would write into `~/.agents/skills` or another home-folder skills directory that OpenCode also scans, so skills would load twice. The files were copied and adapted instead. The build script is `~/Workspace/pstack-try/build/adapt.py`. It reads a clone at `/tmp/pstack-research/repo` and fails if an upstream line it rewrites has changed.

## What was adapted

- Tool names: the `subagent` tool (`agent: "general"`, `"explore"` for read-only work, `"poteto-agent"`, `"comment-sicko"`) replaces Cursor's `Task`. The `question` tool replaces `AskQuestion`.
- Models: the Cursor model names (opus, fable, gemini) are gone. Every role inherits the parent model. Panels use `web/smartest` and `web/fastest`. The settings file is `~/.agents/pstack-models.md`.
- Transcripts: OpenCode 2.4 keeps sessions in `~/.local/share/opencode/opencode.db`, not in `storage/`. The recall, reflect, show-me-your-work and session-pickup skills now use `opencode session list` and `opencode session export <id>`.
- House rules: poteto-mode, worker.md and every skill now say that AGENTS.md and the permission rules come first. That means no Immich access, backups before overwrites, no secrets, and no sudo. Commits stay local unless you ask for a push or PR. No AI co-author lines.
- Opening a PR now means local commits by default. A push or PR happens only when you ask.
- Every skill ends with an "OpenCode note". It gives the skill folder path and a safe-experiments rule: run proofs in `mktemp -d`, and never run cp, mv, rm or rsync with a path variable that might be empty. This rule was added after testing (see Known issues).
- `teach` lost its image-generation step and uses Mermaid or ASCII instead. Its description sends course study to the `tutor` agent.

## What was added

Skills (51, in `~/.config/opencode/skills/<id>/SKILL.md`). All are manual-only (`disable-model-invocation: true`), so they do not fill the model's context.

| Group | Skills |
|---|---|
| Core | poteto-mode (13 playbooks + worker.md), figure-it-out |
| Understand | how, why, teach, bro, in-your-own-words, sharpen, reframe, recall, ketchup |
| Review and rigor | architect, arena, swarm, interrogate, blast-radius, tdd, benchmark-checklist, no-comments, unslop, technical-writing, typescript-best-practices, show-me-your-work (with `scripts/log.sh`), reflect, correct |
| Verification | create-verification-skill, maintain-verification-skill |
| Principles (24) | principle-attack-the-premise ... principle-type-system-discipline. poteto-mode reads them on demand. |

Agents (`~/.config/opencode/agents/`):

- `poteto` (primary): reads poteto-mode first and works in that style. AGENTS.md wins.
- `poteto-agent` (subagent): poteto-mode's delegate. Reads worker.md and SKILL.md before it works. It cannot run `git push` or `sudo`.
- `comment-sicko` (subagent): deletes comments in a scope and flags code to reshape. It cannot run `git push`, `commit`, `reset`, `checkout`, `stash` or `sudo`.

Agent rules only add denies. The global Immich deny rules still apply to all three.

Commands (`~/.config/opencode/commands/`). They use a `ps-` prefix so they cannot clash with skill IDs.

| Command | What it does |
|---|---|
| `/poteto <task>` | Switches to the `poteto` agent and runs the task through poteto-mode. |
| `/ps-bro` | Says your last answer again in plain words. |
| `/ps-unslop <text or path>` | Removes AI tells from text. It does not edit a file unless you ask. |
| `/ps-how <question>` | Explains a subsystem through a read-only `explore` subagent. |
| `/ps-why <file, symbol or line>` | Gives the reasoning behind a piece of code, from git history and PRs. Read-only. |
| `/ps-blast-radius [scope]` | Shows what else a change can break, proven by running code. |
| `/ps-interrogate [scope]` | Adversarial review: only findings proven by a run survive. Spends quota for each reviewer. For a quick side-by-side of two models, use `/web-compare`. |
| `/ps-no-comments [scope]` | Comment Sicko removes comments in the scope, and the parent applies the accepted findings. |

To use any other skill, attach it with the `/skills` picker or `@<skill-id>` in the TUI. You can also tell the agent to read `~/.config/opencode/skills/<id>/SKILL.md`.

Why commands read the file directly: OpenCode leaves manual-only skills out of the model's skill list, and the `skill` tool then refuses them. In a test, the model said "I don't have access to an `unslop` skill". The commands now name the file path. Attaching a skill with the picker works, because OpenCode puts the skill text into the message.

## Skipped, and why

- make-bot-ui and automations/benny: built on Cursor routines, Slack and webhooks. Nothing like them runs here.
- ketchup-video: the render-and-check loop is too heavy for free models.
- statechart and the formal-verification pair: need mise, Java, TLC and network on first run.
- setup-pstack: picks Cursor model names. `~/.agents/pstack-models.md` was written by hand instead.
- poteto-help, no-prose, automate-me: low value here. automate-me would also need a rewrite for the SQLite session store.
- Playbooks hillclimb, trace-forensics, visual-parity, eval, babysit, shipping, autopilot-full, autopilot-stack and worktree-cleanup, plus the watch-pr, worktree-audit and bootstrap scripts: they assume a GitHub merge-queue team, Bugbot, iOS simulators or Cursor tools. figure-it-out covers those cases.
- Optional changes not made: `opencode.jsonc` and `AGENTS.md` were not edited. The todo tool stays off (`experimental.todo`), so poteto-mode keeps its checklist in the reply.

## Tests (2026-12-07, default model `freellmapi/auto`)

Each test used a new session through the local server API (`~/Workspace/pstack-try/build/octest.py`), in the scratch git repo `~/Workspace/pstack-try/scratch-repo` unless noted.

| Item | Result |
|---|---|
| Skill loading | `GET /api/skill` lists 58 skills: 51 pstack, 4 own and 3 built-in. All 51 pstack skills have `autoinvoke: false`. A reference check found no missing files or skill names. |
| `/ps-unslop` | Read the skill and rewrote the sample, naming the unslop rule behind each cut. |
| `/ps-why` | Read the skill, ran `git log` and `git show`, explained the stamp change from the commit message, and said what the record does not answer. |
| `/ps-how` | Spawned `subagent` with `agent: "explore"` and returned a structured explanation. |
| `/ps-bro` | Retold the previous jargon answer in two plain sentences. |
| `/ps-no-comments` | Spawned `comment-sicko`, which removed 6 comment lines from `sizes.py`. The file now matches HEAD again. |
| `/poteto` (run in `~/homelab`) | Switched to the `poteto` agent, read poteto-mode, restated the goal, routed to Investigation and answered. |
| `poteto-agent` | Spawned from `build`. Read worker.md and quoted its no-push rule. |
| `/ps-blast-radius` | Found the real hazard: an empty `$src` makes `cp -a "$src/."` copy `/`. It proved this by running it (see Known issues). |
| `/ps-interrogate` | Ran 4 adversaries in parallel. It reported flattening, file-input failure and the empty-`$src` hazard, and dropped one finding as normal coreutils behavior, not a regression. |
| Skill attach (`sharpen`, `in-your-own-words`) | The skill text arrived in the message. sharpen was applied. in-your-own-words was ignored: the model changed `backup.sh` although the prompt said "do not implement yet". That is a model limit. |
| Immich denial | Not run. The test harness blocked a prompt that asked an agent to list the Immich library. The config-level evidence: `opencode debug agents` shows the Immich deny rules for all three new agents, and the new agents only add denies. |

## Known issues

- **Unsafe experiments by free models.** Twice, `/ps-blast-radius` and `/ps-interrogate` set `src=""` and ran `cp -a "$src/." <dir>` to prove the hazard. Both runs copied parts of `/` into `/tmp`: about 38 MB each from etc, proc, run, sys and sysroot. Neither copy reached `/var`, and both were deleted. The model also ran `pkill -f "cp -a"`. The safe-experiments rule is now in every skill and in both commands. It is text only, not enforcement, so watch these two commands, or run them on a stronger model (`web/smartest`).
- Free models skip steps. They do not always read every playbook or principle file, and they sometimes act before playing back the goal.
- arena and interrogate start several subagents. Each one spends free-tier quota.
- benchmark-checklist still mentions the Hillclimb playbook, which was not installed. It is harmless.

## Undo

Backups are in `/var/mnt/storage/backups/cleanup-2026-12-06/opencode-pstack/`: `opencode.jsonc`, `AGENTS.md`, the full config before the install (`opencode-config-before-pstack.tgz`), and snapshots `pstack-install-v1..v3.tgz`. To remove pstack, delete the skill folders that contain `LICENSE-pstack`, the three agents, the `poteto.md` and `ps-*.md` commands, and `~/.agents/pstack-models.md`. Then run `opencode reload`.

## Ask-before rules (added 2026-12-07)
After test models twice ran `cp -a "$src/." …` with an empty `$src` (copying parts of `/` into `/tmp`, once 9.5 GB),
the three pstack agents (`poteto`, `poteto-agent`, `comment-sicko`) now **ask** before any shell command matching
`*rm -rf*`, `*rm -fr*`, `*rm -Rf*`, `*rm -r -f*`, `*rm -f -r*`, `*cp -a*`, `*cp -ar*`, `*cp -ra*`.
The approval shows in the OpenCode app (phone). `opencode run` auto-rejects asks.
The two Immich shell denies are repeated after these rules in each agent file, so an ask can never loosen them
(last match wins). Verified live: `rm -rf <test dir>` under `poteto` produced a permission request; rejected; folder untouched.
Backup of the agent files before the change: /var/mnt/storage/backups/cleanup-2026-12-06/opencode-pstack/agents-before-ask-*/
