from src.parecer import calcular_decisao
from src.normas import BaseNormas


def regra(severidade, status):
    return {'severidade': severidade, 'status': status}


def test_critica_nao_conforme():
    assert calcular_decisao([regra('critica', 'nao_conforme')]) == 'reprovado'


def test_critica_nao_verificavel():
    assert calcular_decisao([regra('critica', 'nao_verificavel')]) == 'reprovado'


def test_maior_nao_conforme():
    assert calcular_decisao([regra('maior', 'nao_conforme')]) == 'aprovado_com_ressalvas'


def test_limite_menores():
    assert calcular_decisao([regra('menor', 'nao_conforme')] * 3) == 'aprovado'
    assert calcular_decisao([regra('menor', 'nao_conforme')] * 4) == 'aprovado_com_ressalvas'


def test_excecao_e_nao_verificavel():
    assert calcular_decisao([regra('critica', 'excecao'), regra('maior', 'nao_verificavel')]) == 'aprovado'


def test_base_normas():
    base = BaseNormas()
    assert len(base.catalogo) == 56
    assert base.catalogo['7.1'] == 'critica'
    assert base.catalogo['7.7'] == 'menor'
    assert '14.3 Coleções de domínio fixo' in base.buscar('6.1')
    assert '7.1 Autenticação' in base.buscar('autenticação', [7])
