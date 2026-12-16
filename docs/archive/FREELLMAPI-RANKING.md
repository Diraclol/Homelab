# FreeLLMAPI model ranking for the MAIN role

Measured 2026-12-09 (evening, EST) on fx504, directly against FreeLLMAPI (`127.0.0.1:8082/v1`, v0.16.70), not through web-orch.
Goal: put the best model first in web-orch's MAIN chain and fall down the list when a model runs out of quota or fails.
MAIN does agentic work in OpenCode: a tool call every step, long sessions, VHDL/digital-design labs, general coding.

## Result: chain now configured

Preset `labs-test` ("Labs test v3"), applied as roles rev 9:

| Role | assign | fallback (in order) |
|---|---|---|
| MAIN | `freellmapi/gemini-3-flash-preview` | `gpt-oss-120b` → `nemotron-3-ultra-550b` → `nemotron-3-super-120b` → `qwen-3.8-27b` → `gemini-3.5-flash` → `gemini-3.6-flash` → `freellmapi/auto` (last resort) |
| ADVISOR | `tier:zen` (unchanged) | `freellmapi/gpt-oss-120b` (unchanged; it is the best model other than MAIN #1) |
| CHECKER | `local/local-deep` (unchanged) | none |

All fallback entries have the `freellmapi/` prefix. Mode is still `advisor+main+checker`.
Check: a `web/main` request (main-only override) answered with `x-web-route: freellmapi/gemini-3-flash-preview`, `x-web-attempts: 1`, receipt outcome `ok`.
web-orch runs a role as `assign` + every `fallback` entry, de-duplicated, in order (`roles::resolve`). The stored receipt's `decision.chain` shows only the first entry. That is how receipts are stored; the fallbacks are still used.

## Ranking

Quality = T1 (1) + T2 (3) + T3 (3) + T4 (1) + T5 (1), max 9. Ties are broken by speed (median total time per request).
Context is what web-orch's `/v1/models` reports for `freellmapi/<id>`. "via" is the upstream FreeLLMAPI routed to (`x-routed-via`).

| # | model | ctx | T1 | T2 | T3 | T4 | T5 | quality | median s | TTFT s | tok/s | via | notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | gemini-3-flash-preview | 838k | 1 | 3 | 3 | 1 | 1 | **9** | 4.2 | 4.2 | 33 | google | best all-rounder; tool call in 0.9 s |
| 2 | gpt-oss-120b | 104k | 1 | 3 | 3 | 1 | 1 | **9** | 5.9 | 3.1 | 100 | cloudflare | |
| 3 | nemotron-3-ultra-550b | 800k | 1 | 3 | 3 | 1 | 1 | **9** | 6.5 | 6.0 | 50 | nvidia | T5 took 51 s |
| 4 | nemotron-3-super-120b | 209k | 1 | 3 | 3 | 1 | 1 | **9** | 15.1 | 11.5 | 51 | sealion | served as Nemotron-SEA-LION-v4.8-120B (a fine-tune) |
| 5 | qwen-3.8-27b | 209k | 1 | 3 | 3 | 1 | 1 | **9** | 19.2 | 15.0 | 40 | cloudflare | T2 took 189 s, T5 163 s (slow) |
| 6 | gemini-3.5-flash | 838k | 1 | 3 | 3 | 1 | 1 | **9** | 24.5 | 23.9 | 8 | google | ~25 s even for a single tool call |
| 7 | gemini-3.6-flash | 838k | 1 | 3 | 3 | 1 | 1 | **9** | 35.2 | 34.3 | 7 | google | ~24-38 s per call |
| 8 | qwen3.8-27b | 209k | 1 | 3 | 3 | 0 | 1 | 8 | 0.9 | 0.3 | 162 | groq | fastest strong model; T4 fixed with sed, but the fix still does not compile |
| 9 | gpt-oss-20b | 104k | 1 | 3 | 3 | 1 | 0 | 8 | 2.1 | 2.1 | 484 | cloudflare, groq | T5 FSM wrong (15 mismatches) |
| 10 | glm-4.7-flash | 104k | 1 | 3 | 3 | 1 | 0 | 8 | 26.4 | 15.0 | 38 | cloudflare | T5 misses overlapping detections |
| 11 | poolside-laguna-xs-2.1 | 104k | 1 | 2 | 3 | 1 | 0 | 7 | 1.4 | 0.3 | 123 | nvidia | T2 A2 vague (no delta-cycle reason); T5 misses overlaps |
| 12 | agnes-2.5-flash | 209k | 1 | 2 | 3 | 0 | 1 | 7 | 5.5 | 5.0 | 174 | agnes | T2 A1 wrong (MASK not shifted); T4 fix does not compile |
| 13 | nemotron-3.5-lightning | 838k | 1 | 3 | 3 | 0 | err | 7 | 19.2 | 8.2 | 107 | openrouter | T4 fix does not compile; T5 stream interrupted by provider |
| 14 | llama-4-scout | 104k | 1 | 1 | 0 | - | - | 2 | 4.8 | 0.3 | 32 | cloudflare | **streamed output loses every digit** (see below) |
| 15 | mistral-small-3.1-24b | 104k | 1 | 0 | 0 | - | - | 1 | 3.1 | 0.4 | 57 | cloudflare | **streamed output loses every digit** |
| - | gemini-3.7-flash | 838k | 1 | 3 | 429 | - | - | partial | 31.6 | 31.2 | 7 | google | T1+T2 perfect, T3 rate-limited; not ranked |

### Unavailable now (rate limits or no key)

| model | ctx | result |
|---|---|---|
| glm-5.3-flash | 800k | 429 twice (all keys paused by provider free limits) |
| gemini-3.8-flash | 838k | 429 twice |
| mistral-large-4 | 838k | 429 twice (FreeLLMAPI already listed it as `exhausted`) |
| mistral-code | 204k | 429 twice |
| codestral-2508 | 204k | 429 twice |
| ministral-14b | 209k | 429 twice |
| gemini-2.5-flash | 838k | 429, then 503 "No provider key is set up for any provider that has this model" |
| gemma-4-31b, gemma-4-26b-a4b | 209k | 422 `no_tools_model` (no key that has this model supports tool calls), then 429. They cannot be MAIN. |

Each was tried in the first pass and once more about 10 minutes later. There was no retry loop. Re-test these when the quotas reset. glm-5.3-flash and gemini-3.8-flash are the most interesting ones to retry.

## Method

- Candidates: 25 chat models that FreeLLMAPI lists as available with tool support. Embedding, guard/safety, parse, vision-only and robotics models were skipped, and so were `auto`, `fusion` and the `claude-*` slots. Large and recent models were tested first.
- The same prompts were sent to every model: `temperature 0`, streamed (`stream_options.include_usage`), model pinned by id, at most about 5 requests per model. After a 429/quota error the model was marked unavailable and skipped.
- **T1 tool call (1):** one tool, `run(command)`. Prompt: run exactly `ls -la /tmp/lab_42 && echo done`. Pass = exactly one `run` call with exactly that argument.
- **T2 RTL reasoning (3):** the answer key was written first (`freellmapi-rank/T2-key.txt`), and answers were graded strictly by hand.
  1. In one ASM state, `DISPLAY <- MASK` and `MASK <- MASK<<1`, starting from MASK=00000100. Pass = DISPLAY=00000100 and MASK=00001000.
  2. Why a testbench sees the old `q` right after `wait until rising_edge(clk)`. Pass = the signal update is scheduled for the next delta cycle.
  3. One-hot flip-flops for 5 states. Pass = 5, and 3 for binary.
- **T3 VHDL (3):** write `shreg8`, an 8-bit register with synchronous active-high reset to 00000001 that rotates left when `en`='1'. The code was extracted, then GHDL (`hdlc/ghdl:llvm`, `--std=08`) analysed it and ran the self-checking testbench `tb_shreg8.vhd`. The testbench checks reset priority, rotation, hold, wrap and that reset is synchronous. Pass = it analyses and has 0 errors. The testbench was checked first: a reference design passes it and a wrong design (async reset, shift instead of rotate) fails it.
- **Tie-break T4 + T5 (1 + 1):** the base suite saturated, with 10 models at 7/7. So the 13 models with 6-7/7 got two harder GHDL-graded tests:
  - **T4 agentic repair:** a three-tool agent (`run`, `read_file`, `write_file`) picks up a transcript where it already ran GHDL and got `no function declarations for operator "+"`, then read the broken `counter4.vhd`. Pass = its next action fixes the file and the fix passes `tb_counter4.vhd`. A `write_file` was graded directly. A `run` with sed was applied and then checked.
  - **T5 FSM:** a Moore detector `det1011` with overlapping detections and synchronous reset, checked against `tb_det1011.vhd` on a 40-bit stream with 9 detections.
- Speed: median total time over all of a model's successful requests. TTFT is the median time to the first streamed token or tool-call delta. tok/s = completion tokens ÷ total time. For Gemini, the long hidden thinking time pulls tok/s down.
- Harness, testbenches, key and raw results: `docs/model-lab/freellmapi-rank/`. Scratch: `/var/mnt/storage/tmp-lab/llm-rank/`.

If the spec's base score (T1+T2+T3) is used alone, ten models tie at 7/7, and speed would put `qwen3.8-27b` (groq, 0.9 s) and `gpt-oss-20b` first. The tie-break tests show that both make mistakes on harder agentic and FSM work, so they come after the 9/9 models.

## Findings

- **Digits lost in streaming (FreeLLMAPI → Cloudflare).** Streamed answers from `llama-4-scout` and `mistral-small-3.1-24b` (both `@cf/...`) lose every digit: `std_logic_.all`, `std_logic_vector( downto )`. The same T3 prompt without streaming returns intact code: llama-4-scout's then passes the testbench, and mistral-small's has 1 mismatch. Other Cloudflare models (gpt-oss-120b/20b, glm-4.7-flash, qwen-3.8-27b) stream correctly. OpenCode streams, so keep these two out of every chain until the bug is fixed. It probably belongs upstream, in FreeLLMAPI's Cloudflare stream adapter.
- **Google pool.** gemini-3-flash-preview (#1), 3.5 and 3.6 share one Google project quota. When Google runs dry, MAIN falls through to gpt-oss-120b (Cloudflare) and the two Nemotrons (NVIDIA, SEA-LION), which are on other providers. In the first pass, five Gemini models run at once gave 429 on 3.7/3.8. Expect Gemini quota to be the first to go during long sessions.
- **Slow models in the tail.** Gemini 3.5/3.6 take about 25-35 s per turn, including single tool calls. They score 9/9 but are painful for step-by-step agent work, so they sit after the fast 9/9 models. `freellmapi/auto` stays last as the final safety net.
- **Known web-orch caveat (not fixed here).** One model's "quota exhausted" reply can cool the whole `freellmapi` provider in web-orch, which would cut the chain short. If every model shows "quota cooling until …", reset it with `POST /api/providers/freellmapi/breaker/reset` (admin key).

## FreeLLMAPI's own ordering for `auto` (reported only, not changed)

- Global strategy now: `balanced` (scored). `routing_info` top models: poolside/laguna-xs-2.1, llama-3.2-3b (cloudflare), nemotron-3.5-lightning, gpt-oss-120b, qwen3.8-27b (groq), nemotron-3-ultra-550b, …. That order is not the quality order measured here.
- `set_routing_strategy` accepts `priority` (= manual chain order), `balanced`, `smartest`, `fastest`, `reliable`, `custom` and `decision`. Changing it is **global** for every `auto` caller.
- Less invasive option: FreeLLMAPI supports **named chains (profiles)** with their own `routing_strategy`:
  1. `POST /api/profiles` with `{"name":"main-ranked","empty":true}`.
  2. Add the ranked models in order with `PUT /api/fallback?profile=<id>` (and `PUT /api/profiles/<id>/reorder`), or on the dashboard's Models page.
  3. `PUT /api/profiles/<id>` with `{"routing_strategy":"priority"}`.
  4. Call it as model `auto:main-ranked`.

  The global strategy and the default chain stay untouched. web-orch could then use `freellmapi/auto:main-ranked` as a single fallback entry, and FreeLLMAPI would walk the ranking itself across keys and platforms.
