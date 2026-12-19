"""General Turkish phonetic and orthographic noise generator for v5 training.

Unlike spelling.py (which rewrites a fixed hand-curated word list), this module
applies language-general Turkish pronunciation and spelling-slip operators to
arbitrary valid words:
  - Vowel epenthesis in consonant clusters (krem -> kirem, elektrik -> elektirik)
  - Unstressed narrow vowel drop in polysyllabic words (bisiklet -> bisklet)
  - Turkish vowel drift (a<->e, i<->ı, u<->ü, o<->ö, i<->ü, a<->o)
  - Labial nasal assimilation slips (mb -> nb, mp -> np)
  - Geminate consonant simplification & doubling (ss -> s, k -> kk)
  - Voicing / sibilant / palatal consonant slips (v<->f, c<->ç, s<->ş, z<->s, g<->ğ, k<->g)
  - Consonant cluster simplification & adjacent metathesis (rtg -> rg, cr -> cür)

Safety invariant: every generated misspelled word is checked against a valid
Turkish word predicate (zeyrek / lexicon) so we NEVER corrupt one real Turkish
word into a different valid Turkish word (e.g., kaz -> gaz), preventing the
model from learning false overcorrections.
"""
import random
import re
from .text import lower_tr, upper_first

VOWELS = set('aeıioöuü')
BACK_VOWELS = set('aıou')
FRONT_VOWELS = set('eiöü')
CONSONANTS = set('bcçdfgğhjklmnprsştvyz')
WORD_RE = re.compile(r'\b[a-zçğıöşüA-ZÇĞİÖŞÜ]{4,}\b')

# Realistic Turkish vowel substitution slips (prioritize common Turkish confusions).
VOWEL_SLIPS = {
    'a': ('e', 'ı', 'o'),
    'e': ('a', 'i'),
    'ı': ('i', 'u', 'a'),
    'i': ('ı', 'ü', 'e'),
    'o': ('ö', 'u', 'a'),
    'ö': ('o', 'ü'),
    'u': ('ü', 'o'),
    'ü': ('u', 'i'),
}

# Realistic Turkish consonant pronunciation / keyboard-adjacent phonetic slips.
CONSONANT_SLIPS = {
    'v': ('f',),
    'f': ('v',),
    's': ('ş', 'z'),
    'ş': ('s',),
    'z': ('s',),
    'c': ('ç',),
    'ç': ('c',),
    'g': ('ğ', 'k'),
    'ğ': ('g',),
    'k': ('g',),
    'p': ('b',),
    'b': ('p',),
    'd': ('t',),
    't': ('d',),
}

# Consonant clusters where Turkish speakers commonly insert an epenthetic narrow vowel.
EPENTHESIS_CLUSTERS = (
    'kr', 'gr', 'tr', 'pr', 'br', 'dr', 'fr', 'kl', 'pl', 'bl', 'fl', 'gl',
    'sp', 'st', 'sk', 'sm', 'sn', 'sl', 'kt', 'pt', 'ft', 'nt', 'rt', 'lt',
    'str', 'ntr', 'ktr', 'rtr', 'rtm', 'lm', 'rm', 'rn', 'rk', 'lk',
)

DOUBLE_CONSONANTS = ('ss', 'kk', 'll', 'tt', 'mm', 'nn', 'rr', 'pp', 'bb', 'dd', 'zz', 'ff', 'cc')
GEMINATE_TARGETS = set('kltmnrs')


def _narrow_for(word, pos):
    """Pick a Turkish harmony-plausible epenthetic narrow vowel around `pos`."""
    # Look forward first, then backward for the nearest vowel.
    for idx in range(pos, len(word)):
        if word[idx] in VOWELS:
            v = word[idx]
            if v in 'aı':
                return 'ı'
            if v in 'ei':
                return 'i'
            if v in 'ou':
                return 'u'
            if v in 'öü':
                return 'ü'
    for idx in range(pos - 1, -1, -1):
        if word[idx] in VOWELS:
            v = word[idx]
            if v in 'aı':
                return 'ı'
            if v in 'ei':
                return 'i'
            if v in 'ou':
                return 'u'
            if v in 'öü':
                return 'ü'
    return 'i'


def _match_case(original, candidate):
    if original.isupper():
        return candidate.upper()
    if original[:1].isupper():
        return upper_first(candidate)
    return candidate


def _op_epenthesis(word, rng):
    """Insert a narrow vowel into a consonant cluster (krem -> kirem, elektrik -> elektirik)."""
    hits = []
    for cl in EPENTHESIS_CLUSTERS:
        start = 0
        while True:
            idx = word.find(cl, start)
            if idx == -1:
                break
            # Insert between first and second consonant (or second and third for 3-clusters).
            split = idx + (2 if len(cl) == 3 else 1)
            vowel = _narrow_for(word, split)
            cand = word[:split] + vowel + word[split:]
            if cand != word:
                hits.append(cand)
            # Also occasionally alternate i/ı (elektrik -> elektirik, kontrol -> kontorol).
            if len(cl) == 2 and idx == 0:
                alt = 'i' if vowel == 'ı' else ('ı' if vowel == 'i' else vowel)
                if alt != vowel:
                    hits.append(word[:split] + alt + word[split:])
            start = idx + 1
    return rng.choice(hits) if hits else None


