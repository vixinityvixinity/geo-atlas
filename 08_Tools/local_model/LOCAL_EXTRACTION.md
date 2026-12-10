# Local extraction (no Claude tokens)

`extract_local.py`: Typhoon OCR 1.5 3B page text, then `qwen3.5:9b` (Ollama, JSON schema), then deterministic
conversion into the packet-2 records read by `extraction/pipeline.py build`.

Output is a staged proposal in `extraction/local-runs/<run>/` with its own registry copy. Nothing is written to
Core, no permanent IDs are allocated, and nothing is editorially or scientifically verified.

```
02_OCR\work\venv\Scripts\python.exe 08_Tools\local_model\extract_local.py night  --run night-01 --hours 11
02_OCR\work\venv\Scripts\python.exe 08_Tools\local_model\extract_local.py report --run night-01
```

- Stop: create `local-runs/<run>/STOP`. Resume: run the same command again (finished pages are skipped).
  After a crash or reboot delete `local-runs/<run>/.lock` first.
- Heat: every model call starts at 65 C or lower; a call reaching 79 C is abandoned and retried with part of the
  model on the CPU. No temperature reading means no model call.
- The PC is kept awake only while the runner process lives.

## Benchmark (2026-12-10)

Against editorially reviewed items; matching is by overlap of the cited source passage.

| | dev, 4 pages | held-out, 10 pages |
|---|---|---|
| reviewed items with a one-to-one match | 85% | 87% |
| reviewed passages at least half covered by some item | 70% | 61% |
| local items that sit on a reviewed passage | 100% | 97% |
| local items with a one-to-one match | 77% | 70% |
| Thai term agrees (on matches) | 41% | 37% |
| item type agrees (on matches) | 71% | 56% |
| numbers in reviewed summaries also in local summaries | 42% | 52% |

On dev, `gemma4:12b` was no better than `qwen3.5:9b` (0.65 against 0.71 one-to-one precision), so Qwen is used.
In 16 random held-out summaries read against their cited text, 15 were faithful and 1 shifted a meaning.
The Thai-term guard was added after that reading, and the held-out table is the rerun with it.

Known gaps: content inside maps and figures is not extracted (the OCR model's figure descriptions are not source
text); the model proposed no relationships on the benchmark pages; formulas become plain facts, so check
quantitative TECH and PHYS pages; items continuing across pages are split.

## Morning review (small Claude or human pass)

Read `summary.json`, then only `flags.json` (number not in source, Thai term not in cited lines, second OCR
disagrees, Fact Audit link) and `thin_pages`. A record without a flag is still unverified: spot-check a sample.

## Other tedious work

`chat(model, messages, json_schema)` is the reusable step: structured output with the heat guard. Taxonomy
placement drafts, node type checks and first-pass record review can be added as further commands on it. Each needs
its own benchmark against reviewed decisions before its output is relied on. None of these is built yet.
