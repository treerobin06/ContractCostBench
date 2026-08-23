#!/usr/bin/env python3
"""Evaluate newly generated ContractCostBench JSONL output."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

try:
    from lingua import Language, LanguageDetectorBuilder
except ImportError as error:
    raise SystemExit(
        "Install the portable language detector with: "
        "uv run --with lingua-language-detector python3 scripts/evaluate_jsonl.py ..."
    ) from error


LANGUAGE = {
    "en": Language.ENGLISH,
    "zh": Language.CHINESE,
    "de": Language.GERMAN,
    "ja": Language.JAPANESE,
    "th": Language.THAI,
    "te": Language.TELUGU,
    "bn": Language.BENGALI,
    "sw": Language.SWAHILI,
}

DETECTOR = LanguageDetectorBuilder.from_languages(*LANGUAGE.values()).build()
NUMBER_PATTERN = re.compile(r"####\s*([-+]?\d[\d,]*(?:\.\d+)?)")


def extract_number(text: str) -> str:
    matches = NUMBER_PATTERN.findall(text)
    if matches:
        return matches[-1].replace(",", "")
    numbers = re.findall(r"[-+]?\d[\d,]*(?:\.\d+)?", text)
    return numbers[-1].replace(",", "") if numbers else ""


def numerically_equal(left: str, right: str) -> bool:
    try:
        return abs(float(left) - float(right)) < 1e-9
    except (TypeError, ValueError):
        return left.strip() == right.strip()


def tagged_section(text: str, tag: str) -> str:
    match = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", text, flags=re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else ""


def split_visible_output(text: str, condition: str, variant: str) -> tuple[str, str, bool]:
    if condition != "L_ENscratch_Lanswer":
        return "", text.strip(), True

    tagged_scratchpad = tagged_section(text, "scratchpad")
    tagged_final = tagged_section(text, "final")
    if variant == "tagged":
        return tagged_scratchpad, tagged_final, bool(tagged_scratchpad and tagged_final)
    if tagged_scratchpad or tagged_final:
        return tagged_scratchpad, tagged_final, bool(tagged_scratchpad and tagged_final)

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    marker_index = next((i for i in range(len(lines) - 1, -1, -1) if "####" in lines[i]), None)
    if marker_index is None:
        return text.strip(), "", False
    return "\n".join(lines[:marker_index]), "\n".join(lines[marker_index:]), True


def detect_language(text: str) -> Any:
    if sum(character.isalpha() for character in text) < 2:
        return None
    return DETECTOR.detect_language_of(text)


def language_matches(text: str, expected: Any, allow_numeral_only: bool) -> tuple[bool, str]:
    detected = detect_language(text)
    if detected is None:
        return allow_numeral_only, "none"
    return detected == expected, str(detected)


def evaluate_row(row: dict[str, Any]) -> dict[str, Any]:
    content = str(row.get("content") or "")
    condition = str(row.get("condition") or "")
    variant = str(row.get("variant") or "original")
    language = str(row.get("language") or "")
    scratchpad, final, boundary_ok = split_visible_output(content, condition, variant)

    predicted = extract_number(final or content)
    correct = numerically_equal(predicted, str(row.get("gold_answer") or ""))
    truncated = str(row.get("finish_reason") or "").lower() in {"length", "max_tokens"}

    if condition == "L_to_EN":
        final_ok, final_detected = language_matches(final, LANGUAGE["en"], allow_numeral_only=False)
        scratch_ok, scratch_detected = True, "not_applicable"
    elif condition in {"L_native", "EN_to_L"}:
        final_ok, final_detected = language_matches(final, LANGUAGE[language], allow_numeral_only=True)
        scratch_ok, scratch_detected = True, "not_applicable"
    else:
        final_ok, final_detected = language_matches(final, LANGUAGE[language], allow_numeral_only=True)
        scratch_ok, scratch_detected = language_matches(scratchpad, LANGUAGE["en"], allow_numeral_only=False)

    compliant = bool(boundary_ok and final_ok and scratch_ok)
    reliable_correct = bool(correct and compliant and not truncated)
    return {
        **row,
        "predicted_answer": predicted,
        "correct": correct,
        "truncated": truncated,
        "boundary_ok": boundary_ok,
        "final_language": final_detected,
        "scratchpad_language": scratch_detected,
        "contract_compliant": compliant,
        "reliable_correct": reliable_correct,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    rows = [json.loads(line) for line in args.input.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise SystemExit("input JSONL is empty")
    if any(not row.get("executed") for row in rows):
        raise SystemExit("input contains prompt-only rows; run with --execute before evaluation")

    evaluated = [evaluate_row(row) for row in rows]
    output = args.output or args.input.with_name(f"{args.input.stem}.evaluated.jsonl")
    with output.open("w", encoding="utf-8") as handle:
        for row in evaluated:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    total = len(evaluated)
    correct = sum(row["correct"] for row in evaluated)
    compliant = sum(row["contract_compliant"] for row in evaluated)
    reliable = sum(row["reliable_correct"] for row in evaluated)
    costs = [row.get("cost_usd") for row in evaluated]
    total_cost = sum(float(cost) for cost in costs) if all(cost is not None for cost in costs) else None
    cpc = total_cost * 1000 / correct if total_cost is not None and correct else None
    cprc = total_cost * 1000 / reliable if total_cost is not None and reliable else None
    print(json.dumps({
        "rows": total,
        "accuracy": correct / total,
        "contract_compliance": compliant / total,
        "reliable_correct_rate": reliable / total,
        "cpc_usd_per_1000_correct": cpc,
        "cprc_usd_per_1000_reliable_correct": cprc,
        "output": str(output),
    }, indent=2))


if __name__ == "__main__":
    main()
