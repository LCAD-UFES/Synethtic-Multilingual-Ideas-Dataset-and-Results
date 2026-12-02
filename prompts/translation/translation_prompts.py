"""Prompt registry for the dataset translation pipeline.

A translation run is defined by two independent axes:

  * WHICH MODEL translates  -> `--provider` / `--deployment` (any LiteLLM model)
  * WHICH PROMPT is used    -> `--prompt` (a name registered here)

Keeping them separate is what makes the pipeline plug & play: swapping the
translator model must not silently change the prompt, and vice-versa. Both axes
are recorded in the cache key (see `translation_utils.get_cache_path`) so two
runs that differ on either axis never contaminate each other's cache.

Registered prompts
------------------
generic   The original "professional translator" prompt used for the gpt-5.4
          corpus (train/val/test, 13 languages). Kept byte-identical to the
          historical wording so existing caches stay valid.
improved  The eval-driven prompt derived from the rubric judge findings
          (declarative register, anti-calque, brevity). Originally hardcoded in
          scripts/retranslate_improved.py for ja/ko; generalized here.
"""

from __future__ import annotations

from dataclasses import dataclass

# English endonyms — LANG_CONFIG["name"] is Portuguese, which reads awkwardly
# inside an English instruction.
EN_NAME: dict[str, str] = {
    "en": "English", "es": "Spanish", "fr": "French", "de": "German",
    "it": "Italian", "nl": "Dutch", "tr": "Turkish", "ar": "Arabic",
    "ru": "Russian", "zh": "Chinese", "ja": "Japanese", "ko": "Korean",
    "el": "Greek", "pt": "Portuguese",
}


@dataclass(frozen=True)
class PromptSpec:
    """Builds the (system, user) message pair for one text."""

    name: str

    def system(self, lang: str, lang_name: str) -> str:  # pragma: no cover - interface
        raise NotImplementedError

    def user(self, lang_name: str, text: str, *, is_rt: bool) -> str:  # pragma: no cover
        raise NotImplementedError

    def build(self, lang: str, lang_name: str, text: str, *, is_rt: bool) -> list[dict]:
        return [
            {"role": "system", "content": self.system(lang, lang_name)},
            {"role": "user", "content": self.user(lang_name, text, is_rt=is_rt)},
        ]


# ─── generic ────────────────────────────────────────────────────────────────────

_GENERIC_SYSTEM = (
    "You are a professional translator. Output only the translated text, nothing else."
)
_GENERIC_FWD_USER = "Translate from Portuguese to {lang_name}:\n\n{text}"
_GENERIC_RT_USER = "Translate from {lang_name} to Portuguese:\n\n{text}"


@dataclass(frozen=True)
class _GenericPrompt(PromptSpec):
    name: str = "generic"

    def system(self, lang: str, lang_name: str) -> str:
        return _GENERIC_SYSTEM

    def user(self, lang_name: str, text: str, *, is_rt: bool) -> str:
        template = _GENERIC_RT_USER if is_rt else _GENERIC_FWD_USER
        return template.format(lang_name=lang_name, text=text)


# ─── improved ───────────────────────────────────────────────────────────────────

_IMPROVED_SYSTEM = """You are an expert, native-level {lang_name} translator. The texts come from a \
workplace continuous-improvement program: short employee suggestions (a title, a \
description, an expected benefit) and the evaluator's justification for accepting \
or rejecting each suggestion.

Translate the Portuguese text into {lang_name} the way a native professional would \
naturally write it. Follow these rules strictly:

1. FAITHFUL: preserve the exact meaning and every specific reason. Do not add, \
omit, soften, generalize, or embellish anything.
2. NATURAL: use idiomatic {lang_name} grammar, word order, particles and phrasing. \
Never produce a word-for-word calque of the Portuguese.
3. SAME REGISTER & LENGTH: these texts are short and direct — keep them short and \
direct. Do not expand into elaborate prose.
4. DECLARATIVE: when the text explains WHY a suggestion was accepted or rejected, \
render it as a plain declarative statement of fact. NEVER turn it into an \
imperative, a request, an instruction, a question, or a restatement of the prompt.
5. CLEAN OUTPUT: output ONLY the translated text — no quotation marks, no labels, \
no preamble, no explanation, no notes.

{lang_addendum}"""

_IMPROVED_ADDENDA: dict[str, str] = {
    "ja": (
        "日本語の注意点:\n"
        "- 判断理由は「〜である」「〜にすぎない」「〜していない」などの平叙・断定体で訳す。"
        "「〜してください」のような命令形・依頼形・疑問形には絶対にしない。\n"
        "- 自然な助詞と語順を用い、ポルトガル語の直訳調(不自然な語順・逐語訳)を避ける。\n"
        "- 原文と同じく簡潔に。前置きや余計な説明を加えない。訳文のみを出力する。"
    ),
    "ko": (
        "한국어 주의사항:\n"
        "- 판단 근거는 '~이다', '~에 불과하다', '~하지 않는다' 등 평서문(서술형)으로 번역한다. "
        "'~하세요'와 같은 명령형·요청형·의문형으로 번역하지 않는다.\n"
        "- 자연스러운 조사와 어순을 사용하고, 포르투갈어 직역투(어색한 어순·축자역)를 피한다.\n"
        "- 원문과 같이 간결하게. 불필요한 도입구나 설명을 덧붙이지 않고 번역문만 출력한다."
    ),
    "_default": (
        "Notes: keep justifications strictly declarative (never imperative or a "
        "question); use fully idiomatic native syntax; stay concise; output only "
        "the translation."
    ),
}

