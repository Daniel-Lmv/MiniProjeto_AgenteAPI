from src.evidencias import resolver_ref, resumo_refs


def test_referencia_exata_e_normalizacao():
    refs = {'app/main.py:12', 'app/main.py:13', 'app/main.py:14'}
    assert resolver_ref('app/main.py:12', refs) == 'app/main.py:12'
    assert resolver_ref(r'.\app\main.py:L12', refs) == 'app/main.py:12'
    assert resolver_ref('app/main.py:12-14', refs) == 'app/main.py:12-14'
    assert resolver_ref('app/main.py:12-15', refs) is None
    assert resolver_ref('app/main.py:99', refs) is None
    assert resolver_ref('outro.py:12', refs) is None


def test_referencia_de_teste():
    ref = 'testes/test_auth_2.py::test_auth'
    assert resolver_ref(ref, {ref}) == ref
    assert resolver_ref('test_auth_2.py::test_auth', {ref}) == ref
    assert resolver_ref('test_auth_3.py::test_auth', {ref}) is None
    assert resolver_ref('test_auth_2.py::test_auth', {ref, 'outro/test_auth_2.py::test_auth'}) is None


def test_resumo_de_linhas():
    assert resumo_refs({'a.py:2', 'a.py:3', 'a.py:7'}) == 'a.py: 2-3, 7'
