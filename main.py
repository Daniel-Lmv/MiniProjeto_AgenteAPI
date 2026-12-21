import argparse
import os

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

from src.agentes import Sistema


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Auditor multiagente de APIs FastAPI")
    parser.add_argument("--api", default="./api-pedidos", help="Pasta da API local")
    parser.add_argument(
        "--pergunta", help="Executa uma única mensagem, sem chat interativo"
    )
    args = parser.parse_args()

    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("Configure OPENAI_API_KEY no arquivo .env.")
    model = init_chat_model(
        os.getenv("MODEL", "openai:gpt-5.4-mini"),
        use_responses_api=True,
        reasoning={"effort": "low"},
        output_version="v0",
    )
    sistema = Sistema(model, args.api)

    print("Auditor de APIs | Pasta:", sistema.pasta)
    print("Digite sair ou exit para encerrar.")

    try:
        if args.pergunta:
            print(sistema.conversar(args.pergunta))
            return
        while True:
            pergunta = input("\nVocê: ").strip()
            if pergunta.lower() in ("sair", "exit"):
                break
            if pergunta:
                print("\nSupervisor:", sistema.conversar(pergunta))
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        sistema.fechar_executor()


if __name__ == "__main__":
    main()
