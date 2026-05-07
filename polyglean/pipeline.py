"""
polyglean.pipeline
------------------
Core pipeline: clean, split, save, and sentence-chunk.

Typical usage
-------------
    import polyglean

    config = {
        "base_dir":       "/data/yoruba/",
        "output_dir":     "/data/output/",
        "source_config":  [("bbc.xlsx", "sentence", "bbc")],
        "separate_files": [],
        "extra_cleaners": [],
        "word_count_min": 5,
        "word_count_max": 20,
        "output_tts":     "yoruba_tts.xlsx",
        "output_other":   "yoruba_other.xlsx",
    }

    polyglean.run_language("yoruba", config)

Or step by step:
    from polyglean.loaders import load_sources
    from polyglean.pipeline import clean_data, split_and_save

    df = load_sources(config["base_dir"], config["source_config"])
    df = clean_data(df, config.get("extra_cleaners", []))
    split_and_save(df, config)
"""

import re
import shutil
import logging
from pathlib import Path

import pandas as pd

from polyglean.cleaners import BASE_CLEANERS, apply_cleaners, is_all_caps, word_count
from polyglean.loaders import load_sources

log = logging.getLogger(__name__)


# ── Main pipeline ─────────────────────────────────────────────────────────────

def clean_data(df: pd.DataFrame, extra_cleaners: list) -> pd.DataFrame:
    """Apply cleaners, remove noise rows, deduplicate, and add word_count.

    Steps applied in order:
      1. Run BASE_CLEANERS + extra_cleaners on every sentence.
      2. Drop rows where all cased letters are uppercase (headers, acronym rows).
      3. Drop empty sentences.
      4. Deduplicate on sentence text (keeps first occurrence to preserve source).
      5. Add a word_count column.

    Args:
        df:             DataFrame with at least a "sentence" column.
        extra_cleaners: Language-specific (str -> str) functions appended after
                        BASE_CLEANERS.

    Returns:
        Cleaned DataFrame with columns ["sentence", "source", "word_count"].
    """
    all_cleaners = BASE_CLEANERS + extra_cleaners

    df = df.copy()
    df["sentence"] = df["sentence"].apply(lambda t: apply_cleaners(t, all_cleaners))

    df = df[~df["sentence"].apply(is_all_caps)].reset_index(drop=True)
    df = df[df["sentence"].str.strip().str.len() > 0].reset_index(drop=True)
    df = df.drop_duplicates(subset="sentence", keep="first").reset_index(drop=True)
    df["word_count"] = df["sentence"].apply(word_count)

    return df


def split_and_save(df: pd.DataFrame, config: dict) -> None:
    """Split df by word-count range and save two Excel files.

    Sentences within [word_count_min, word_count_max] go to output_tts.
    All others go to output_other (for further chunking via split_other_sentences).

    Args:
        df:     Cleaned DataFrame (must have "word_count" column).
        config: Language config dict — see polyglean.languages for format.
    """
    wmin    = config["word_count_min"]
    wmax    = config["word_count_max"]
    out_dir = Path(config["output_dir"])

    mask     = (df["word_count"] >= wmin) & (df["word_count"] <= wmax)
    tts_df   = df[mask].reset_index(drop=True)
    other_df = df[~mask].reset_index(drop=True)

    tts_df.to_excel(out_dir / config["output_tts"], index=False)
    other_df.to_excel(out_dir / config["output_other"], index=False)

    log.info("  Saved %6d rows → %s", len(tts_df), config["output_tts"])
    log.info("  Saved %6d rows → %s", len(other_df), config["output_other"])


def copy_separate_files(base_dir: str, output_dir: str, separate_files: list) -> None:
    """Copy standalone files to output_dir unchanged.

    Args:
        base_dir:       Root directory containing the source files.
        output_dir:     Destination directory.
        separate_files: List of (relative_src_path, output_filename) tuples.
    """
    for rel_path, out_name in separate_files:
        src = Path(base_dir) / rel_path
        dst = Path(output_dir) / out_name
        if src.resolve() != dst.resolve():
            shutil.copy2(src, dst)
            log.info("  Copied (separate) → %s", out_name)
        else:
            log.info("  Kept in place     → %s", out_name)


