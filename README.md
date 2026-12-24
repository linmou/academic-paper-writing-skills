# Academic Paper Writing Skills

Intent: install one agent skill that refines an author's paper draft or argument outline into a better version, together with the two skills it depends on. The author supplies the logic; the skill does not generate a paper from a topic.

| Skill | Role |
|---|---|
| [`academic-paper-writing`](skills/academic-paper-writing/SKILL.md) | Refines the author's draft or outline: rubric review and rewriting by section, optional blind-judge style work, compilation, and simulated peer review |
| [`build-human-writing-dataset`](skills/build-human-writing-dataset/SKILL.md) `1.0.0` | Builds the human-written reference corpora and checks them with an all-human control |
| [`rubric-construction`](skills/rubric-construction/SKILL.md) `2.0.0` | Writes and audits one scoring rubric at a time |

## Install

Keep the three folders side by side, because they refer to each other by relative path:

```bash
git clone https://github.com/linmou/academic-paper-writing-skills.git
cp -R academic-paper-writing-skills/skills/* ~/.claude/skills/
```

Use your agent's own skills folder if it is not Claude Code.

## Requirements

- Python 3.11 or later, and `pdftotext` (Poppler) to extract samples from PDFs.
- For rubric voting (`rubric_vote.py`), the command-line tools of the models you choose:

| Method | Tools |
|---|---|
| Cost-effective | `claude`, `agy-mp` |
| Expensive | `claude`, `agy-mp`, `codex` |

`agy-mp` is the Gemini command used by the author. To use other models, edit `MODELS` in `rubric_vote.py` and the `finders` and `judges` in your run config.

## Test

```bash
for t in academic-paper-writing/scripts build-human-writing-dataset/tests rubric-construction/tests; do
  (cd skills/$t && uv run --no-project --with pytest --with pyyaml python -m pytest -q .)
done
```
