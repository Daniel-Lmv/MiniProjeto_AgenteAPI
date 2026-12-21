"""Executor: a API roda em uma cópia descartável, dentro do Docker."""

import re
import secrets
import shutil
import subprocess
import tempfile
from pathlib import Path
from uuid import uuid4

from src.mcp_client import chamar_mcp
from src.segredos import MARCA

# código colocado no início de cada teste gerado pelo agente.
HTTP_HELPER = """import http.client
import json
import os
import time


def request(method, path, body=None, headers=None, auth=True):
    if not path.startswith('/') or path.startswith('//'):
        raise ValueError('Use um caminho relativo da API.')
    headers = dict(headers or {})
    if auth:
        headers.setdefault('Authorization', 'Bearer ' + os.environ['API_TOKEN'])
    if body is not None:
        headers.setdefault('Content-Type', 'application/json')
        body = json.dumps(body)
    conn = http.client.HTTPConnection('127.0.0.1', 8000, timeout=5)
    try:
        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        raw = response.read().decode('utf-8', errors='replace')
        try:
            data = json.loads(raw)
        except ValueError:
            data = raw
        return {'status': response.status, 'headers': dict((k.lower(), v) for k, v in response.getheaders()), 'body': data}
    finally:
        conn.close()

"""


class Executor:
    def __init__(self, pasta, destino, registrar):

        self.pasta = Path(pasta).resolve()
        self.destino = Path(destino).resolve()

        self.testes = self.destino / "testes"
        self.testes.mkdir(parents=True, exist_ok=True)

        self.registrar = registrar

        self.token = secrets.token_hex(24)

        self.nome = "auditoria-" + uuid4().hex[:12]

        self.imagem = self.nome + ":runtime"
        self.imagem_dev = self.nome + ":dev"

        self.ativo = False
        self.construida = False

        self.evidencias = set()
        self.segredos_detectados = set()

        self._numero_teste = 0

        self.temp = tempfile.TemporaryDirectory(prefix="auditoria-")

        self.base = Path(self.temp.name)

    def limpar(self):
        self.parar()
        if shutil.which("docker"):
            for image in (self.imagem_dev, self.imagem):
                self.comando(["docker", "image", "rm", image], timeout=20)
        self.temp.cleanup()

    def comando(self, args, timeout=60, entrada=None):
        """Executa apenas comandos montados pelo auditor, nunca shell do agente."""
        try:
            p = subprocess.run(
                args,
                input=entrada,
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                timeout=timeout,
            )
            saida = ((p.stdout or "") + "\n" + (p.stderr or "")).replace(
                self.token, "<token oculto>"
            )
            return {"codigo": p.returncode, "saida": saida[-10000:]}
        except (OSError, subprocess.TimeoutExpired) as e:
            return {"codigo": -1, "saida": str(e).replace(self.token, "<token oculto>")}

    def listar(self):
        resultado = chamar_mcp(self.pasta, "listar_arquivos")
        self.registrar("mcp.listar_arquivos", resultado)
        return resultado

    def ler(self, caminho, inicio=1, quantidade=250):
        resultado = chamar_mcp(
            self.pasta,
            "ler_arquivo",
            {"caminho": caminho, "inicio": inicio, "quantidade": quantidade},
        )
        for linha in resultado.splitlines():
            m = re.match(r"^(\d+): ", linha)
            if m:
                self.evidencias.add(f"{caminho}:{m[1]}")
                if linha[m.end() :].startswith(MARCA):
                    self.segredos_detectados.add(f"{caminho}:{m[1]}")
        self.registrar("mcp.ler_arquivo", {"arquivo": caminho, "conteudo": resultado})
        return resultado

    def _salvar_teste(self, nome, codigo):
        self._numero_teste += 1
        arquivo = self.testes / f"{nome}_{self._numero_teste}.py"
        arquivo.write_text(codigo, encoding="utf-8")
        return arquivo, f"testes/{arquivo.name}::{nome}"

    def _registrar_teste(self, ref, resultado):
        self.evidencias.add(ref)
        self.registrar("teste", {"ref": ref, **resultado})
        return {"ref": ref, **resultado}

    def _preparar(self):
        """Cópia operacional para execução, sem credenciais locais nem .git."""
        if not self.pasta.is_dir():
            raise ValueError("Pasta da API inexistente.")
        copia = self.base / "api"
        if not copia.exists():
            shutil.copytree(
                self.pasta,
                copia,
                symlinks=True,
                ignore=shutil.ignore_patterns(
                    ".git",
                    ".env",
                    ".venv",
                    "venv",
                    "__pycache__",
                    ".pytest_cache",
                    "node_modules",
                ),
            )
        build = self.base / "build"
        build.mkdir(exist_ok=True)
        for nome in ("requirements.txt", "requirements-dev.txt"):
            origem = copia / nome
            if origem.is_file() and origem.resolve().is_relative_to(copia.resolve()):
                shutil.copyfile(origem, build / nome)
        (build / "Dockerfile").write_text(
            """FROM python:3.11-slim AS runtime
COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt
FROM runtime AS dev
COPY requirements-dev.txt /requirements-dev.txt
RUN pip install --no-cache-dir -r /requirements-dev.txt pytest
""",
            encoding="utf-8",
        )
        # Se não existir arquivo dev, permite instalar pytest para rodar a suíte.
        if not (build / "requirements-dev.txt").exists():
            (build / "requirements-dev.txt").write_text("", encoding="utf-8")
        return copia, build

    def _construir(self, dev=False):
        # O teste de instalação realmente executa o comando que está no arquivo.
        _, build = self._preparar()
        args = [
            "docker",
            "build",
            "--target",
            "dev" if dev else "runtime",
            "-t",
            self.imagem_dev if dev else self.imagem,
            str(build),
        ]
        codigo = """import subprocess
import sys


def test_instalacao():
    return subprocess.run(sys.argv[1:], check=False).returncode


if __name__ == '__main__':
    sys.exit(test_instalacao())
"""
        arquivo, ref = self._salvar_teste("test_instalacao", codigo)
        import sys

        resultado = self.comando([sys.executable, str(arquivo), *args], timeout=600)
        return self._registrar_teste(ref, resultado)

    def _opcoes(self, limite):
        copia = self.base / "api"
        return [
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--pids-limit",
            "128",
            "--memory",
            "512m",
            "--cpus",
            "1",
            "--user",
            "65534:65534",
            "--tmpfs",
            "/tmp:rw,nosuid,nodev,size=256m,mode=1777",
            "--mount",
            f"type=bind,source={copia},target=/source,readonly",
            "-e",
            f"API_TOKEN={self.token}",
            "-e",
            f"RATE_LIMIT_PER_MINUTE={limite}",
            "-e",
            "DATABASE_PATH=/tmp/auditoria.sqlite",
            "-e",
            "PYTHONDONTWRITEBYTECODE=1",
            "-e",
            "HOME=/tmp",
        ]

    def parar(self):
        if self.ativo:
            self.comando(["docker", "rm", "-f", self.nome], timeout=20)
        self.ativo = False

    def iniciar(self, limite=10000):
        """Instala dependências e inicia uvicorn em ambiente sem rede externa."""
        if limite not in (5, 10000):
            return {"erro": "Use 10000 para auditoria normal ou 5 para a seção 10."}
        self.parar()
        try:
            if not self.construida:
                build = self._construir()
                if build["codigo"] != 0:
                    return {"erro": "Instalação falhou.", **build}
                self.construida = True
            resultado = self.comando(
                [
                    "docker",
                    "run",
                    "-d",
                    "--name",
                    self.nome,
                    *self._opcoes(limite),
                    self.imagem,
                    "sh",
                    "-c",
                    "mkdir -p /tmp/api && cp -R /source/. /tmp/api/ && cd /tmp/api && exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8000",
                ],
                timeout=30,
            )
            if resultado["codigo"] != 0:
                return {"erro": "Docker não iniciou o container.", **resultado}
            self.ativo = True
            codigo = """def test_inicializacao():
    deadline = time.monotonic() + 29
    while time.monotonic() < deadline:
        try:
            r = request('GET', '/health', auth=False)
            print(r)
            return  # Regra 2.1 exige que /health responda.
        except OSError:
            time.sleep(0.3)
    raise AssertionError('/health não respondeu no prazo')
"""
            teste = self.testar("test_inicializacao", codigo, timeout=35)
            if teste.get("codigo") != 0:
                teste["logs"] = self.logs()
            return teste
        except Exception as e:
            return {"erro": str(e).replace(self.token, "<token oculto>")}

    def testar(self, nome, codigo, timeout=45):
        if not self.ativo:
            return {"erro": "Inicie a API antes de executar testes HTTP."}
        if not re.fullmatch(r"test_[a-zA-Z0-9_]{1,70}", nome) or len(codigo) > 24000:
            return {"erro": "Nome ou código inválido."}
        # O programa do agente roda no container.
        script = (
            HTTP_HELPER
            + "\n"
            + codigo
            + f'\n\nif __name__ == "__main__":\n    {nome}()\n'
        )
        try:
            compile(script, "<teste>", "exec")
        except SyntaxError as e:
            return {"erro": f"Teste com erro de sintaxe: {e.msg}"}
        arquivo, ref = self._salvar_teste(nome, script)
        resultado = self.comando(
            ["docker", "exec", "-i", "-w", "/tmp/api", self.nome, "python", "-"],
            timeout=timeout,
            entrada=script,
        )
        return self._registrar_teste(ref, resultado)

    def logs(self):
        if not self.ativo:
            return {"erro": "API não iniciada."}
        # A busca é feita antes da redação, sem devolver a credencial real ao LLM.
        try:
            p = subprocess.run(
                ["docker", "logs", self.nome],
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                timeout=15,
            )
            conteudo = (p.stdout or "") + (p.stderr or "")
            resultado = {
                "token_em_logs": self.token in conteudo,
                "saida": conteudo.replace(self.token, "<token oculto>")[-10000:],
            }
            self.registrar("logs", resultado)
            return resultado
        except Exception as e:
            return {"erro": str(e)}

    def pytest_projeto(self):
        """Executa os testes originais em outro container isolado."""
        try:
            build = self._construir(dev=True)
            if build["codigo"] != 0:
                return build
            args = [
                "docker",
                "run",
                "--rm",
                *self._opcoes(10000),
                self.imagem_dev,
                "sh",
                "-c",
                "mkdir -p /tmp/api && cp -R /source/. /tmp/api/ && cd /tmp/api && python -m pytest -p no:cacheprovider",
            ]
            codigo = """import subprocess
import sys


def test_suite_original():
    return subprocess.run(sys.argv[1:], check=False).returncode


if __name__ == '__main__':
    sys.exit(test_suite_original())
"""
            import sys

            arquivo, ref = self._salvar_teste("test_suite_original", codigo)
            return self._registrar_teste(
                ref, self.comando([sys.executable, str(arquivo), *args], timeout=120)
            )
        except Exception as e:
            return {"erro": str(e).replace(self.token, "<token oculto>")}
