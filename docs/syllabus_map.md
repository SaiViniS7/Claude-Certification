# Syllabus Map — Claude Certified Architect – Foundations (CCAR-F)

_Milestone 1 output · prepared 2026-12-09_

**Primary source:** *Exam Guide v1.1, effective November 2026* (`docs/official/`, git-ignored).
**Secondary sources:** the current docs at code.claude.com, platform.claude.com and modelcontextprotocol.io (checked 2026-12-09), and the user's screenshots of the certification page.
**Machine-readable version:** [`content/syllabus.yaml`](../content/syllabus.yaml). The app reads that file for all traceability.

---

## 1. What changed from the original brief

| Item | Original brief (unverified) | Official guide | Status |
|---|---|---|---|
| D1 | Agentic Architecture & Orchestration ~27% | Same, **27%** | ✅ verified |
| D2 | Claude Code Config & Workflows ~20% | **Tool Design & MCP Integration 18%** | 🔁 renumbered |
| D3 | Prompt Engineering & Structured Output ~20% | **Claude Code Configuration & Workflows 20%** | 🔁 renumbered |
| D4 | Tool Design & MCP Integration ~18% | **Prompt Engineering & Structured Output 20%** | 🔁 renumbered |
| D5 | Context Management & Reliability ~15% | Same, **15%** | ✅ verified |
| Beginner order | D3→D4→D1→D5→D2 | Same topics in the new numbering: **D4→D2→D1→D5→D3** | 🔁 renumbered |
| Format | unknown | 60 items · 120 min · MCQ + multiple-response ("select N") · 4 of 6 scenarios · scaled 100–1000, pass **720** · $125 · valid 12 months | ✅ verified |
| Objectives | topic list | **30 task statements** across 5 domains | ✅ verified |

Weights were also confirmed against the user's screenshot of the certification page.

---

## 2. Your candidate topics → official domains

| Candidate topic (from the brief) | Mapping | Notes |
|---|---|---|
| Claude ecosystem and models | **SUPP** | Not an objective. Model comparison and benchmarking are explicitly out of scope. |
| Messages API fundamentals: roles, `system`, `max_tokens`, `stop_reason` | **D1 (1.1), D4 (4.3)** | `stop_reason`, `max_tokens` and system prompts are named in-scope API concepts. |
| Streaming | **SUPP – out of scope** | Guide §17 lists streaming/SSE as out of scope. |
| Prompt engineering, system prompts, few-shot, XML tags | **D4 (4.1, 4.2)** | XML tags aren't named; taught as a supporting technique inside 4.1/4.2. |
| Structured outputs, JSON schemas, validation and retry | **D4 (4.3, 4.4)** | Pydantic validation-retry is explicitly in scope. |
| Tool use, descriptions, `tool_choice`, tool errors | **D2 (2.1, 2.2, 2.3), D4 (4.3)** | |
| MCP: hosts, clients, servers, tools, resources, prompts, transports, config | **D2 (2.2, 2.4)** for tools, resources, `isError`, `.mcp.json`, scopes | MCP *prompts* and *transports* aren't named in the guide → **SUPP** background. MCP hosting is out of scope. |
| Agent loop, multi-agent, subagents, decomposition, handoffs, HITL | **D1 (1.1–1.4, 1.6), D5 (5.2, 5.5)** | |
| Agent SDK hooks | **D1 (1.5)** | Not in the brief; a whole task statement. |
| Sessions: resume, fork | **D1 (1.7)** | Not in the brief. |
| Error handling, escalation, guardrails | **D2 (2.2), D5 (5.2, 5.3), D1 (1.4, 1.5)** | "Guardrails" in the exam sense = hooks and prerequisite gates. |
| Context windows, token management, summarisation | **D5 (5.1, 5.4)** | Token-counting algorithms are out of scope. |
| Prompt caching | **SUPP** (awareness only) | Out of scope beyond knowing it exists. |
| RAG and retrieval | **SUPP** | Embeddings and vector DBs are out of scope. Multi-source synthesis and provenance (**5.6**) is the in-scope part. |
| Claude Code: CLAUDE.md, settings, permissions, commands, skills, hooks, subagents, plan mode, CI/headless | **D3 (3.1–3.6), D2 (2.4, 2.5)** | Claude Code *settings/permissions* files aren't named → SUPP background. Claude Code hooks are SUPP; Agent SDK hooks are D1. |
| Batch processing | **D4 (4.5)** | Not in the brief; a whole task statement. |
| Review architectures, self-review limits | **D4 (4.6)** | Not in the brief. |
| Evaluation and testing | **D5 (5.5)** for confidence calibration, stratified sampling, segment accuracy | General eval frameworks → SUPP. |
| Security, prompt injection, responsible AI | **SUPP** | Not named as objectives. Constitutional AI/RLHF are out of scope. |
| Production deployment and architecture | **SUPP** | Cloud-provider config and MCP hosting are out of scope. |
| Extended thinking | **SUPP** | Mentioned only in 4.6, as *less* effective than an independent reviewer. |