_IMPROVED_FWD_USER = "Translate this Portuguese text:\n\n{text}"
_IMPROVED_RT_USER = "Translate this {lang_name} text into Portuguese:\n\n{text}"


@dataclass(frozen=True)
class _ImprovedPrompt(PromptSpec):
    name: str = "improved"

    def system(self, lang: str, lang_name: str) -> str:
        return _IMPROVED_SYSTEM.format(
            lang_name=EN_NAME.get(lang, lang_name),
            lang_addendum=_IMPROVED_ADDENDA.get(lang, _IMPROVED_ADDENDA["_default"]),
        )

    def user(self, lang_name: str, text: str, *, is_rt: bool) -> str:
        template = _IMPROVED_RT_USER if is_rt else _IMPROVED_FWD_USER
        return template.format(lang_name=lang_name, text=text)


# ─── generic-batch ──────────────────────────────────────────────────────────────
# Um texto por chamada esbarra na cota da API, que conta REQUISIÇÕES, não tokens
# (AI Studio: 10k/dia/modelo contra as 197k chamadas de uma corrida completa).
# Agrupar N textos numa chamada divide as requisições por N e ainda amortiza o
# system prompt — que, com textos de ~22 tokens, custava metade da entrada.
#
# O risco é o modelo fundir, pular ou reordenar itens. Por isso a saída é um
# array JSON com o número do item junto da tradução: quem consome valida a
# numeração e só aceita o lote se ele voltar completo (ver _translate_api).

_BATCH_SYSTEM = """You are a professional translator. Translate each numbered item \
from {src_name} into {dst_name}.

Return ONLY a JSON array of objects, each with:
  "n" — the item's number, exactly as given
  "t" — that item's translation, and nothing else

Rules:
1. Translate EVERY item. Never merge, split, reorder, skip or add items.
2. Keep each translation independent: items are unrelated to each other, so \
never let one item's wording influence another's.
3. Output only the translated text in "t" — no numbering, labels, quotation \
marks, notes or explanations."""

BATCH_RESPONSE_SCHEMA: dict = {
    "type": "json_schema",
    "json_schema": {
        "name": "translations",
        "schema": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"n": {"type": "integer"}, "t": {"type": "string"}},
                "required": ["n", "t"],
            },
        },
    },
}


@dataclass(frozen=True)
class _GenericBatchPrompt(PromptSpec):
    """Same instruction as `generic`, but N numbered items per call."""

    name: str = "generic-batch"

    def _names(self, lang: str, lang_name: str, is_rt: bool) -> tuple[str, str]:
        target = EN_NAME.get(lang, lang_name)
        return (target, "Portuguese") if is_rt else ("Portuguese", target)

    def system(self, lang: str, lang_name: str, is_rt: bool = False) -> str:
        src, dst = self._names(lang, lang_name, is_rt)
        return _BATCH_SYSTEM.format(src_name=src, dst_name=dst)

    def user(self, lang_name: str, text: str, *, is_rt: bool) -> str:
        return self.user_batch([text])

    def user_batch(self, texts: list[str]) -> str:
        return "\n".join(f"{i}. {t}" for i, t in enumerate(texts, 1))

    def build(self, lang: str, lang_name: str, text: str, *, is_rt: bool) -> list[dict]:
        return self.build_batch(lang, lang_name, [text], is_rt=is_rt)

    def build_batch(
        self, lang: str, lang_name: str, texts: list[str], *, is_rt: bool
    ) -> list[dict]:
        return [
            {"role": "system", "content": self.system(lang, lang_name, is_rt)},
            {"role": "user", "content": self.user_batch(texts)},
        ]


PROMPTS: dict[str, PromptSpec] = {
    "generic": _GenericPrompt(),
    "improved": _ImprovedPrompt(),
    "generic-batch": _GenericBatchPrompt(),
}

# Prompts que enviam vários textos por chamada e devolvem JSON estruturado.
BATCH_PROMPTS = frozenset({"generic-batch"})


def is_batch(name: str) -> bool:
    return name in BATCH_PROMPTS

DEFAULT_PROMPT = "generic"


def get_prompt(name: str) -> PromptSpec:
    try:
        return PROMPTS[name]
    except KeyError:
        raise SystemExit(
            f"Prompt desconhecido: {name!r}. Disponíveis: {', '.join(sorted(PROMPTS))}"
        ) from None
