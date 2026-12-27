"""Cliente de linha de comando: python app/cliente.py 6.4:13 8.9:15 (INDE:idade)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.client import ErroDePrevisao, prever


def main(argumentos):
    if not argumentos:
        sys.exit(__doc__)
    try:
        pares = [[float(v) for v in a.replace(",", ".").split(":")] for a in argumentos]
        registros = [{"inde": inde, "idade": idade} for inde, idade in pares]
    except ValueError:
        sys.exit("Use o formato INDE:idade, por exemplo: 6.4:13")
    try:
        respostas = prever(registros)
    except ErroDePrevisao as erro:
        sys.exit(str(erro))
    for registro, r in zip(registros, respostas):
        caso = f"INDE {registro['inde']}, {registro['idade']:.0f} anos"
        if r["status"] != "ok":
            print(f"{caso}: {r['status'].upper()} - {r['mensagem']}")
        else:
            print(f"{caso}: {r['probabilidade']:.1%} | sinalizado: {r['sinalizado']} | faixa: {r['faixa']}")
    print("Sinal de apoio à investigação pedagógica, sem valor de decisão isolada.")


if __name__ == "__main__":
    main(sys.argv[1:])
