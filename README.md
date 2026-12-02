# Synthetic Multilingual Ideas: Dataset and Results

A synthetic, multilingual dataset of improvement suggestions ("ideas") with a binary label, together with the results of the classification experiments run on it. The dataset is a shareable substitute for a private corporate dataset.

## Dataset

- **Content:** 4,000 synthetic suggestions written in Portuguese, each with a title, a description and a benefit, and a binary verdict: `1` (idea) or `0` (not an idea).
- **Languages:** the Portuguese suggestions were translated with GPT-5.4 into 13 languages, giving 14 languages in total: pt, en, es, fr, de, it, nl, el, ru, tr, ar, zh, ja, ko.
- **Splits:** 5-fold cross-validation. Each fold holds out 800 ideas for testing.
- **Format:** each file is a JSON list of records of the form `{"id", "messages": [user, assistant], "lang"}`. The user message carries the suggestion fields; the assistant message carries the verdict.

| Folder | Description |
|---|---|
| `dataset/pt/v3-synthetic-ideas` | Published Portuguese dataset. Per fold: train 2,400 / val 800 / test 800 (disjoint). Keys in Portuguese (`Titulo`, `Descricao`, `Beneficio`, `Classificacao`). `*-bin.json` files use `1`/`0` instead of `SIM`/`NAO`. |
| `dataset/pt/v3-synthetic-ideas-cv-en` | Portuguese data used by the PT-only models. Per fold: train 3,200 (published train + val) / val 800 / test 800 (identical to the published test). Keys in English (`Title`, `Description`, `Benefit`, `Classification`). |
| `dataset/multilingual/gpt-5.4-v3-synthetic-ideas-cv-14langs` | Data used by the multilingual models. Per fold: train 44,800 / val 11,200 / test 11,200, that is 3,200 / 800 / 800 ideas in each of the 14 languages, with the same ideas across languages. Includes Portuguese. Keys in English. |
| `prompts/` |   Judge rubric, translation prompts and classification instructions. |

## Experiments

Four model families were evaluated:

- **SmolLM3** and **Qwen3.5-4B**: fine-tuned generative classifiers.
- **mmBERT**: fine-tuned encoder classifier.
- **RAG (bge-m3)**: training-free baseline (BM25, dense and hybrid retrieval).

## Prompts

The prompts used in the experiments (LLM-judge rubric, translation prompts and zero-shot classification instructions) are in [`prompts/`](prompts/), with a short description of each. The fine-tuned models on this dataset used no instruction prompt.

Training regimes:

- **PT-only:** trained on Portuguese only (SmolLM3 for 2, 5 and 10 epochs, and 2 epochs with knowledge distillation from the base model; mmBERT for 2 and 14 epochs), then evaluated zero-shot on the other languages.
- **Multilingual full:** every idea is seen in all 14 languages (14x the Portuguese training data).
- **Circular permutation / circular split:** every idea is seen in a rotating subset of languages instead of all 14 (4.25x and 2x the Portuguese training data, respectively).

Two test settings are used, both on the same 800 held-out ideas per fold:

- **PT test:** Portuguese only. For multilingual models, this is the `pt` slice of their 14-language test.
- **14-lang test:** the 800 ideas in all 14 languages (11,200 examples per fold).

Reported values are accuracy as mean ± standard deviation over the five folds. *JSON errors* is the share of outputs from which no verdict could be parsed.

## Results

![Overall accuracy](tables/overall_accuracy.png)

![Accuracy by language](figures/heatmap_accuracy_by_language.png)

## Repository structure

```
dataset/   Dataset files (see above)
tables/    Overall accuracy and accuracy by language (PNG and CSV)
figures/   Boxplots per model family and test setting, per-language bar charts, heatmap
data/      per_fold_accuracy.csv: accuracy of every condition, test setting and fold
prompts/   Judge rubric, translation prompts and classification instructions
```
