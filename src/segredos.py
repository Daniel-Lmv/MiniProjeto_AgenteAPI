"""Detecta valores padrão de credenciais sem devolver seus valores."""

import ast
import re

MARCA = "[MCP: fallback literal de credencial detectado]"


def fallbacks_literais(codigo):
    """Identifica defaults literais não vazios em os.getenv de credenciais."""
    try:
        arvore = ast.parse(codigo)
    except SyntaxError:
        return set()

    linhas = set()

    for no in ast.walk(arvore):
        if not isinstance(no, ast.Call):
            continue
        f = no.func
        if not (
            isinstance(f, ast.Attribute)
            and f.attr == "getenv"
            and isinstance(f.value, ast.Name)
            and f.value.id == "os"
        ):
            continue
        if not no.args or not isinstance(no.args[0], ast.Constant):
            continue
        nome = no.args[0].value
        if not isinstance(nome, str) or not re.search(
            r"(SECRET|PASSWORD|TOKEN|API_KEY)", nome, re.IGNORECASE
        ):
            continue
        padrao = (
            no.args[1]
            if len(no.args) > 1
            else next((k.value for k in no.keywords if k.arg == "default"), None)
        )
        if not isinstance(padrao, ast.Constant) or not isinstance(padrao.value, str):
            continue
        valor = padrao.value.strip()
        # Não tratar valores de documentação claramente fictícios como prova de segredo.
        if not valor or valor.lower() in {
            "example",
            "placeholder",
            "changeme",
            "your_token",
            "your_secret",
            "your_api_key",
            "dummy",
            "test",
            "<literal oculto>",
        }:
            continue
        if (
            len(valor) >= 12
            and re.search(r"[A-Za-z]", valor)
            and re.search(r"\d", valor)
        ):
            linhas.add(padrao.lineno)
    return linhas


def aplicar_evidencia_segredo(resultados, referencias):
    """Um achado estático positivo impede conformidade da regra 7.3."""
    if "7.3" not in resultados or not referencias:
        return False
    ref = sorted(referencias)[0]
    resultados["7.3"] = {
        "regra": "7.3",
        "severidade": "critica",
        "status": "nao_conforme",
        "evidencia": {"tipo": "arquivo", "ref": ref},
        "justificativa": "O MCP detectou um valor padrão literal de credencial no código original. O valor foi ocultado somente na leitura de auditoria. A regra 7.3 proíbe segredos no código e não possui exceção aplicável.",
    }
    return True