---

## 3. Lesson plan: one core lesson per task statement

Beginner study order: SUPP foundations → **D4 → D2 → D1 → D5 → D3**.

| # | Lesson id | Task statement | Lab | Primary scenarios |
|---|---|---|---|---|
| 1 | L-4.1 | Explicit criteria to cut false positives | – | S5 |
| 2 | L-4.2 | Few-shot prompting | – | S5, S6 |
| 3 | L-4.3 | Structured output via tool use & JSON schemas | ✅ | S6 |
| 4 | L-4.4 | Validation, retry & feedback loops | ✅ | S6 |
| 5 | L-4.5 | Batch processing strategies | ✅ | S5, S6 |
| 6 | L-4.6 | Multi-instance & multi-pass review | – | S5 |
| 7 | L-2.1 | Tool interface design | ✅ | S1, S3 |
| 8 | L-2.2 | Structured MCP error responses | ✅ | S1, S3 |
| 9 | L-2.3 | Tool distribution & `tool_choice` | ✅ | S3 |
| 10 | L-2.4 | Integrating MCP servers | ✅ | S4 |
| 11 | L-2.5 | Built-in tools | ✅ | S4 |
| 12 | L-1.1 | Agentic loops | ✅ | S1 |
| 13 | L-1.2 | Coordinator–subagent orchestration | ✅ | S3 |
| 14 | L-1.3 | Subagent invocation & context passing | ✅ | S3 |
| 15 | L-1.4 | Enforcement & handoff patterns | ✅ | S1 |
| 16 | L-1.5 | Agent SDK hooks | ✅ | S1 |
| 17 | L-1.6 | Task decomposition strategies | – | S3, S5 |
| 18 | L-1.7 | Session state, resume & fork | ✅ | S4 |
| 19 | L-5.1 | Preserving context in long interactions | ✅ | S1 |
| 20 | L-5.2 | Escalation & ambiguity resolution | – | S1 |
| 21 | L-5.3 | Error propagation in multi-agent systems | ✅ | S3 |
| 22 | L-5.4 | Context in large codebase exploration | ✅ | S4, S2 |
| 23 | L-5.5 | Human review & confidence calibration | ✅ | S6 |
| 24 | L-5.6 | Provenance & uncertainty in synthesis | ✅ | S3 |
| 25 | L-3.1 | CLAUDE.md hierarchy & modularity | ✅ | S2 |
| 26 | L-3.2 | Slash commands & skills | ✅ | S2 |
| 27 | L-3.3 | Path-specific rules | ✅ | S2 |
| 28 | L-3.4 | Plan mode vs direct execution | – | S2 |
| 29 | L-3.5 | Iterative refinement | – | S2 |
| 30 | L-3.6 | Claude Code in CI/CD | ✅ | S5 |

The guide's four preparation exercises (EX1–EX4) are spread across the labs above. Mapping is in `syllabus.yaml → exercises`.

**SUPP foundations (labelled "Not on the exam")**: Claude ecosystem & models · Messages API basics · Streaming · Prompt caching · RAG & embeddings · MCP prompts & transports · Claude Code settings, permissions & hooks · Security & prompt injection · Production deployment.

---

## 4. The guide vs current docs (2026-12-09): taught as "Current docs note"

The app always teaches **the exam's framing first**, because the exam is written against the guide. It then adds a clearly marked note when current docs differ.

