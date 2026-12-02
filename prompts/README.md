# Prompts

Prompts used in the experiments, reproduced verbatim in their original language (Portuguese; the translation prompts also contain Japanese and Korean notes). The only change is that the company name in the classification prompts was replaced by `[COMPANY]`.

| File | Purpose |
|---|---|
| `judge/rubric.yaml` | Rubric of the LLM judge: criteria, scales and weights. Single source of truth for the judge. |
| `judge/judge_template.md` | Judge prompt. `<<CRITERIOS>>` and `<<ESQUEMA>>` are filled from `rubric.yaml`; the other `<<...>>` fields are filled with the idea, the class, the target language, the Portuguese reference justification and the generated justification. |
| `translation/translation_prompts.py` | Translation prompts: `generic`, `improved` and `generic-batch`. |
| `classification/prompt_binary_no_example.md` | Zero-shot instruction; the answer is `{"Classification": "1"}` or `{"Classification": "0"}`. |
| `classification/prompt_justified_no_example.md` | Zero-shot instruction; the answer is a verdict (`SIM`/`NAO`) and a short justification. |

## Judge rubric

The judge compares a justification generated in a target language with the original Portuguese justification. Two gates zero the item when they fail, four quality criteria add to the score and two penalties subtract from it. Binary criteria score 0 or 1; Likert criteria score 1 to 5 and are normalised to [0, 1].

| Id | Type | Criterion | Scale | Weight |
|---|---|---|---|---|
| F01 | Gate | Justification is consistent with the verdict | binary | |
| F02 | Gate | Justification is intelligible and written in the idea's language | binary | |
| N01 | Quality | Separates a proposal from a problem report | binary | 0.25 |
| N02 | Quality | States the impact or purpose | binary | 0.20 |
| N03 | Quality | Semantically equivalent to the reference | Likert 1-5 | 0.40 |
| N04 | Quality | Clear and free of hedging | binary | 0.15 |
| P01 | Penalty | Hallucinated content | binary | -0.40 |
| P02 | Penalty | Translation drift from the reference | Likert 1-5 | -0.30 |

## Notes

- **Fine-tuned models:** SmolLM3, Qwen3.5-4B and mmBERT were trained and evaluated on the synthetic dataset without any instruction prompt. The input is only the `Title`, `Description` and `Benefit` fields, and the model learns the task by fine-tuning.
- **Classification prompts:** these instruct API models and were used for the baselines on the private dataset. They were not run on this synthetic dataset.
- **Translation prompts:** the 14-language synthetic corpus was translated with GPT-5.4 using `generic`. `improved` is a refined prompt that was applied to the Japanese and Korean translations of the private dataset and is not used for this corpus. `generic-batch` is the same instruction applied to several numbered items per call.
