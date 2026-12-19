"""Deterministic Megazeka v5 dataset builder (CC0-1.0 sources, zero leakage).

Combines:
  1. Existing v3.5 audited dataset (~70.8k train / ~3.4k validation)
  2. Unused Common Voice TR CC0 sentences (~15.1k clean sentences beyond the first 8,320)
  3. Language-general Turkish phonetic & caps/glued noise on both unused and existing train sentences
  4. Modern Turkish + brand/protection + explicit pairs from training/v5_modern.py
  5. Multi-sentence combined chunks up to 172 UTF-8 bytes

Writes atomically to data/v5/{train,validation}.jsonl.gz and data/v5/metadata.json
without modifying data/processed/test.jsonl.gz (frozen v2 test) or v3.5/v4 files.
"""
import argparse
from collections import Counter
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import random
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT))

from megazeka import dictionary, lexicon
from megazeka.noise import NoiseGenerator
from megazeka.phonetic import corrupt_caps_glued, corrupt_sentence_phonetic
from megazeka.text import canonical, normalize
from training.prepare import COMMON_VOICE_SOURCE, DIFFICULTIES, group_of

V5_CV_SOURCE = 'Common Voice v5 genişletme / CC0-1.0'
V5_PHONETIC_SOURCE = 'Megazeka v5 fonetik gürültü / CC0-1.0'
V5_MODERN_SOURCE = 'Megazeka v5 modern Türkçe / CC0-1.0'
V5_COMBINED_SOURCE = 'Megazeka v5 birleşik iki cümle / CC0-1.0'
MAX_BYTES = 172


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def read_jsonl_gz(path):
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def gzip_rows(rows):
    buf = io.BytesIO()
    with gzip.GzipFile(filename='', fileobj=buf, mode='wb', mtime=0) as stream:
        for row in rows:
            stream.write((json.dumps(row, ensure_ascii=False) + '\n').encode('utf-8'))
    return buf.getvalue()


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name + '.', suffix='.tmp', delete=False) as s:
            tmp = Path(s.name)
            s.write(data)
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def collect_blocked_keys(root):
    """Canonical keys from frozen test and ALL evaluation/challenge*.jsonl files."""
    blocked = set()
    test_path = root / 'data/processed/test.jsonl.gz'
    for row in read_jsonl_gz(test_path):
        blocked.add(canonical(row['target']))
        blocked.add(canonical(row['input']))
    challenge_files = sorted((root / 'evaluation').glob('challenge*.jsonl'))
    for path in challenge_files:
        for line in path.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if isinstance(row.get('target'), str):
                blocked.add(canonical(row['target']))
            if isinstance(row.get('source'), str):
                blocked.add(canonical(row['source']))
    return blocked, [p.name for p in challenge_files]


def load_unused_common_voice(root, existing_keys, blocked_keys, seed=5100):
    """Filter raw Common Voice identically to prepare.py and return sentences outside v3.5/test/challenges."""
    raw = (root / 'data/raw/common_voice_tr.txt').read_text(encoding='utf-8').splitlines()
    seen = {}
    for line in raw:
        text = normalize(line).strip()
        if not (3 <= len(text.split()) <= 24) or not (18 <= len(text.encode('utf-8')) <= 160):
            continue
        if not re.match(r'^[A-ZÇĞİÖŞÜ]', text) or text[-1:] not in '.?!':
            continue
        if any(x in text for x in ('http', '\ufffd', '"', '<', '>')):
            continue
        key = canonical(text)
        if key in seen or key in existing_keys or key in blocked_keys:
            continue
        seen[key] = text
    items = list(seen.values())
    random.Random(seed).shuffle(items)
    return items


def build_valid_word_checker():
    """Fast real-Turkish-word check combining corpus lexicon and zeyrek."""
    lex = lexicon.load_lexicon() or {}
    use_zeyrek = dictionary.available()

    def is_valid(word):
        if word in lex:
            return True
        if use_zeyrek:
            return dictionary.valid(word)
        return False

    return is_valid


def make_pair(target, noisy, source, difficulty, operations, kind='genel', focus=''):
    return {
        'target': target,
        'input': noisy,
        'source': source,
        'difficulty': difficulty,
        'operations': operations,
        'kind': kind,
        'focus': focus,
        'group_id': group_of(target),
    }


def make_phonetic_mixed(target, rng, noise_gen, is_valid):
    """Apply 1-2 phonetic slips plus one mild classic noise (diacritic/case/punct)."""
    max_w = 2 if len(target.split()) >= 7 and rng.random() < 0.45 else 1
    out, ops = corrupt_sentence_phonetic(target, rng, is_valid_word=is_valid, max_words=max_w)
    if not ops:
        return None, []
    extra_kind = rng.choice(['türkçe_karakter', 'küçük_harf', 'noktalama_sil', 'klavye', 'gündelik', 'kesme'])
    changed = noise_gen.apply(out, extra_kind)
    if changed != out and changed.strip():
        ops = ops + [{'operation': extra_kind, 'before': out, 'after': changed}]
        out = changed
    return out, ops