| # | Guide says | Current docs say | How the app handles it |
|---|---|---|---|
| 1 | Subagents are spawned with the **Task** tool; coordinator `allowedTools` must include `"Task"` | Claude Code renamed the tool to **`Agent`** in v2.1.63. `Task(...)` references still work as an alias. ([sub-agents](https://code.claude.com/docs/en/sub-agents.md)) | Questions say "Task tool" (the exam term); explanations note the rename. |
| 2 | `tool_choice: "any"` and forced `{"type":"tool"}` guarantee a tool call | On Opus 5.5, Sonnet 5.5 and Fable/Mythos 5.x these return **HTTP 400**. Use `auto` + `strict: true`, or structured outputs. ([define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools.md)) | Exam answers follow the guide; a note explains the current model behaviour. Lab code uses the currently valid pattern. |
| 3 | "@import syntax" for CLAUDE.md | The syntax is **`@path/to/file`**; there's no `@import` keyword. ([memory](https://code.claude.com/docs/en/memory.md)) | Lessons show `@docs/testing.md`, and say the guide calls this "@import". |
| 4 | Project slash commands in `.claude/commands/` | Still works, but commands have been **merged into skills**. ([skills](https://code.claude.com/docs/en/skills.md)) | Both taught; exam answers use `.claude/commands/`. |
| 5 | `allowedTools` framed as the list of tools an agent can use | In the Python SDK, `allowed_tools` **auto-approves** listed tools but doesn't by itself restrict the agent to them. Restriction comes from `AgentDefinition.tools` / `disallowedTools`. ([python ref](https://code.claude.com/docs/en/agent-sdk/python.md)) | Taught as a nuance in L-1.3 and L-2.3. |
| 6 | Built-in Grep and Glob are the search tools | On macOS, Linux and WSL, Glob and Grep are **absent from Claude Code's default tool set**; Claude searches with `find`/`grep` via Bash unless they are enabled. ([tools reference](https://code.claude.com/docs/en/tools-reference.md), checked 2026-12-09) | L-2.5 teaches the exam framing and notes this. |
| 7 | CLAUDE.md supplies context to `claude -p` CI runs | Still true by default, but docs recommend **`--bare`** for scripted runs, which skips CLAUDE.md, skills, MCP and hooks, and say it will become the default for `-p` later. ([headless](https://code.claude.com/docs/en/headless.md), checked 2026-12-09) | L-3.6 keeps the exam framing and warns not to use `--bare` when CI relies on CLAUDE.md (or to pass context with flags). |

Confirmed unchanged: `stop_reason` values `tool_use` / `end_turn`; `-p/--print`; `--output-format json`; `--json-schema`; `--resume` by ID or name (CLI); `/memory`; `/compact`; `.claude/rules/` with `paths:` frontmatter; skill frontmatter `context: fork`, `allowed-tools`, `argument-hint`; `.mcp.json` `${VAR}` expansion; user-scope MCP in `~/.claude.json`; MCP `isError` on `tools/call` results; Agent SDK `ClaudeAgentOptions`, `AgentDefinition`, `fork_session`, `PreToolUse` / `PostToolUse` hooks.

---

## 5. Still unverified, or that the app can't reproduce

1. **Scaled scoring.** The real exam equates scores across forms. The app can't, so the mock exam reports percent correct with an *approximate* threshold (default 72%, editable) labelled "practice setting".
2. **Items per scenario.** The guide says 60 items and 4 scenarios but not how items split per scenario. The app assumes 15 per scenario (configurable).
3. **Multiple-response scoring.** The guide doesn't say whether partial credit exists. The mock exam uses all-or-nothing (strict); practice quizzes give labelled partial credit.
4. **Agent SDK `resume` by name.** The CLI accepts a session name; the Python SDK docs only show a session ID. Lessons say so.
5. **Python `AgentDefinition` field casing.** The current reference shows camelCase fields (e.g. `disallowedTools`). Lab code will be run-checked against the installed SDK before it's labelled runnable; otherwise it's labelled illustrative.
6. **Prep course URLs.** The certification page lists the course titles; the URLs need adding in Settings.
7. **Guide changes.** The guide says it's "subject to change without notice". Re-check its version and date before the exam, and update `content/syllabus.yaml`.

---

## 6. Traceability rules (enforced by the validator from milestone 3)

- Every task statement has exactly one primary lesson, and at least one question at each of beginner, intermediate and certification level.
- Every official question carries ≥1 `task_statements` id that exists in `syllabus.yaml`. SUPP items carry none.
- Every mock exam item comes from an official (non-SUPP) question with a `scenario` tag.
- `docs/traceability.md` is generated from the content bank: TS → lessons → question IDs → counts by level and scenario.
