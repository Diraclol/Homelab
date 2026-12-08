# Legacy notes (2026-08 to 2026-09)

Kept from the old status tracker and incident log when the docs were shortened on 2026-12-08. These describe the
setup before OpenCode; they are no longer current.

## Rejected options at the time

```
Jira / Todoist / self-hosted trackers → Jira is team ceremony for a solo list, Todoist has no notes,
                                        self-hosted means schoolwork lives on this box.
Local LLMs for agent work            → llama3.2:1b and qwen2.5:1.5b could not do reliable tool calling.
                                        (Superseded: local-deep passed the OpenCode probation in 2026-12.)
Routing Copilot through a gateway    → same credits, no gain, and the pattern that got third-party tools
                                        cut off from subscriptions.
Anime streaming apps                 → piracy sources. Jellyfin is the legitimate option.
```

## Deferred ideas with triggers

| Idea | Trigger |
|---|---|
| OmniRoute + OpenCode as a second agent | burning the Copilot credits before the 20th of a month (done differently: OpenCode is the agent now) |
| claude-mem, persistent agent memory | re-explaining the setup every session despite an instructions file |
| Two-way phone control | wanting to reply to the weekly digest (done differently: OpenCode phone app) |
| Copilot CLI | rolled back with zero credits spent; reinstall when there is a workload |

## Rate limits and quotas (verified 2026-09)

```
Gemini 3.7 Flash        5 RPM · 250K TPM · 20 requests per day
Gemini 3.5 Flash Lite  15 RPM · 250K TPM · 500 per day
Gemma 4 31b            30 RPM ·  16K TPM · not usable for documents
Copilot Student        200 AI credits/month; completions unlimited; auto model only
NotebookLM free        100 notebooks · 50 sources each · 50 chats/day
```

RULE: Gemini limits are per Google Cloud PROJECT, not per API key. Extra keys on the same project do not help.
RPD resets at midnight Pacific. Read them off AI Studio's rate-limits page, never a blog post.

## Standing rule

Measure before building. The first agent was built on an assumption and cost six hours; Copilot was installed and
removed before a single credit was spent. Both times the fix was the same: get evidence first, then build to fit it.