def run_language(lang: str, config: dict) -> None:
    """Run the full cleaning pipeline for one language.

    Steps:
      1. Load all source files defined in config["source_config"].
      2. Clean, deduplicate, and add word counts.
      3. Split into TTS-ready and other, save both as Excel.
      4. Copy any standalone files listed in config["separate_files"].

    Args:
        lang:   Language name (used for display only).
        config: Language config dict — see polyglean.languages for full format.
    """
    log.info("\n%s", "=" * 60)
    log.info("  Language: %s", lang.upper())
    log.info("%s", "=" * 60)

    log.info("\n[1/4] Loading sources...")
    df = load_sources(config["base_dir"], config["source_config"])
    log.info("  Total rows loaded: %d", len(df))

    log.info("\n[2/4] Cleaning...")
    df = clean_data(df, config.get("extra_cleaners", []))
    log.info("  Rows after clean + dedup: %d", len(df))
    log.info("  Word count range: %d–%d", df["word_count"].min(), df["word_count"].max())
    wmin, wmax = config["word_count_min"], config["word_count_max"]
    in_range = ((df["word_count"] >= wmin) & (df["word_count"] <= wmax)).sum()
    log.info("  In %d–%d word range: %d", wmin, wmax, in_range)
    log.info("\n  Source breakdown:\n%s", df["source"].value_counts().to_string())

    log.info("\n[3/4] Saving merged files...")
    split_and_save(df, config)

    log.info("\n[4/4] Handling separate files...")
    copy_separate_files(
        config["base_dir"],
        config["output_dir"],
        config.get("separate_files", []),
    )

    log.info("\n  Done: %s", lang.upper())


# ── Sentence splitter (post-processing for long sentences) ────────────────────

def _split_on_punctuation(text: str) -> list[str]:
    """Split on . , ; and return clean non-empty chunks."""
    chunks = re.split(r"[.,;]", text)
    result = []
    for chunk in chunks:
        chunk = chunk.strip().strip("'\"()[]{}—–-•·").strip()
        if chunk:
            result.append(chunk)
    return result


def split_other_sentences(lang: str, config: dict) -> None:
    """Split long sentences into smaller chunks and save.

    Reads output_other (sentences outside the TTS word window), splits each
    on sentence-boundary punctuation (. , ;), and saves a new Excel file with
    the resulting chunks and word counts.

    Word-count stats use word_count_min/max from config — always consistent
    with the TTS pipeline's window.

    Args:
        lang:   Language name — used as the output filename prefix.
        config: Language config dict (same as used by run_language).
    """
    out_dir     = Path(config["output_dir"])
    input_path  = out_dir / config["output_other"]
    output_path = out_dir / f"{lang}_split_sentences.xlsx"
    wmin = config["word_count_min"]
    wmax = config["word_count_max"]

    log.info("\n%s", "=" * 60)
    log.info("  Language : %s", lang.upper())
    log.info("  Input    : %s", input_path.name)
    log.info("%s", "=" * 60)

    df = pd.read_excel(input_path)
    log.info("  Rows loaded : %d", len(df))

    rows = []
    for _, row in df.iterrows():
        sentence = row.get("sentence", "")
        source   = row.get("source", "")
        if not isinstance(sentence, str) or not sentence.strip():
            continue
        for chunk in _split_on_punctuation(sentence):
            rows.append({
                "sentence":   chunk,
                "source":     source,
                "word_count": word_count(chunk),
            })

    result = pd.DataFrame(rows, columns=["sentence", "source", "word_count"])
    result = result.drop_duplicates(subset="sentence", keep="first").reset_index(drop=True)
    result = result[result["sentence"].str.strip().str.len() > 0].reset_index(drop=True)

    result.to_excel(output_path, index=False)

    total    = len(result)
    in_range = ((result["word_count"] >= wmin) & (result["word_count"] <= wmax)).sum()
    pct      = in_range / total * 100 if total else 0
    log.info("  Chunks written     : %d", total)
    log.info("  In %d–%d word range: %d  (%.1f%%)", wmin, wmax, in_range, pct)
    log.info("  Saved → %s", output_path)
