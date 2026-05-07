"""
polyglean.loaders
-----------------
Multi-format source file loading for any language dataset.

load_sources() reads a list of source entries and returns a single combined
DataFrame with columns: sentence, source.

Supported file types
--------------------
Set via the "type" key in a dict source entry (default: "excel"):

  excel               .xlsx / .xls        requires "col"
  csv                 .csv                requires "col"
                                          optional: "sep" (default ",")
                                                    "encoding" (default "utf-8")
  parquet             .parquet            requires "col"
  json_list           JSON array          requires "col" (field name per object)
  json_articles_body  JSON articles dict  no "col" needed
  txt                 plain text          no "col" needed (one sentence per line)

Tuple shorthand
---------------
A 3-tuple (relative_path, column, label) is treated as an Excel source:

    ("news.xlsx", "sentence", "news")

    is equivalent to:

    {"path": "news.xlsx", "col": "sentence", "label": "news", "type": "excel"}
"""

import json
import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)


def load_sources(base_dir: str, source_config: list) -> pd.DataFrame:
    """Read each source entry and return a combined DataFrame (sentence, source).

    Args:
        base_dir:      Root directory; all relative paths in source_config are
                       resolved against this.
        source_config: List of source entries — tuples or dicts (see module
                       docstring for the full format).

    Returns:
        DataFrame with columns ["sentence", "source"].

    Raises:
        ValueError: If no source files loaded successfully.
    """
    frames = []

    for entry in source_config:
        if isinstance(entry, tuple):
            rel_path, col, label = entry
            entry = {"path": rel_path, "col": col, "label": label, "type": "excel"}

        rel_path  = entry["path"]
        label     = entry["label"]
        file_type = entry.get("type", "excel")
        full_path = Path(base_dir) / rel_path

        try:
            sentences = _read_file(full_path, rel_path, file_type, entry)
        except FileNotFoundError:
            log.warning("  [WARN] File not found: %s", full_path)
            continue

        if sentences is None:
            continue

        frame = pd.DataFrame({"sentence": sentences, "source": label})
        frames.append(frame)
        log.info("  Loaded %6d rows  ← %s", len(frame), rel_path)

    if not frames:
        raise ValueError(
            f"No source files could be loaded from base_dir='{base_dir}'. "
            "Check that paths and column names in source_config are correct."
        )

    return pd.concat(frames, ignore_index=True)


# ── Private helpers ───────────────────────────────────────────────────────────

def _read_file(full_path: Path, rel_path: str, file_type: str, entry: dict):
    """Dispatch to the correct reader and return a pd.Series of sentences."""

    if file_type == "excel":
        return _read_tabular(pd.read_excel(full_path), entry["col"], rel_path)

    if file_type == "csv":
        encoding = entry.get("encoding", "utf-8")
        sep      = entry.get("sep", ",")
        return _read_tabular(
            pd.read_csv(full_path, encoding=encoding, sep=sep),
            entry["col"],
            rel_path,
        )

    if file_type == "parquet":
        return _read_tabular(pd.read_parquet(full_path), entry["col"], rel_path)

    if file_type == "json_list":
        col = entry["col"]
        with open(full_path, encoding="utf-8") as fh:
            data = json.load(fh)
        return pd.Series([item.get(col, "") for item in data if isinstance(item, dict)])

    if file_type == "json_articles_body":
        with open(full_path, encoding="utf-8") as fh:
            data = json.load(fh)
        sentences = []
        for article in data.get("articles", []):
            body = article.get("body", [])
            if isinstance(body, list):
                sentences.extend(body)
            elif isinstance(body, str):
                sentences.append(body)
        return pd.Series(sentences)

    if file_type == "txt":
        with open(full_path, encoding="utf-8") as fh:
            return pd.Series([line.strip() for line in fh if line.strip()])

    log.warning("  [WARN] Unknown file type '%s' for %s", file_type, rel_path)
    return None


def _read_tabular(df: pd.DataFrame, col: str, rel_path: str):
    """Extract a named column, warning if it is missing."""
    if col not in df.columns:
        log.warning(
            "  [WARN] Column '%s' not found in %s. Available: %s",
            col, rel_path, df.columns.tolist(),
        )
        return None
    return df[col]
