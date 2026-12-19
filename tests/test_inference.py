import pytest
from megazeka.storage import ROOT

@pytest.mark.skipif(not (ROOT/'models/checkpoints/best/adapter_config.json').exists(), reason='Eğitilmiş model gerekli')
def test_real_local_model_interface(monkeypatch):
    import socket
    def disallow_network(*args, **kwargs):
        raise AssertionError('Çıkarım sırasında ağ bağlantısı yasak.')
    monkeypatch.setattr(socket.socket, 'connect', disallow_network)
    from megazeka.inference import CorrectionEngine
    engine = CorrectionEngine()
    result = engine.correct('Bugün hava çok güzel.\n\nMerhaba!')
    assert result['output'].strip()
    assert result['output'].count('\n') == 2
    assert result['tokens'] and result['generated']
    assert all(0 <= t['probability'] <= 1 for t in result['generated'])
    assert all(result['timings_ms'][key] >= 0 for key in result['timings_ms'])
    assert len(engine.correct_batch(['Merhaba!', 'Nasılsın?'])) == 2
    with pytest.raises(ValueError): engine.correct(' ')
    with pytest.raises(ValueError): engine.correct('a'*4001)
    with pytest.raises(TypeError): engine.correct(None)

@pytest.mark.skipif(not (ROOT/'models/checkpoints/best/adapter_config.json').exists(), reason='Eğitilmiş model gerekli')
def test_real_model_fixes_colloquial_and_keeps_correct_text():
    from megazeka.inference import CorrectionEngine
    engine = CorrectionEngine()
    fixes = {'yarın okula gidicem': 'gideceğim', 'bugün sinemaya gitcez': 'gideceğiz', 'seni bekliyom': 'bekliyorum'}
    hits = sum(expected in engine.correct(text, inspect=False)['output'] for text, expected in fixes.items())
    assert hits >= 2, hits
    for text in ['Okula gideceğim.', 'Yarın arkadaşlarımla sinemaya gideceğiz.', 'Bugün hava çok güzel.']:
        assert engine.correct(text, inspect=False)['output'] == text


def test_base_of_resolution(tmp_path):
    from megazeka.inference import base_of
    assert base_of(tmp_path) == (ROOT/'models/base', 'google/byt5-small')
    (tmp_path/'training_config.json').write_text('{"steps": 1}', encoding='utf-8')
    assert base_of(tmp_path) == (ROOT/'models/base', 'google/byt5-small')
    (tmp_path/'training_config.json').write_text('{"base": "models/base-byt5-base", "base_name": "google/byt5-base"}', encoding='utf-8')
    assert base_of(tmp_path) == (ROOT/'models/base-byt5-base', 'google/byt5-base')


def test_guard_allows_case_and_spacing_fix():
    from megazeka.inference import guard
    final, warning = guard('bEN YARINSABAH ERKENKALKACAĞIM', 'Ben yarın sabah erken kalkacağım.', [1])
    assert final == 'Ben yarın sabah erken kalkacağım.'
    assert warning is None
    final2, warning2 = guard('sIZINSUÖUNUZDEĞIL.', 'Sizin suçunuz değil.', [1])
    assert final2 == 'Sizin suçunuz değil.'
    assert warning2 is None
