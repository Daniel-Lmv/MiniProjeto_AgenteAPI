"""Referências de evidência: só aceita linhas e testes realmente observados."""

import re
from collections import defaultdict


def normalizar_ref(ref):
    ref = str(ref).strip().strip("`").replace("\\", "/")
    return re.sub(r"^\./", "", ref)


def resolver_ref(ref, observadas):
    """Resolve pequenas variações de formato sem inventar evidência."""

    ref = normalizar_ref(ref)

    mapa = {normalizar_ref(r): r for r in observadas}

    if ref in mapa:
        return mapa[ref]
    # Uma referência a um intervalo só é válida se TODAS as linhas foram lidas.
    m = re.fullmatch(r"(.+):[Ll]?(\d+)(?:\s*-\s*[Ll]?(\d+))?", ref)
    if m and "::" not in ref:
        arquivo, inicio, fim = m.groups()
        inicio, fim = int(inicio), int(fim or inicio)
        if inicio <= fim and fim - inicio <= 300:
            if all(f"{arquivo}:{n}" in mapa for n in range(inicio, fim + 1)):
                return (
                    mapa[f"{arquivo}:{inicio}"]
                    if inicio == fim
                    else f"{arquivo}:{inicio}-{fim}"
                )
    # Permite o nome de teste sem a pasta, apenas se houver um único resultado.
    if "::" in ref:
        candidatos = [r for k, r in mapa.items() if k.endswith("/" + ref)]
        if len(candidatos) == 1:
            return candidatos[0]
    return None


def resumo_refs(observadas):
    """Compacta linhas consecutivas para não enviar centenas de refs ao LLM."""
    arquivos = defaultdict(set)
    testes = []
    for ref in sorted(observadas):
        if "::" in ref:
            testes.append(ref)
        else:
            arquivo, sep, linha = ref.rpartition(":")
            if sep and linha.isdigit():
                arquivos[arquivo].add(int(linha))
    resumo = []
    for arquivo, numeros in sorted(arquivos.items()):
        faixas = []
        for n in sorted(numeros):
            if faixas and n == faixas[-1][1] + 1:
                faixas[-1][1] = n
            else:
                faixas.append([n, n])
        resumo.append(
            arquivo
            + ": "
            + ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in faixas)
        )
    return "\n".join(resumo + testes) or "(nenhuma evidência registrada)"
