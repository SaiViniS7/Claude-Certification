# Content authoring guide

How to write lessons and questions for Claude Academy. The schema is enforced by `core/schemas.py`,
cross-file rules by `core/validation.py`. Run the validator after every change:

```powershell
.\.venv\Scripts\python scripts\validate_content.py
```

The reference example is [`content/lessons/D4/L-4.1.yaml`](../content/lessons/D4/L-4.1.yaml) with its
questions in [`content/questions/D4.yaml`](../content/questions/D4.yaml). Copy its shape.

## Files
| What | Where | Id format |
|---|---|---|
| Official lesson (one per task statement) | `content/lessons/<D1..D5>/L-<ts>.yaml` | `L-2.1` |
| Supplementary lesson (not on the exam) | `content/lessons/SUPP/SUPP-<nn>.yaml` | `SUPP-01` |
| Questions | `content/questions/<D1..D5|SUPP>.yaml`, list under `questions:` | `Q-2.1-01`, `Q-SUPP-01-01` |

## Accuracy rules (most important)
1. **Teach the exam's framing first.** The exam is written against the guide (`docs/official/`, v1.1).
   Task-statement key points are in `content/syllabus.yaml`.
2. **When current docs differ from the guide, add `current_docs_note`** to the lesson (and to any question
   whose answer depends on it). The known differences are listed in `docs/syllabus_map.md` §4:
   Task tool → Agent tool; `tool_choice: any`/forced returns 400 on the newest models; CLAUDE.md imports use
   `@path`; commands merged into skills; `allowed_tools` auto-approves but doesn't restrict.
3. **Never invent** API parameters, CLI flags, file names, exam facts, prices or limits. If you're not sure
   a detail is real, leave it out or say it in general terms.
4. **No model names in content.** Code reads the model from config/env (`os.environ["MODEL_ID"]`).
5. **Never copy** the guide's sample questions or any official exam material. All questions are original.
6. Out-of-scope topics (see `syllabus.yaml → out_of_scope`) only appear in `SUPP` content.

## Lesson fields
| Field | Rule |
|---|---|
| `id, domain, task_statements` | First task statement is the lesson's primary one and must match the domain. |
| `order` | Learning-path position, unique among official lessons. D4 = 1–6, D2 = 7–11, D1 = 12–18, D5 = 19–24, D3 = 25–30 (in task-statement order within a domain). SUPP lessons use 0. |
| `level` | beginner / intermediate / advanced |
| `source_type, reference, last_reviewed` | `official-objective` for official lessons; cite the guide section and docs pages. |
| `objectives` | 2–5 "you will be able to…" outcomes. |
| `simple_explanation` | ≥200 chars. Plain words, short sentences, a little markdown. Define jargon. |
| `why_it_matters`, `how_claude_uses_it` | ≥80 chars each. |
| `key_concepts` | ≥2 `{term, definition}`. |
| `business_scenario` | `{industry: banking|insurance|enterprise_it, title, text ≥120 chars}`. A concrete, realistic story. |
| `diagram` | `kind: graphviz`, a DOT `digraph`. Don't set colours or fonts (the app themes it). Keep it under ~10 nodes. |
| `implementation` | ≥80 chars: numbered steps to apply the idea. |
| `code` | Required when the task statement has `needs_lab: true`. `{language, caption, source, runnable: false}`. |
| `common_mistakes` | ≥2 `{mistake, fix}`. |
| `exam_tips` | ≥1: how this shows up in exam questions and which distractors to spot. |
| `current_docs_note` | Optional; see accuracy rule 2. |
| `interview_questions` | ≥2 `{q, a}`, answers ≥60 chars. |
| `lab` | Required when `needs_lab: true`: `{title, exercise (EX1–EX4 if it builds toward one), goal, steps ≥3, starter_code?, self_check ≥2, expected_result}`. |
| `reteach` | For "Teach me again": `{analogy ≥60 chars, industry_example (a different industry from business_scenario), contrast {tempting, correct, why}}`. A new angle, not a repeat. |
| `knowledge_check` | Question ids. Official lessons need at least one **beginner**, one **intermediate** and one **certification** question, all tagged with the lesson's primary task statement. |

## Question fields
| Field | Rule |
|---|---|
| `type` | Knowledge checks may use `mcq`, `multi_select`, `true_false`, `scenario`, `code`, `architecture`, `debugging`. (`match`, `fill_blank` arrive with the quiz engine.) |
| `difficulty` | beginner / intermediate / advanced / certification |
| `scenario` | `S1`–`S6` for scenario-based items (the exam's style). Use it on certification questions. |
| `industry` | Optional `banking|insurance|enterprise_it`. |
| `stem` | Clear, self-contained. For `multi_select`, end with "(Select N)". |
| `options` | 4–5 options, keys `A`–`E` (`true_false`: exactly 2). Plausible distractors, similar length. |
| `correct`, `select_count` | One key for single-answer types; `multi_select` needs ≥2 keys and `select_count` equal to that number. |
| `explanation` | ≥40 chars: why the right answer is right. |
| `option_explanations` | Every option, each ≥40 chars and different: why it's right, or exactly why it's wrong. |
| `hint` | ≥10 chars; nudges without giving the answer. |
| `code`, `code_language` | Optional snippet shown under the stem. |

Every question is shown with: "Original practice question – not an official Anthropic exam question."
The app adds that line; don't put it in the stem.

## Style
Short sentences. Everyday words. Banking, insurance and enterprise IT examples, spread roughly evenly.
Distractors should be things people really believe (e.g. "add 'be careful' to the prompt",
"raise the iteration cap"), not obviously silly options.
