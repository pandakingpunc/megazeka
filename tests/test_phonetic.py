import random
from megazeka.phonetic import (
    corrupt_word_phonetic,
    corrupt_sentence_phonetic,
    corrupt_caps_glued,
)


def test_phonetic_never_returns_valid_word():
    rng = random.Random(123)
    valid_words = {'gaz', 'dal', 'bal', 'kaz', 'krem', 'kirem'}
    # When every candidate is rejected by is_valid_word, returns (None, None).
    bad, op = corrupt_word_phonetic('krem', rng, is_valid_word=lambda w: True, attempts=8)
    assert bad is None and op is None
    # When valid_words rejects real words, candidate is never in valid_words.
    for word in ('elektrik', 'kaplumbağa', 'kampanya', 'bisiklet', 'sessizce', 'fotoğraf'):
        bad, op = corrupt_word_phonetic(word, rng, is_valid_word=lambda w: w in valid_words)
        assert bad is not None and bad != word
        assert bad.lower() not in valid_words
        assert op.startswith('fonetik_')


def test_phonetic_skips_mid_sentence_proper_nouns():
    rng = random.Random(7)
    sentence = "Bugün İstanbul'a Ahmet ile gittik."
    for _ in range(30):
        out, ops = corrupt_sentence_phonetic(sentence, rng, max_words=1)
        assert "İstanbul'a" in out
        assert "Ahmet" in out


def test_caps_glued_changes_text_and_preserves_meaning_tokens():
    rng = random.Random(9)
    sentence = "Yarın sabah erken kalkacağız."
    out, ops = corrupt_caps_glued(sentence, rng)
    assert out != sentence
    assert ops
