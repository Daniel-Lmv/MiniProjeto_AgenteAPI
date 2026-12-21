from src.segredos import fallbacks_literais, aplicar_evidencia_segredo


def test_fallback_literal():
    codigo = 'import os\nSECRET = os.getenv("SECRET", "exampleABC123456")'
    assert fallbacks_literais(codigo) == {2}


def test_sem_fallback_real():
    assert fallbacks_literais('import os\nSECRET = os.getenv("SECRET", "")\nTOKEN = os.environ["TOKEN"]\nLIMIT = os.getenv("LIMIT", "60")') == set()


def test_evidencia_impede_aprovacao():
    resultados = {'7.3': {'status': 'conforme'}}
    assert aplicar_evidencia_segredo(resultados, {'config.py:5'})
    assert resultados['7.3']['status'] == 'nao_conforme'
    assert resultados['7.3']['evidencia']['ref'] == 'config.py:5'


def test_sem_achado_nao_altera_status():
    resultados = {'7.3': {'status': 'conforme'}}
    assert not aplicar_evidencia_segredo(resultados, set())
    assert resultados['7.3']['status'] == 'conforme'
