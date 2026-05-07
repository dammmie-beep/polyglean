"""
polyglean.languages
-------------------
Language configuration registry.

LANGUAGES is a plain dict — add your languages directly:

    from polyglean import LANGUAGES, run_language

    LANGUAGES["yoruba"] = {
        "base_dir":       "/path/to/your/yoruba/data/",
        "output_dir":     "/path/to/output/",
        "source_config": [
            # Shorthand tuple for Excel files:
            ("bbc_yoruba.xlsx", "sentence", "bbc"),

            # Full dict for other formats:
            # {"path": "news.csv",      "col": "text",     "label": "news",   "type": "csv"},
            # {"path": "corpus.parquet","col": "sentence", "label": "corpus", "type": "parquet"},
            # {"path": "stories.json",  "col": "story",    "label": "stories","type": "json_list"},
            # {"path": "sents.txt",                        "label": "misc",   "type": "txt"},

            # CSV with custom separator or encoding:
            # {"path": "data.tsv", "col": "text", "label": "web",
            #  "type": "csv", "sep": "\\t", "encoding": "latin-1"},
        ],
        "separate_files": [
            # Files copied to output_dir unchanged — not merged:
            # ("tokens.xlsx", "tokens_output.xlsx"),
        ],
        "extra_cleaners": [
            # Language-specific (str -> str) functions applied after BASE_CLEANERS.
            # Example — strip a proverb prefix common in Yoruba datasets:
            # lambda text: re.sub(r"^Òwe\\s*(\\(Proverb\\))?:\\s*", "", text, flags=re.IGNORECASE),
            #
            # Example — remove URLs from web-scraped sources:
            # from polyglean.cleaners import remove_urls
            # remove_urls,
        ],
        "word_count_min": 5,   # lower bound of TTS-ready word count window
        "word_count_max": 20,  # upper bound
        "output_tts":   "yoruba_tts.xlsx",    # sentences within the window
        "output_other": "yoruba_other.xlsx",  # sentences outside (for further splitting)
    }

    run_language("yoruba", LANGUAGES["yoruba"])

You can also call run_language() directly without registering in LANGUAGES:

    from polyglean import run_language
    run_language("swahili", my_swahili_config)

Config key reference
--------------------
Key               Type    Required  Description
--------------    ------  --------  -----------
base_dir          str     yes       Root directory of the language's source files.
output_dir        str     yes       Directory where output files are written.
source_config     list    yes       Source entries (tuples or dicts — see above).
word_count_min    int     yes       Minimum word count for TTS-ready sentences.
word_count_max    int     yes       Maximum word count for TTS-ready sentences.
output_tts        str     yes       Output filename for TTS-ready sentences.
output_other      str     yes       Output filename for out-of-range sentences.
separate_files    list    no        Files to copy unchanged (default: []).
extra_cleaners    list    no        Additional cleaner functions (default: []).
"""

LANGUAGES: dict = {}
