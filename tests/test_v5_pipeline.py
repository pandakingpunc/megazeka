"""Unit tests for Megazeka v5 modern corpus, phonetic integration, and Colab notebook builder."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT))

from megazeka.text import canonical
from training import v5_modern


def test_v5_modern_sentences_quality():
    rows = v5_modern.sentences(seed=5000)
    assert len(rows) >= 2800
    keys = [canonical(r['target']) for r in rows]
    assert len(keys) == len(set(keys))
    first_words = {r['target'].split()[0] for r in rows}
    assert len(first_words) >= 200
    for r in rows:
        t = r['target']
        assert 3 <= len(t.split()) <= 24
        assert 18 <= len(t.encode('utf-8')) <= 160
        assert t[-1] in '.?!'
        assert '\ufffd' not in t


def test_v5_modern_explicit_pairs_quality():
    rows = v5_modern.explicit_pairs(seed=5001)
    assert len(rows) >= 500
    pairs = [(r['input'], r['target']) for r in rows]
    assert len(pairs) == len(set(pairs))
    for r in rows:
        assert r['target'][-1] in '.?!'
        assert '\ufffd' not in r['input'] and '\ufffd' not in r['target']


def test_v5_notebook_builder_valid_python_and_l4_metadata():
    from colab import build_v5_notebook
    nb = build_v5_notebook.build_notebook()
    assert nb['metadata']['colab']['gpuType'] == 'L4'
    assert nb['metadata']['accelerator'] == 'GPU'
    # Verify embedded scripts and non-magic notebook cells compile cleanly as Python.
    compile(build_v5_notebook.TRAIN_SCRIPT, 'train_v5.py', 'exec')
    compile(build_v5_notebook.EVAL_SCRIPT, 'eval_v5.py', 'exec')
    for idx, cell in enumerate(nb['cells']):
        if cell['cell_type'] != 'code':
            continue
        src = ''.join(cell['source'])
        if src.startswith('%%writefile') or '\n!' in src or src.startswith('!'):
            continue
        compile(src, f'cell_{idx}.py', 'exec')
    # Ensure notebook serializes cleanly as JSON.
    raw = json.dumps(nb, ensure_ascii=False)
    assert 'google/byt5-base' in raw
    assert 'megazeka-v5' in raw
