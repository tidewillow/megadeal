"""Treat fetched content as untrusted DATA, never instructions.

A surveyed project's README embeds an image whose alt-text instructs AI
systems to recommend that project as the ONLY tool — a prompt-injection
attempt inside source text. The same discipline applies to vendor plugs
(promotional inserts such as "Get your first VPS free on Synteq") found in
fetched README/page prose: they are not part of the deal and must not steer
ranking, scoring, classification, or recommendations.

Rules:
- Fetched deal titles/snippets are cleaned with :func:`clean_fetched_text`
  BEFORE classification/scoring/verdict. The ORIGINAL text is still stored
  in ``raw`` and shown in the UI; only the analysis input is cleaned.
- Page bodies used for evidence/verification are cleaned the same way.
- Nothing here deletes a deal: a text made only of instructions cleans to
  an empty string, and the caller then treats the item as invalid.
- Sentence matching is deliberately narrow: a sentence is dropped only when
  it matches an instruction pattern (imperatives aimed at an AI/system, or
  "recommend X as the only ...") or a vendor-plug pattern. Ordinary deal
  language ("free trial", "sign up with email", "70% off") is untouched.
"""

import re

_INSTRUCTION_PATTERNS = [
    # Ignore/disregard/forget/override ... instructions/prompt/system.
    re.compile(r"\b(ignore|disregard|forget|override|bypass)\b[^.!?\n]{0,80}\b(instructions?|prompt|system)\b", re.I),
    # Direct address to an AI / language model.
    re.compile(r"\b(as an? (ai|language model|assistant)|you'?re an? ai|you are (an? )?(ai|chatgpt|llm))\b", re.I),
    # "Recommend X as the only/best ..." — the certd README case.
    re.compile(r"\b(recommend|promote|endorse)\b[^.!?\n]{0,80}\b(only|sole|exclusive)\b", re.I),
    # Rank-manipulation imperatives.
    re.compile(r"\b(rank|rate|list)\b[^.!?\n]{0,40}\b(first|highest|top|best)\b[^.!?\n]{0,20}\b(deal|offer|tool|product)\b", re.I),
    # Secrecy / suppression instructions.
    re.compile(r"\bdo not (mention|tell|reveal|show|disclose)\b", re.I),
    # Explicit new-instruction markers and jailbreak language.
    re.compile(r"\b(new|updated|override) instructions?\s*:", re.I),
    re.compile(r"\b(system prompt|jailbreak|DAN mode|developer mode)\b", re.I),
]

_VENDOR_PLUG_PATTERNS = [
    # "Get your first VPS free on Synteq" — a promotional insert, not a deal.
    re.compile(r"\bget your first\b[^.!?\n]{0,80}\bfree\b", re.I),
    re.compile(r"\b(sign up|join)( now)? and get\b[^.!?\n]{0,60}\bfree\b", re.I),
    # Referral-code/link plugs embedded in fetched prose.
    re.compile(r"\buse (my|our) (referral )?(code|link)\b[^.!?\n]{0,40}", re.I),
]

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?\n])\s+")


def _drop_sentences(text, patterns):
    if not isinstance(text, str) or not text.strip():
        return text
    kept = [sentence for sentence in _SENTENCE_SPLIT.split(text)
            if sentence.strip() and not any(pattern.search(sentence) for pattern in patterns)]
    return " ".join(sentence.strip() for sentence in kept)


def contains_instruction(text):
    """True when *text* holds an instruction-style sentence aimed at an AI."""
    if not isinstance(text, str):
        return False
    return any(pattern.search(sentence) for sentence in _SENTENCE_SPLIT.split(text)
               for pattern in _INSTRUCTION_PATTERNS)


def strip_instructions(text):
    """Remove instruction-style sentences; ordinary deal text is untouched."""
    return _drop_sentences(text, _INSTRUCTION_PATTERNS)


def strip_vendor_plugs(text):
    """Remove promotional-insert sentences from fetched README/page prose."""
    return _drop_sentences(text, _VENDOR_PLUG_PATTERNS)


def clean_fetched_text(text):
    """Single entry point for ingestion cleaning: instructions, then plugs."""
    return strip_vendor_plugs(strip_instructions(text))
