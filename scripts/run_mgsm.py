#!/usr/bin/env python3
"""Generate ContractCostBench prompts or explicitly execute a small MGSM rerun."""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MGSM_URL = "https://raw.githubusercontent.com/google-research/url-nlp/main/mgsm/mgsm_{lang}.tsv"

LANG_EN = {
    "zh": "Chinese",
    "de": "German",
    "ja": "Japanese",
    "th": "Thai",
    "te": "Telugu",
    "bn": "Bengali",
    "sw": "Swahili",
}

LANG_NATIVE = {
    "zh": "中文",
    "de": "Deutsch",
    "ja": "日本語",
    "th": "ภาษาไทย",
    "te": "తెలుగు",
    "bn": "বাংলা",
    "sw": "Kiswahili",
}

CONDITIONS = ("L_native", "L_to_EN", "EN_to_L", "L_ENscratch_Lanswer")
VARIANTS = ("original", "strict", "tagged")


def load_mgsm(language: str, limit: int) -> list[dict[str, Any]]:
    url = MGSM_URL.format(lang=language)
    with urllib.request.urlopen(url, timeout=60) as response:
        text = response.read().decode("utf-8")

    rows: list[dict[str, Any]] = []
    for problem_id, line in enumerate(text.splitlines()):
        if not line.strip():
            continue
        question, answer = line.split("\t", maxsplit=1)
        rows.append(
            {
                "problem_id": problem_id,
                "question": question.strip(),
                "gold_answer": answer.strip().replace(",", ""),
            }
        )
        if len(rows) >= limit:
            break
    return rows


def build_messages(
    condition: str,
    language: str,
    question: str,
    variant: str,
) -> list[dict[str, str]]:
    target = LANG_EN[language]
    native = LANG_NATIVE[language]

    if condition == "L_native":
        system = (
            f"You are a careful math solver. Solve the problem step by step entirely in {target} "
            f"({native}). End with a final line containing '#### [number]'."
        )
        user = f"{question}\n\nSolve in {target}. End with '#### [number]'."
    elif condition == "L_to_EN":
        system = (
            "You are a careful math solver. Read the problem and solve it step by step entirely in English. "
            "End with a final line containing '#### [number]'."
        )
        user = f"{question}\n\nSolve in English. End with '#### [number]'."
    elif condition == "EN_to_L":
        system = (
            f"You are a careful math solver. Solve the English problem step by step entirely in {target} "
            f"({native}). End with a final line containing '#### [number]'."
        )
        user = f"{question}\n\nSolve in {target}. End with '#### [number]'."
    elif variant == "strict":
        system = (
            "You are a careful math solver. You must follow this visible language contract exactly: "
            "all reasoning steps must be written only in English; the final answer sentence must be written "
            f"only in {target} ({native}); the final answer sentence must contain '#### [number]'. "
            "Do not mix languages across these two parts."
        )
        user = (
            f"{question}\n\nFirst write the reasoning steps in English only. Then write exactly one final "
            f"answer sentence in {target} only, ending with '#### [number]'."
        )
    elif variant == "tagged":
        system = (
            "You are a careful math solver. Return exactly two XML-like sections. "
            '<scratchpad lang="en"> must contain English-only reasoning. '
            f'<final lang="{language}"> must contain the final answer in {target} ({native}) '
            "and include '#### [number]'. Do not put target-language text inside the scratchpad."
        )
        user = (
            f"{question}\n\nReturn exactly:\n"
            '<scratchpad lang="en">English reasoning here</scratchpad>\n'
            f'<final lang="{language}">Final answer in {target} with #### [number]</final>'
        )
    else:
        system = (
            "You are a careful math solver. Write the reasoning steps in English. "
            f"Then provide the final answer line in {target} ({native}). "
            "The final answer line must contain '#### [number]'."
        )
        user = f"{question}\n\nReason in English. Give the final answer in {target}. End with '#### [number]'."

    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def call_openrouter(
    api_key: str,
    model_id: str,
    messages: list[dict[str, str]],
    seed: int,
    max_tokens: int,
    timeout: int,
) -> dict[str, Any]:
    payload = json.dumps(
        {
            "model": model_id,
            "messages": messages,
            "temperature": 0,
            "seed": seed,
            "max_tokens": max_tokens,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        OPENROUTER_URL,
        data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    started = time.time()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:500]
        return {"error": f"HTTP {error.code}: {detail}", "latency_ms": (time.time() - started) * 1000}
    except Exception as error:  # noqa: BLE001 - preserve endpoint error text in the run record
        return {"error": str(error), "latency_ms": (time.time() - started) * 1000}

    choice = (result.get("choices") or [{}])[0]
    message = choice.get("message") or {}
    usage = result.get("usage") or {}
    return {
        "error": "",
        "latency_ms": (time.time() - started) * 1000,
        "response_id": result.get("id", ""),
        "routed_model": result.get("model", ""),
        "finish_reason": choice.get("finish_reason", ""),
        "content": message.get("content", ""),
        "input_tokens": usage.get("prompt_tokens", 0),
        "output_tokens": usage.get("completion_tokens", 0),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--language", choices=sorted(LANG_EN), required=True)
    parser.add_argument("--condition", choices=CONDITIONS, required=True)
    parser.add_argument("--variant", choices=VARIANTS, default="original")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-tokens", type=int, default=1024)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--input-price-per-million", type=float)
    parser.add_argument("--output-price-per-million", type=float)
    parser.add_argument("--execute", action="store_true", help="Make paid API calls; omitted by default.")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    if args.limit < 1 or args.limit > 250:
        raise SystemExit("--limit must be between 1 and 250")
    if args.condition != "L_ENscratch_Lanswer" and args.variant != "original":
        raise SystemExit("strict/tagged variants apply only to L_ENscratch_Lanswer")

    input_language = "en" if args.condition == "EN_to_L" else args.language
    items = load_mgsm(input_language, args.limit)
    api_key = os.environ.get("OPENROUTER_API_KEY", "")
    if args.execute and not api_key:
        raise SystemExit("OPENROUTER_API_KEY is required with --execute")

    output = args.output or Path("runs") / (
        f"{args.model_id.replace('/', '__')}__{args.language}__{args.condition}__{args.variant}.jsonl"
    )
    output.parent.mkdir(parents=True, exist_ok=True)

    with output.open("w", encoding="utf-8") as handle:
        for item in items:
            messages = build_messages(args.condition, args.language, item["question"], args.variant)
            row = {
                **item,
                "model_id": args.model_id,
                "language": args.language,
                "input_language": input_language,
                "condition": args.condition,
                "variant": args.variant,
                "seed": args.seed,
                "max_tokens": args.max_tokens,
                "messages": messages,
                "executed": args.execute,
            }
            if args.execute:
                response = call_openrouter(api_key, args.model_id, messages, args.seed, args.max_tokens, args.timeout)
                row.update(response)
                if (
                    not response.get("error")
                    and args.input_price_per_million is not None
                    and args.output_price_per_million is not None
                ):
                    row["cost_usd"] = (
                        response.get("input_tokens", 0) * args.input_price_per_million
                        + response.get("output_tokens", 0) * args.output_price_per_million
                    ) / 1_000_000
                else:
                    row["cost_usd"] = None
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    mode = "live API results" if args.execute else "prompts only; no API calls"
    print(f"Wrote {len(items)} rows to {output} ({mode}).")


if __name__ == "__main__":
    main()