def _op_vowel_drop(word, rng):
    """Drop an internal narrow vowel in a 6+ char word (bisiklet -> bisklet, gardırop -> gardrop)."""
    if len(word) < 6:
        return None
    positions = [
        i for i in range(1, len(word) - 1)
        if word[i] in 'ıiuü' and word[i - 1] in CONSONANTS and word[i + 1] in CONSONANTS
    ]
    if not positions:
        return None
    i = rng.choice(positions)
    return word[:i] + word[i + 1:]


def _op_vowel_drift(word, rng):
    """Shift one internal vowel to a phonetically close vowel (misafir -> müsafir, gazete -> gazate)."""
    if len(word) < 5:
        return None
    # Prefer internal vowels (not the final suffix vowel when possible).
    positions = [i for i in range(1, len(word) - 1) if word[i] in VOWEL_SLIPS]
    if not positions:
        positions = [i for i, ch in enumerate(word) if ch in VOWEL_SLIPS]
    if not positions:
        return None
    i = rng.choice(positions)
    ch = word[i]
    rep = rng.choice(VOWEL_SLIPS[ch])
    return word[:i] + rep + word[i + 1:]


def _op_labial_nasal(word, rng):
    """Corrupt labial nasal assimilation (mb -> nb, mp -> np; kampanya -> kanpanya)."""
    hits = []
    for src, dst in (('mb', 'nb'), ('mp', 'np'), ('nb', 'mb')):
        start = 0
        while True:
            idx = word.find(src, start)
            if idx == -1:
                break
            hits.append(word[:idx] + dst + word[idx + 2:])
            start = idx + 1
    return rng.choice(hits) if hits else None


def _op_geminate(word, rng):
    """Simplify a double consonant (sessizce -> sesizce) or double an internal consonant (şeker -> şekker)."""
    hits = []
    for dbl in DOUBLE_CONSONANTS:
        idx = word.find(dbl)
        if idx != -1:
            hits.append(word[:idx] + dbl[0] + word[idx + 2:])
    if hits:
        return rng.choice(hits)
    # Single internal consonant between vowels -> double.
    positions = [
        i for i in range(1, len(word) - 1)
        if word[i] in GEMINATE_TARGETS and word[i - 1] in VOWELS and word[i + 1] in VOWELS
    ]
    if not positions:
        return None
    i = rng.choice(positions)
    return word[:i] + word[i] * 2 + word[i + 1:]


def _op_consonant_slip(word, rng):
    """Swap a consonant with a phonetically close one (tavsiye -> tafsiye, gecikmeli -> geçikmeli)."""
    positions = [i for i, ch in enumerate(word) if ch in CONSONANT_SLIPS]
    if not positions:
        return None
    i = rng.choice(positions)
    rep = rng.choice(CONSONANT_SLIPS[word[i]])
    return word[:i] + rep + word[i + 1:]


def _op_cluster_simplify_or_metathesis(word, rng):
    """Drop a consonant from a 3-consonant/internal cluster or transpose adjacent letters."""
    if len(word) < 5:
        return None
    hits = []
    # 3-consonant cluster drop (dikdörtgen -> dikdörgen, kahvaltı -> kavaltı)
    for i in range(1, len(word) - 1):
        if word[i] in CONSONANTS and word[i - 1] in CONSONANTS and word[i + 1] in CONSONANTS:
            hits.append(word[:i] + word[i + 1:])
    # Silent h / ğ drop (kahvaltı -> kavaltı, mühendis -> müendis, fotoğraf -> fotoraf)
    for i in range(1, len(word) - 1):
        if word[i] in ('h', 'ğ'):
            hits.append(word[:i] + word[i + 1:])
    # Adjacent transposition around r/l/n/t/k (gürültülü -> gürlütülü, tecrübe -> tecürbe)
    for i in range(1, len(word) - 2):
        a, b = word[i], word[i + 1]
        if a != b and (a in 'rlntk' or b in 'rlntk'):
            hits.append(word[:i] + b + a + word[i + 2:])
    return rng.choice(hits) if hits else None


OPERATORS = (
    ('fonetik_unlu_tureme', _op_epenthesis, 4),
    ('fonetik_unlu_dusme', _op_vowel_drop, 3),
    ('fonetik_unlu_kayma', _op_vowel_drift, 5),
    ('fonetik_nb_mb', _op_labial_nasal, 4),
    ('fonetik_ikiz_unsuz', _op_geminate, 3),
    ('fonetik_unsuz_kayma', _op_consonant_slip, 4),
    ('fonetik_kume_metatez', _op_cluster_simplify_or_metathesis, 3),
)