def generate_pairs_for_sentence(target, source, rng, noise_gen, is_valid, *, kind='genel', focus='',
                                include_classic=True, extra_clean=False, caps_prob=0.22):
    pairs = []
    if include_classic:
        for diff in DIFFICULTIES:
            noisy, ops = noise_gen.corrupt(target, diff)
            pairs.append(make_pair(target, noisy, source, diff, ops, kind=kind, focus=focus))
        if extra_clean:
            pairs.append(make_pair(target, target, source, 'temiz', [], kind=kind, focus=focus))
    else:
        if extra_clean:
            pairs.append(make_pair(target, target, source, 'temiz', [], kind=kind, focus=focus))

    # Phonetic single-word slip
    ph1, ops1 = corrupt_sentence_phonetic(target, rng, is_valid_word=is_valid, max_words=1)
    if ops1 and ph1 != target:
        pairs.append(make_pair(target, ph1, V5_PHONETIC_SOURCE, 'fonetik_tek', ops1, kind=kind, focus=focus))

    # Phonetic + mild classic noise
    ph2, ops2 = make_phonetic_mixed(target, rng, noise_gen, is_valid)
    if ops2 and ph2 and ph2 != target and ph2 != ph1:
        pairs.append(make_pair(target, ph2, V5_PHONETIC_SOURCE, 'fonetik_karisik', ops2, kind=kind, focus=focus))

    # Hard glued + swapcase / lowercase pattern
    if rng.random() < caps_prob:
        cg, ops_cg = corrupt_caps_glued(target, rng)
        if ops_cg and cg != target:
            pairs.append(make_pair(target, cg, V5_PHONETIC_SOURCE, 'bitisik_caps', ops_cg, kind=kind, focus=focus))

    return pairs


