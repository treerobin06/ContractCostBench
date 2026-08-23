# ContractCostBench

This repository is the limited public-code release for the CIKM 2026 paper *When Cheap Answers Are Not Delivered Answers: Contract-Aware Costing and Repair for Multilingual LLM Systems*.

- Repository: https://github.com/treerobin06/ContractCostBench
- Paper DOI: https://doi.org/10.1145/3799682.3839895

The code is released under the MIT License; see `LICENSE`.

It publishes the evaluation protocol, exact prompt templates, a small public-MGSM runner, and reference contract evaluation code. It intentionally does **not** publish historical provider outputs, human annotations, internal price ledgers, route histories, or the authors' full audit workspace.

## Scope

Included:

- visible-contract specification;
- prompt templates for the four language paths and three same-contract variants;
- public MGSM download and rerun code;
- reference correctness, truncation, language, and boundary checks;
- CPC/CPRC aggregation for newly generated JSONL output.

Excluded:

- the frozen 5,040-output audit used for the paper;
- human-label and adjudication files;
- historical API responses and routed model identifiers;
- internal analysis notebooks, reports, and intermediate tables;
- API keys or account information.

The reference verifier in this release uses Lingua for portable language identification. It implements the same visible-contract interface but is not claimed to reproduce the historical verifier's exact operating point. Closed endpoints, model routes, and prices change over time, so a rerun is a new system snapshot rather than an exact reproduction of the paper's frozen numbers.

## Quick start

Generate three prompts without making any API call:

```bash
uv run python3 scripts/run_mgsm.py \
  --model-id openai/gpt-5.4-mini \
  --language zh \
  --condition L_ENscratch_Lanswer \
  --variant tagged \
  --limit 3
```

Make live OpenRouter calls only after reviewing the prompts and estimated scope:

```bash
export OPENROUTER_API_KEY=...
uv run python3 scripts/run_mgsm.py \
  --model-id openai/gpt-5.4-mini \
  --language zh \
  --condition L_ENscratch_Lanswer \
  --variant tagged \
  --limit 3 \
  --input-price-per-million YOUR_INPUT_PRICE \
  --output-price-per-million YOUR_OUTPUT_PRICE \
  --execute
```

Evaluate a generated JSONL file:

```bash
uv run --with lingua-language-detector \
  python3 scripts/evaluate_jsonl.py runs/example.jsonl
```

When both per-million-token prices are supplied to the runner, the evaluator also reports CPC and CPRC in USD per 1,000 successful outputs. Prices are caller-supplied because provider prices can change.

## Reproducibility boundary

This repository supports rerunning the public protocol on new model outputs. It
does not claim to reproduce the paper's frozen historical provider responses,
prices, or human annotations, which are intentionally outside the public release.