_WEIGHTED_OPS = tuple((name, fn) for name, fn, w in OPERATORS for _ in range(w))


def _is_mid_sentence_proper(text, match):
    """Skip capitalized words mid-sentence (proper names, brands)."""
    word = match.group()
    if not word[0].isupper():
        return False
    if match.start() == 0:
        return False
    before = text[:match.start()].rstrip()
    if not before or before[-1] in '.?!':
        return False
    return True


def corrupt_word_phonetic(word, rng, is_valid_word=None, attempts=12):
    """Apply a realistic Turkish phonetic slip to one lowercase word.

    If `is_valid_word` is provided, rejects any candidate that is itself a valid
    Turkish word (so we never teach real-word substitutions like kaz -> gaz).
    Returns (corrupted_word, operator_name) or (None, None).
    """
    low = lower_tr(word)
    if len(low) < 4 or not low.isalpha():
        return None, None
    # Prefer labial-nasal or double-consonant operators when applicable.
    preferred = []
    if 'mb' in low or 'mp' in low:
        preferred.append(('fonetik_nb_mb', _op_labial_nasal))
    if any(d in low for d in DOUBLE_CONSONANTS):
        preferred.append(('fonetik_ikiz_unsuz', _op_geminate))

    for step in range(attempts):
        if step == 0 and preferred and rng.random() < 0.7:
            op_name, fn = rng.choice(preferred)
        else:
            op_name, fn = rng.choice(_WEIGHTED_OPS)
        cand = fn(low, rng)
        if not cand or cand == low or len(cand) < 3:
            continue
        if is_valid_word is not None and is_valid_word(cand):
            continue
        return _match_case(word, cand), op_name
    return None, None


def _word_priority(word):
    """Give higher sampling weight to longer / cluster-rich / double-letter words."""
    low = lower_tr(word)
    score = 1
    if len(low) >= 7:
        score += 2
    if 'mb' in low or 'mp' in low or 'ğ' in low or 'h' in low[1:-1]:
        score += 2
    if any(cl in low for cl in EPENTHESIS_CLUSTERS):
        score += 2
    if any(d in low for d in DOUBLE_CONSONANTS):
        score += 2
    return score


def corrupt_sentence_phonetic(text, rng, is_valid_word=None, max_words=1):
    """Corrupt 1..max_words non-proper words in `text` with phonetic slips.

    Returns (corrupted_text, operations_list). If no safe corruption is found,
    returns (text, []).
    """
    matches = [
        m for m in WORD_RE.finditer(text)
        if not _is_mid_sentence_proper(text, m) and "'" not in text[m.end():m.end() + 1]
    ]
    if not matches:
        return text, []
    # Weighted shuffle without replacement so complex Turkish words are hit more often.
    ordered = sorted(matches, key=lambda m: rng.random() ** (1.0 / _word_priority(m.group())), reverse=True)
    replacements = []
    ops = []
    for m in ordered:
        if len(replacements) >= max_words:
            break
        orig = m.group()
        bad, op_name = corrupt_word_phonetic(orig, rng, is_valid_word=is_valid_word)
        if bad and bad != orig:
            replacements.append((m.start(), m.end(), orig, bad, op_name))
    if not replacements:
        return text, []
    out = text
    for start, end, orig, bad, op_name in sorted(replacements, key=lambda x: x[0], reverse=True):
        out = out[:start] + bad + out[end:]
        ops.append({'operation': op_name, 'before': orig, 'after': bad})
    ops.reverse()
    return out, ops


def corrupt_caps_glued(text, rng):
    """Simulate hard real-world chat noise missed by v4: swapcase + missing spaces."""
    from .text import swapcase_tr
    out = text
    ops = []
    # Glue 1 or 2 adjacent word pairs
    spaces = [m.start() for m in re.finditer(' ', out)]
    if spaces:
        k = min(len(spaces), rng.choice([1, 2]))
        chosen = sorted(rng.sample(spaces, k), reverse=True)
        for pos in chosen:
            out = out[:pos] + out[pos + 1:]
        ops.append({'operation': 'bitisik_kelime', 'count': k})
    # Optionally apply CapsLock-inverted case or drop final punctuation
    mode = rng.random()
    if mode < 0.45:
        out = swapcase_tr(out)
        ops.append({'operation': 'ters_buyuk_kucuk'})
    elif mode < 0.75:
        out = lower_tr(out)
        ops.append({'operation': 'kucuk_harf'})
    if rng.random() < 0.5 and out[-1:] in '.?!':
        out = out[:-1]
        ops.append({'operation': 'noktalama_sil'})
    return out, ops
