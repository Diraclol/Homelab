# Task 003 — Public, universal release of web-orch (for OpenCode)

**Status:** QUEUED — do not start until the user says web-orch v0.3 is complete for their homelab + client-laptop setup.
**Goal:** turn the private `Diraclol/Web` into a general-purpose project anyone can use, published as a NEW PUBLIC repo.
The private repo stays as the user's own version.

## Steps
1. **Inventory personal specifics** (grep the repo): fx504 / duckdns / runs-on.dev domains, LAN/Tailscale IPs, `/var/home/jguy`,
   `/var/mnt/storage`, usernames, course profiles (MAT/CEG/ELG/GNG), FreeLLMAPI-specific assumptions, homelab-only docs
   (DEPLOY-FX504.md), default presets tuned for this box.
2. **Generalize:** move every specific into config with sensible defaults and `config/examples/` (homelab, laptop, single-machine);
   neutral onboarding; provider presets for common setups (Ollama, LM Studio, llama.cpp, OpenAI-compatible, OpenRouter).
3. **Docs for strangers:** install (Docker, binaries, desktop installers), quick start, configuration reference, screenshots, FAQ,
   CONTRIBUTING, SECURITY policy, CHANGELOG.
4. **License:** ask the user which one (MIT / Apache-2.0 / AGPL — note third-party licences of vendored KaTeX etc.).
5. **Security pass for public use:** threat model for internet-facing installs, default-deny settings, secrets handling, dependency audit.
6. **Fresh history:** create the public repo from a clean export — no private commit history, no secrets, no personal data.
   Verify with a secret scanner before the first push.
7. **CI + releases:** builds for Windows/Linux (macOS optional), signed if possible; first public release.
8. **Show the user everything before making it public.** Creating the public repo is the user's call.

## Rules
Follow ~/.config/opencode/AGENTS.md. No "Claude" mentions or AI co-author trailers in commits/files (user preference). Never touch Immich.
