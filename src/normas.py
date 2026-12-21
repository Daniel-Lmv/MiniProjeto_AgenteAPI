import re
from pathlib import Path

from pypdf import PdfReader

GUIA = Path(__file__).resolve().parents[1] / "docs" / "guia.pdf"


def carregar_regras():
    """Divide o PDF por número de regra, preservando seu texto integral."""
    paginas = []
    for page in PdfReader(GUIA).pages:
        text = page.extract_text() or ""
        text = re.sub(
            # Limpar o rodapé do texto
            r"Metrópole Sistemas · Guia de Padrões de APIs · v3\.0\s*\n\d+\s*\n",
            "",
            text,
        )
        paginas.append(text)
    texto = "\n".join(paginas).split("Anexo A.")[0]

    # Um título de seção termina o texto da regra anterior.
    partes = re.split(r"(?m)^\s*(\d+\.\d+|\d+\.)\s+", texto)

    regras = {}

    for i in range(1, len(partes), 2):
        numero, corpo = partes[i], partes[i + 1].strip()
        if numero.endswith("."):
            continue
        severidade = re.search(r"\[(crítica|maior|menor)\]", corpo)
        regras[numero] = {
            "texto": numero + " " + corpo,
            "severidade": severidade[1].replace("í", "i") if severidade else None,
        }

    return regras


class BaseNormas:
    def __init__(self):
        self.regras = carregar_regras()

        self.catalogo = {
            n: r["severidade"] for n, r in self.regras.items() if r["severidade"]
        }
        self.store = None

    def buscar(self, consulta, secoes=None):
        """RAG: busca exata por regra/seção ou busca semântica por embeddings."""

        ids = [n for n in self.regras if n in re.findall(r"\b\d+\.\d+\b", consulta)]

        if secoes:
            ids += [n for n in self.regras if int(n.split(".")[0]) in secoes]

        if not ids:
            from langchain_core.documents import Document
            from langchain_core.vectorstores import InMemoryVectorStore
            from langchain_openai import OpenAIEmbeddings

            if self.store is None:
                documentos = [
                    Document(page_content=r["texto"], metadata={"regra": n})
                    for n, r in self.regras.items()
                ]

                self.store = InMemoryVectorStore.from_documents(
                    documentos, OpenAIEmbeddings(model="text-embedding-3-small")
                )

            ids = [
                d.metadata["regra"] for d in self.store.similarity_search(consulta, k=5)
            ]

        # Exceções são sempre recuperadas.
        ids += [n for n in self.regras if n.startswith("14.")]
        return "\n\n".join(self.regras[n]["texto"] for n in dict.fromkeys(ids))
