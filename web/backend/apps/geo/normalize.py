"""Name normalisation shared by the location seed and the alias resolver.

Both sides must use exactly this function, otherwise an alias stored at seed time
would never match the text typed later. It has no Django imports on purpose, so the
tool that builds the seed file can use it too.
"""

import re
import unicodedata

# Every character people use for the Uzbek "tutuq belgisi" (Farg'ona, o'zbek, Qo'qon):
# straight and curly quotes, backtick, acute accent, modifier letters. They are
# deleted, so "Farg'ona", "Farg‘ona" and "Fargona" all become the same key.
_APOSTROPHES = dict.fromkeys(map(ord, "'`´ʻʼʽʹ‘’‛′"))
_NOT_WORD = re.compile(r"[\W_]+")


def normalize_name(text: str) -> str:
    """Turn a place name into the key used for alias matching.

    Lower-cases, removes apostrophes and accents (so "ё" matches "е", "ü" matches "u"),
    and turns every other punctuation run into one space.
    """
    text = unicodedata.normalize("NFKC", text).casefold().translate(_APOSTROPHES)
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return _NOT_WORD.sub(" ", stripped).strip()
