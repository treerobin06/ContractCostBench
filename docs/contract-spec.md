# Visible Contract Specification

A visible contract describes the externally observable object expected from a model call:

```text
VisibleContract = {
  input_language,
  visible_reasoning_language | none,
  final_answer_language,
  output_boundary,
  accepted_final_type
}
```

An output is reliable-correct when it is factually correct, non-truncated, and compliant with its visible contract.

The MGSM runner exposes four conditions:

- `L_native`: target-language question, target-language solution and final answer.
- `L_to_EN`: target-language question, English solution and final answer.
- `EN_to_L`: English question, target-language solution and final answer.
- `L_ENscratch_Lanswer`: target-language question, English visible scratchpad, target-language final answer.

For numeric tasks, a bare numeral such as `#### 18` is language-neutral and is accepted as a final answer. If the final span contains natural-language answer prose, that prose must use the requested final-answer language.

Contracts should represent downstream requirements rather than aesthetic preferences. When multiple interpretations are reasonable, evaluate and report each interpretation separately.

