"""Servidor MCP local, somente leitura, limitado à pasta auditada."""

import re
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from segredos import MARCA, fallbacks_literais

ROOT = Path(sys.argv[1]).resolve()

server = FastMCP("arquivos-api")

IGNORAR = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "node_modules"}


@server.tool()
def listar_arquivos() -> str:
    """Lista arquivos da API sem acessar outros diretórios."""
    arquivos = []
    for p in sorted(ROOT.rglob("*")):
        if any(x in IGNORAR for x in p.relative_to(ROOT).parts):
            continue
        if p.is_file() and p.resolve().is_relative_to(ROOT):
            arquivos.append(p.relative_to(ROOT).as_posix())
    return "\n".join(arquivos[:1000])


@server.tool()
def ler_arquivo(caminho: str, inicio: int = 1, quantidade: int = 250) -> str:
    """Lê um arquivo com números de linha, sem permitir sair da pasta."""
    p = (ROOT / caminho).resolve()
    if not p.is_relative_to(ROOT) or not p.is_file():
        return "Arquivo inexistente ou fora da pasta autorizada."
    if (
        any(x in IGNORAR for x in p.relative_to(ROOT).parts)
        or p.stat().st_size > 1000000
    ):
        return "Arquivo não permitido ou muito grande."
    conteudo = p.read_text(encoding="utf-8", errors="replace")
    linhas = conteudo.splitlines()
    achados = fallbacks_literais(conteudo) if p.suffix == ".py" else set()
    inicio = max(1, inicio)
    saida = []
    for i, linha in enumerate(
        linhas[inicio - 1 : inicio - 1 + min(quantidade, 300)], inicio
    ):
        # Não expõe valores de arquivos .env e segredos literais óbvios.
        if p.name == ".env" and "=" in linha and not linha.lstrip().startswith("#"):
            linha = linha.split("=", 1)[0] + "=<oculto>"
        else:
            linha = re.sub(
                r"(?i)(\b[\w]*(?:secret|password|token|api_key)[\w]*\s*=\s*)([\'\"])(.+?)\2",
                r'\1"<literal oculto>"',
                linha,
            )
            linha = re.sub(
                r"(?i)(os\.getenv\([\'\"][^\'\"]*(?:SECRET|TOKEN|PASSWORD|API_KEY)[^\'\"]*[\'\"]\s*,\s*)[\'\"][^\'\"]+[\'\"]",
                r'\1"<literal oculto>"',
                linha,
            )
        if i in achados:
            linha = MARCA + " <valor original omitido pelo MCP>"
        saida.append(f"{i}: {linha}")
    return "\n".join(saida)


if __name__ == "__main__":
    server.run(transport="stdio")
