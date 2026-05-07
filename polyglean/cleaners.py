"""
polyglean.cleaners
------------------
Universal text cleaning functions for any language or script.

All functions share the same signature: (str) -> str, so they can be
composed freely in a list and passed to apply_cleaners().

BASE_CLEANERS is the default pipeline applied to every language.
Add language-specific functions to a config's "extra_cleaners" list.

Opting out of remove_digits
----------------------------
remove_digits is included by default because TTS pipelines require text, not
numerals. For general NLP tasks where digits should be preserved, exclude it:

    from polyglean.cleaners import BASE_CLEANERS, remove_digits
    CUSTOM_CLEANERS = [fn for fn in BASE_CLEANERS if fn is not remove_digits]

Then pass CUSTOM_CLEANERS to clean_data() instead of the default.
"""

import re
import unicodedata


# ── Core cleaners ─────────────────────────────────────────────────────────────

def normalize_unicode(text: str) -> str:
    """NFC-normalize: compose diacritics into precomposed codepoints.

    Prevents false duplicates where visually identical strings differ in
    codepoint representation (e.g. Yoruba ẹ́ stored as two vs one codepoint).
    Safe and no-op for scripts without diacritics.
    """
    return unicodedata.normalize("NFC", text)


def remove_control_chars(text: str) -> str:
    """Strip non-printable control characters while preserving whitespace."""
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cc" or ch in " \t\n\r")


def remove_newlines(text: str) -> str:
    """Replace embedded newlines and carriage returns with a space."""
    return text.replace("\n", " ").replace("\r", " ")


def remove_bracket_content(text: str) -> str:
    """Remove square-bracket annotations: [210], [footnote], [sic], etc."""
    return re.sub(r"\[.*?\]", "", text)


def remove_digits(text: str) -> str:
    """Remove all Unicode digit characters (ASCII 0–9 and script-specific digits).

    Covers Arabic-Indic (٠١٢٣), Devanagari (०१२३), and others via Python 3's
    Unicode-aware \\d. TTS-specific: remove from BASE_CLEANERS for general NLP.
    """
    return re.sub(r"\d+", "", text)


def remove_urls(text: str) -> str:
    """Remove HTTP/HTTPS URLs.

    Not in BASE_CLEANERS by default. Add to extra_cleaners for web-scraped data.
    """
    return re.sub(r"https?://\S+", "", text)


def collapse_whitespace(text: str) -> str:
    """Collapse multiple whitespace characters into one and strip ends."""
    return re.sub(r"\s{2,}", " ", text).strip()


# ── Filters ───────────────────────────────────────────────────────────────────

def is_all_caps(text: str) -> bool:
    """Return True if all cased letters in text are uppercase.

    Uses unicodedata.category — works correctly for any Unicode script, not
    just Latin. Scripts without case distinction (Arabic, CJK, etc.) are never
    flagged, only strings where every cased letter is uppercase.

    Returns True:  "BBC NEWS", "HAUSA TV"
    Returns False: "BBC News", "Yorùbá", "مرحبا" (no cased letters → False)
    """
    cased = [ch for ch in text if unicodedata.category(ch) in ("Lu", "Ll", "Lt")]
    return len(cased) > 0 and all(unicodedata.category(ch) == "Lu" for ch in cased)


# ── Utilities ──────────────────────────────────────────────────────────────────

def word_count(text: str) -> int:
    """Count whitespace-separated tokens.

    Works for all space-delimited scripts (Latin, Arabic, Devanagari, etc.).
    For non-segmented scripts (Chinese, Japanese, Thai), substitute a
    character-count metric or a language-specific tokenizer (e.g. jieba).
    """
    return len(text.split()) if text else 0


def apply_cleaners(text, cleaners: list) -> str:
    """Apply a sequence of (str -> str) cleaner functions to text.

    Non-string input is coerced to an empty string so the pipeline never
    raises TypeError on NaN or None values from a DataFrame.
    """
    if not isinstance(text, str):
        return ""
    for fn in cleaners:
        text = fn(text)
    return text


# ── Default pipeline ──────────────────────────────────────────────────────────

BASE_CLEANERS = [
    normalize_unicode,      # must run first — ensures consistent codepoints
    remove_control_chars,   # strip non-printable chars before any regex work
    remove_newlines,        # flatten multi-line text to a single line
    remove_bracket_content, # remove citation / footnote markers
    remove_digits,          # TTS: remove numerals (see module docstring to opt out)
    collapse_whitespace,    # final pass — normalize spacing
]
