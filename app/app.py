import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.client import ErroDePrevisao, prever

TEXTOS = {
    "sem_sinal": "Sem sinal de acompanhamento adicional pelo modelo. Isso não descarta outras necessidades.",
    "atencao": "Vale olhar o histórico do estudante e conversar com a equipe.",
    "prioridade": "Sugere-se priorizar a conversa com a equipe pedagógica.",
}

st.set_page_config(page_title="Passos Mágicos: apoio ao acompanhamento")
st.title("Apoio ao acompanhamento")
st.write("Estima a chance de o estudante terminar o próximo ano em Quartzo ou Ágata, a partir do INDE deste ano. Válido para estudantes de 11 anos ou mais.")

inde = st.number_input("INDE do ano atual", value=6.5, step=0.1, format="%.2f")
idade = st.number_input("Idade", value=13, step=1)

if st.button("Consultar", type="primary"):
    try:
        r = prever([{"inde": inde, "idade": float(idade)}])[0]
    except ErroDePrevisao as erro:
        st.error(str(erro))
    else:
        if r["status"] == "erro":
            st.error(f"Entrada inválida. {r['mensagem']}")
        elif r["status"] == "fora_do_escopo":
            st.info(r["mensagem"])
        else:
            st.metric("Probabilidade estimada", f"{r['probabilidade']:.0%}")
            st.write(TEXTOS[r["faixa"]])
            st.caption(f"O modelo sinaliza a partir de {r['limiar']:.0%}.")
            st.warning(r["mensagem"])

st.caption("Não informe nome, RA ou qualquer dado que identifique o estudante.")
