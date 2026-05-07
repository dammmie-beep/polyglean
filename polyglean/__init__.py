"""
polyglean
---------
A universal text cleaning and dataset preparation library for any language or script.

Supports Latin, Arabic, Devanagari, CJK, and any Unicode script.
Handles Excel, CSV, Parquet, JSON, and plain-text source files.
Designed for TTS voice data pipelines but useful for any NLP corpus work.

Quick start
-----------
    import polyglean

    # Define your language config
    config = {
        "base_dir":       "/path/to/data/",
        "output_dir":     "/path/to/output/",
        "source_config":  [("corpus.xlsx", "sentence", "source_name")],
        "separate_files": [],
        "extra_cleaners": [],
        "word_count_min": 5,
        "word_count_max": 20,
        "output_tts":     "tts_ready.xlsx",
        "output_other":   "other.xlsx",
    }

    # Run the full pipeline
    polyglean.run_language("my_language", config)

    # Or register it for CLI use
    polyglean.LANGUAGES["my_language"] = config

Public API
----------
- LANGUAGES          : language config registry (populate before using the CLI)
- BASE_CLEANERS      : default cleaning pipeline (list of str->str functions)
- apply_cleaners     : apply a list of cleaners to a single string
- load_sources       : load and merge multiple source files into one DataFrame
- clean_data         : apply cleaners, drop noise rows, deduplicate, add word_count
- split_and_save     : split a DataFrame by word-count window and save as Excel
- run_language       : full pipeline for one language config
- split_other_sentences : split long sentences into TTS-ready chunks
- remove_urls        : optional cleaner for web-scraped data (not in BASE_CLEANERS)
"""

from polyglean.cleaners import (
    BASE_CLEANERS,
    apply_cleaners,
    normalize_unicode,
    remove_control_chars,
    remove_newlines,
    remove_bracket_content,
    remove_digits,
    remove_urls,
    collapse_whitespace,
    is_all_caps,
    word_count,
)
from polyglean.loaders import load_sources
from polyglean.pipeline import (
    clean_data,
    split_and_save,
    copy_separate_files,
    run_language,
    split_other_sentences,
)
from polyglean.languages import LANGUAGES

__version__ = "0.1.0"
__author__  = "Rasheedat Sikiru"
__all__ = [
    "LANGUAGES",
    "BASE_CLEANERS",
    "apply_cleaners",
    "normalize_unicode",
    "remove_control_chars",
    "remove_newlines",
    "remove_bracket_content",
    "remove_digits",
    "remove_urls",
    "collapse_whitespace",
    "is_all_caps",
    "word_count",
    "load_sources",
    "clean_data",
    "split_and_save",
    "copy_separate_files",
    "run_language",
    "split_other_sentences",
]