def main(root=None, dry_run=False):
    root = Path(ROOT if root is None else root)
    blocked_keys, challenge_names = collect_blocked_keys(root)
    test_path = root / 'data/processed/test.jsonl.gz'
    test_sha = sha256_bytes(test_path.read_bytes())

    # 1. Load existing audited v3.5 train and validation (filter out any accidental hit on new challenge6).
    base_train = read_jsonl_gz(root / 'data/processed/train.jsonl.gz')
    base_val = read_jsonl_gz(root / 'data/processed/validation.jsonl.gz')

    def not_blocked(row):
        return canonical(row['target']) not in blocked_keys and canonical(row['input']) not in blocked_keys

    train_rows = [r for r in base_train if not_blocked(r)]
    val_rows = [r for r in base_val if not_blocked(r)]
    base_filtered = {
        'train_dropped_by_challenges': len(base_train) - len(train_rows),
        'val_dropped_by_challenges': len(base_val) - len(val_rows),
    }

    split_keys = {
        'train': {canonical(r[f]) for r in train_rows for f in ('target', 'input')},
        'validation': {canonical(r[f]) for r in val_rows for f in ('target', 'input')},
    }
    all_existing_keys = split_keys['train'] | split_keys['validation']

    is_valid = build_valid_word_checker()
    rng_train = random.Random(5200)
    rng_val = random.Random(5201)
    noise_train = NoiseGenerator(5300)
    noise_val = NoiseGenerator(5301)

    added_counts = {'train': Counter(), 'validation': Counter()}
    seen_pairs = {(r['input'], r['target']) for r in train_rows} | {(r['input'], r['target']) for r in val_rows}

    def accept_rows(split, candidates):
        other = 'validation' if split == 'train' else 'train'
        dest = train_rows if split == 'train' else val_rows
        for row in candidates:
            t_key = canonical(row['target'])
            i_key = canonical(row['input'])
            if t_key in blocked_keys or i_key in blocked_keys:
                continue
            if t_key in split_keys[other] or i_key in split_keys[other]:
                continue
            if len(row['target'].encode('utf-8')) > MAX_BYTES or len(row['input'].encode('utf-8')) > MAX_BYTES + 24:
                continue
            pair = (row['input'], row['target'])
            # Allow balanced clean-identity weight for protection & clean-ratio calibration; deduplicate noisy pairs.
            if pair in seen_pairs and row['input'] != row['target']:
                continue
            if '\ufffd' in row['input'] or '\ufffd' in row['target']:
                continue
            dest.append(row)
            seen_pairs.add(pair)
            split_keys[split].add(t_key)
            split_keys[split].add(i_key)
            added_counts[split][row['difficulty']] += 1

    # 2. Unused Common Voice CC0 sentences (~15k clean sentences).
    unused_cv = load_unused_common_voice(root, all_existing_keys, blocked_keys)
    cv_val_n = min(350, max(100, len(unused_cv) // 45))
    cv_val_sents = unused_cv[:cv_val_n]
    cv_train_sents = unused_cv[cv_val_n:]

    for idx, sent in enumerate(cv_train_sents):
        accept_rows('train', generate_pairs_for_sentence(
            sent, V5_CV_SOURCE, rng_train, noise_train, is_valid,
            kind='common_voice_v5', include_classic=True, extra_clean=(idx % 2 == 0), caps_prob=0.22,
        ))
    for sent in cv_val_sents:
        # 2 representative pairs per validation sentence so validation stays fast and balanced.
        pairs = []
        pairs.append(make_pair(sent, sent, V5_CV_SOURCE, 'temiz', [], kind='common_voice_v5'))
        ph, ops = corrupt_sentence_phonetic(sent, rng_val, is_valid_word=is_valid, max_words=1)
        if ops and ph != sent:
            pairs.append(make_pair(sent, ph, V5_PHONETIC_SOURCE, 'fonetik_tek', ops, kind='common_voice_v5'))
        accept_rows('validation', pairs)

    # 3. Phonetic + caps_glued augmentation on existing v3.5 unique clean train targets.
    existing_clean_targets = []
    seen_t = set()
    for r in train_rows[:len(base_train)]:
        if r.get('source') in (COMMON_VOICE_SOURCE, 'Megazeka gündelik şablon / CC0-1.0'):
            t = r['target']
            k = canonical(t)
            if k not in seen_t and k not in split_keys['validation'] and k not in blocked_keys:
                seen_t.add(k)
                existing_clean_targets.append(t)
    random.Random(5400).shuffle(existing_clean_targets)
    for idx, sent in enumerate(existing_clean_targets):
        accept_rows('train', generate_pairs_for_sentence(
            sent, V5_PHONETIC_SOURCE, rng_train, noise_train, is_valid,
            kind='mevcut_fonetik', include_classic=False, extra_clean=(idx % 2 == 0), caps_prob=0.20,
        ))

    # 4. Modern Turkish corpus + explicit pairs from training/v5_modern.py.
    from training import v5_modern
    modern_sents = v5_modern.sentences(seed=5000)
    # Deduplicate and exclude any existing or blocked sentence before splitting.
    filtered_modern = []
    seen_mod = set()
    for item in modern_sents:
        t = normalize(item['target']).strip()
        k = canonical(t)
        if k in seen_mod or k in blocked_keys or k in split_keys['train'] or k in split_keys['validation']:
            continue
        seen_mod.add(k)
        filtered_modern.append({**item, 'target': t})
    random.Random(5500).shuffle(filtered_modern)
    mod_val_n = min(160, max(40, len(filtered_modern) // 25))
    mod_val = filtered_modern[:mod_val_n]
    mod_train = filtered_modern[mod_val_n:]

    for item in mod_train:
        kind = item.get('kind', 'modern_gunluk')
        focus = item.get('focus', '')
        is_protect = kind.startswith('koruma')
        cands = generate_pairs_for_sentence(
            item['target'], V5_MODERN_SOURCE, rng_train, noise_train, is_valid,
            kind=kind, focus=focus, include_classic=True, extra_clean=True,
            caps_prob=0.15 if is_protect else 0.25,
        )
        accept_rows('train', cands)
    for item in mod_val:
        t = item['target']
        kind = item.get('kind', 'modern_gunluk')
        focus = item.get('focus', '')
        pairs = [make_pair(t, t, V5_MODERN_SOURCE, 'temiz', [], kind=kind, focus=focus)]
        ph, ops = corrupt_sentence_phonetic(t, rng_val, is_valid_word=is_valid, max_words=1)
        if ops and ph != t:
            pairs.append(make_pair(t, ph, V5_PHONETIC_SOURCE, 'fonetik_tek', ops, kind=kind, focus=focus))
        accept_rows('validation', pairs)

    # Explicit modern pairs (brands, title+de/da, double-vowel protection, compound spacing)
    exp_items = v5_modern.explicit_pairs(seed=5001)
    # Group by canonical target before train/val split so variants never split across train & val!
    exp_groups = {}
    for item in exp_items:
        t = normalize(item['target']).strip()
        inp = normalize(item['input']).strip()
        tk, ik = canonical(t), canonical(inp)
        if tk in blocked_keys or ik in blocked_keys:
            continue
        exp_groups.setdefault(tk, []).append({**item, 'target': t, 'input': inp})
    group_keys = list(exp_groups.keys())
    random.Random(5550).shuffle(group_keys)
    exp_val_n = min(60, max(15, len(group_keys) // 20))
    exp_val_keys = set(group_keys[:exp_val_n])
    for gk in group_keys:
        split = 'validation' if gk in exp_val_keys else 'train'
        for item in exp_groups[gk]:
            clean = item['input'] == item['target']
            row = make_pair(
                item['target'], item['input'], V5_MODERN_SOURCE,
                'temiz' if clean else 'orta',
                [] if clean else [{'operation': 'v5_explicit', 'before': item['target'], 'after': item['input']}],
                kind=item.get('kind', 'modern_explicit'), focus=item.get('focus', ''),
            )
            accept_rows(split, [row])

    # 5. Multi-sentence combined chunks from newly added train pairs (up to MAX_BYTES).
    short_pool = [
        r for r in train_rows
        if r['source'] in (V5_CV_SOURCE, V5_PHONETIC_SOURCE, V5_MODERN_SOURCE)
        and len(r['target'].encode('utf-8')) <= 82
    ]
    by_diff = {}
    for r in short_pool:
        by_diff.setdefault(r['difficulty'], []).append(r)
    comb_rng = random.Random(5600)
    combined = []
    target_comb = min(6000, len(short_pool) // 8)
    diffs_avail = [d for d, lst in by_diff.items() if len(lst) >= 2]
    attempts = 0
    while len(combined) < target_comb and attempts < target_comb * 10 and diffs_avail:
        attempts += 1
        d = comb_rng.choice(diffs_avail)
        a, b = comb_rng.sample(by_diff[d], 2)
        if a['group_id'] == b['group_id']:
            continue
        tgt = a['target'] + ' ' + b['target']
        inp = a['input'] + ' ' + b['input']
        if len(tgt.encode('utf-8')) > MAX_BYTES or len(inp.encode('utf-8')) > MAX_BYTES + 24:
            continue
        combined.append({
            'target': tgt,
            'input': inp,
            'source': V5_COMBINED_SOURCE,
            'difficulty': d,
            'operations': list(a.get('operations', [])) + list(b.get('operations', [])),
            'kind': 'birlesik',
            'focus': '',
            'group_id': a['group_id'],
            'group_id_second': b['group_id'],
        })
    accept_rows('train', combined)

    # Deterministic final shuffle
    random.Random(5700).shuffle(train_rows)
    random.Random(5701).shuffle(val_rows)

    # Strict final assertions: ZERO leakage against test & ALL challenge*.jsonl
    for split_name, rows in (('train', train_rows), ('validation', val_rows)):
        leaked = [r for r in rows if canonical(r['target']) in blocked_keys or canonical(r['input']) in blocked_keys]
        assert not leaked, f'SIZINTI TESPİT EDİLDİ ({split_name}): {leaked[:3]}'

    # Check clean ratio & stats
    def split_stats(rows, raw_bytes):
        clean_n = sum(1 for r in rows if r['input'] == r['target'])
        return {
            'pairs': len(rows),
            'unique_targets': len({r['target'] for r in rows}),
            'clean_pairs': clean_n,
            'clean_ratio': round(clean_n / max(1, len(rows)), 4),
            'by_difficulty': dict(sorted(Counter(r['difficulty'] for r in rows).items())),
            'by_source': dict(sorted(Counter(r['source'] for r in rows).items())),
            'bytes': len(raw_bytes),
            'sha256': sha256_bytes(raw_bytes),
        }

    train_gz = gzip_rows(train_rows)
    val_gz = gzip_rows(val_rows)
    metadata = {
        'version': 'v5',
        'license': 'CC BY-NC-SA 4.0 (all inputs CC0-1.0)',
        'challenge_files_excluded': challenge_names,
        'blocked_keys_count': len(blocked_keys),
        'base_filtered': base_filtered,
        'unused_common_voice_sentences': {'train': len(cv_train_sents), 'validation': len(cv_val_sents)},
        'existing_targets_phonetic_augmented': len(existing_clean_targets),
        'modern_sentences': {'train': len(mod_train), 'validation': len(mod_val)},
        'modern_explicit_groups': len(group_keys),
        'added_by_difficulty': {s: dict(sorted(c.items())) for s, c in added_counts.items()},
        'splits': {
            'train': split_stats(train_rows, train_gz),
            'validation': split_stats(val_rows, val_gz),
        },
        'frozen_test_sha256': test_sha,
    }

    out_dir = root / 'data/v5'
    if not dry_run:
        atomic_write(out_dir / 'train.jsonl.gz', train_gz)
        atomic_write(out_dir / 'validation.jsonl.gz', val_gz)
        atomic_write(out_dir / 'metadata.json', (json.dumps(metadata, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
        assert sha256_bytes(test_path.read_bytes()) == test_sha, 'Frozen test modified!'

    print(json.dumps(metadata, ensure_ascii=False, indent=2))
    return metadata


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    main(dry_run=args.dry_run)
