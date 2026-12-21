import json
from pathlib import Path

STATUS = {"conforme", "nao_conforme", "excecao", "nao_verificavel"}


def calcular_decisao(regras):
    """Implementa a regra 1.3, sem utilizar o modelo de linguagem."""
    criticas = any(
        r["severidade"] == "critica"
        and r["status"] in {"nao_conforme", "nao_verificavel"}
        for r in regras
    )
    maiores = any(
        r["severidade"] == "maior" and r["status"] == "nao_conforme" for r in regras
    )
    menores = sum(
        r["severidade"] == "menor" and r["status"] == "nao_conforme" for r in regras
    )
    if criticas:
        return "reprovado"
    if maiores or menores > 3:
        return "aprovado_com_ressalvas"
    return "aprovado"


def salvar_parecer(pasta, regras, destino):
    regras = sorted(regras, key=lambda r: tuple(map(int, r["regra"].split("."))))
    parecer = {
        "pasta": str(pasta),
        "decisao": calcular_decisao(regras),
        "regras": regras,
    }
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "parecer.json").write_text(
        json.dumps(parecer, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    linhas = [
        "# Parecer de auditoria",
        "",
        f"API: {pasta}",
        "",
        f"Decisão: **{parecer['decisao']}**",
        "",
        "A decisão considera somente as regras auditadas neste parecer.",
        "",
    ]
    for r in regras:
        linhas += [
            f"## Regra {r['regra']} — {r['status']}",
            f"Severidade: {r['severidade']}",
            "",
            f"Evidência ({r['evidencia']['tipo']}): `{r['evidencia']['ref']}`",
            "",
            r["justificativa"],
            "",
        ]
    (destino / "parecer.md").write_text("\n".join(linhas), encoding="utf-8")
    return parecer
