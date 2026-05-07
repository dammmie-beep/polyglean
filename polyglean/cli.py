"""
polyglean.cli
-------------
Command-line entry points for the polyglean pipeline.

After `pip install polyglean`, two commands are available:

    polyglean-clean --lang yoruba hausa   # run the cleaning pipeline
    polyglean-clean --list                # list registered languages

    polyglean-split --lang yoruba         # split long sentences into chunks
"""

import argparse
import logging

from polyglean.languages import LANGUAGES
from polyglean.pipeline import run_language, split_other_sentences

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger(__name__)


def clean_main() -> None:
    """Entry point for the `polyglean-clean` command."""
    p = argparse.ArgumentParser(
        prog="polyglean-clean",
        description="Merge, clean, and filter language datasets for TTS.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  polyglean-clean                    # process all registered languages\n"
            "  polyglean-clean --lang yoruba      # one language\n"
            "  polyglean-clean --lang yoruba hausa  # multiple languages\n"
            "  polyglean-clean --list             # show registered languages"
        ),
    )
    p.add_argument(
        "--lang", nargs="+", metavar="LANG",
        help="Language(s) to process (default: all registered).",
    )
    p.add_argument(
        "--list", action="store_true",
        help="List registered languages and exit.",
    )
    args = p.parse_args()

    if not LANGUAGES:
        log.error(
            "No languages registered. Add entries to polyglean.languages.LANGUAGES "
            "before running. See `python -c \"help('polyglean.languages')\"` for the format."
        )
        return

    if args.list:
        print("Registered languages:", ", ".join(LANGUAGES))
        return

    targets = args.lang if args.lang else list(LANGUAGES.keys())
    for lang in targets:
        if lang not in LANGUAGES:
            log.error("Unknown language '%s'. Use --list to see registered languages.", lang)
            continue
        run_language(lang, LANGUAGES[lang])


def split_main() -> None:
    """Entry point for the `polyglean-split` command."""
    p = argparse.ArgumentParser(
        prog="polyglean-split",
        description="Split long sentences into TTS-ready chunks.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  polyglean-split                    # process all registered languages\n"
            "  polyglean-split --lang yoruba      # one language\n"
        ),
    )
    p.add_argument(
        "--lang", nargs="+", metavar="LANG",
        help="Language(s) to process (default: all registered).",
    )
    args = p.parse_args()

    if not LANGUAGES:
        log.error(
            "No languages registered. Add entries to polyglean.languages.LANGUAGES first."
        )
        return

    targets = args.lang if args.lang else list(LANGUAGES.keys())
    for lang in targets:
        if lang not in LANGUAGES:
            log.error("Unknown language '%s'. Use polyglean-clean --list to see options.", lang)
            continue
        split_other_sentences(lang, LANGUAGES[lang])

    log.info("\nAll languages processed.")
