"""Dashboard PFL em Streamlit (T-34 a T-36, estrutura inicial).

Executar (depois de `build-gold` e com o Streamlit instalado com autorização):

    uv run streamlit run src/pfl/dashboard_app.py

Só desenha o que `pfl.dashboard_data` devolve (DuckDB sobre a gold local, só leitura).
Moeda padrão BRL com alternância para USD (RF-12), imagem e link do TCGplayer por produto
(RF-13), período, lacunas e PTAX anterior no cabeçalho (RF-14) e sensibilidade da taxa de
venda (0,15 ou 0,0) nas carteiras.

Visual: cada aba (Perguntas 1 a 5 e Carteiras) leva a pokébola em pixel art de
`assets/pokeballs/` antes do rótulo (CSS com os PNGs versionados) e ao lado do título; as
cartas das Perguntas 1 e 5 aparecem em galeria com a foto, nome, raridade, número, variação e
botão para o TCGplayer, com aviso quando não há imagem.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import streamlit as st

from pfl.dashboard_data import (
    ABAS,
    ICONES_ABAS,
    IMAGEM_INDISPONIVEL,
    MOEDAS,
    PERGUNTAS,
    SIMBOLO,
    Painel,
    PainelError,
    cartao_carta,
    com_imagem_e_link,
    css_icones_abas,
    formatar_moeda,
)
from pfl.dashboard_graficos import (
    Grafico,
    grafico_carteiras,
    grafico_pergunta2,
    grafico_pergunta3,
    resumo_indice_base100,
)
from pfl.dashboard_resumos import (
    resumo_carteiras,
    resumo_pergunta1,
    resumo_pergunta3,
    resumo_pergunta4,
    resumo_pergunta5,
)
from pfl.gold_io import DEFAULT_GOLD_DIR

st.set_page_config(page_title="PFL 24448: ME02 Phantasmal Flames", layout="wide")


@st.cache_resource
def painel(gold_dir: str, versao_painel: int) -> Painel:
    """Uma conexão por gold e por versão da classe `Painel`.

    `versao_painel` é o `id(Painel)`: quando o Streamlit recarrega `pfl.dashboard_data`
    (código alterado com o app aberto), a classe nova tem outro id e o cache cria um painel
    novo, em vez de devolver o objeto antigo sem os métodos novos.
    """
    del versao_painel  # só entra na chave do cache
    return Painel(Path(gold_dir))


def colunas_produto() -> dict:
    return {
        "imagem": st.column_config.ImageColumn("Imagem"),
        "link_tcgplayer": st.column_config.LinkColumn("TCGplayer", display_text="abrir"),
        "aviso_imagem": st.column_config.TextColumn(""),
        "image_url": None,  # URLs cruas ficam fora da tabela (imagem e link já aparecem)
        "url": None,
    }


def titulo_aba(aba: str, texto: str) -> None:
    """Pokébola da aba à frente do título (o ícone do rótulo da aba vem do CSS)."""
    icone, titulo = st.columns([1, 20], vertical_alignment="center")
    icone.image(str(ICONES_ABAS[aba]), width=40, alt=f"Pokébola: {aba}")
    titulo.subheader(texto)


def galeria(rows: list[dict], moeda: str, por_linha: int = 5) -> None:
    """Cartões com a foto da carta; sem `image_url` válida, mostra o aviso no lugar."""
    if not rows:
        st.caption("Nenhuma carta neste recorte.")
        return
    for inicio in range(0, len(rows), por_linha):
        for col, r in zip(st.columns(por_linha), rows[inicio : inicio + por_linha], strict=False):
            c = cartao_carta(r, moeda)
            with col.container(border=True):
                if c.imagem:
                    st.image(c.imagem, width="stretch", alt=c.alt)
                else:
                    st.info(IMAGEM_INDISPONIVEL, icon=":material/hide_image:")
                st.markdown(c.titulo)
                st.caption(c.detalhes)
                st.markdown(c.variacao)
                st.caption(c.precos)
                if c.link:
                    st.link_button("Ver no TCGplayer", c.link, width="stretch")
                else:
                    st.caption("link do TCGplayer indisponível")


def desenhar(g: Grafico, descricao: str) -> None:
    """Gráfico diário (Altair) e, abaixo, a nota das lacunas e séries sem ponto."""
    st.altair_chart(g.chart, width="stretch", alt=descricao)
    if g.nota:
        st.caption(g.nota)


def como_ler(texto: str) -> None:
    """Bloco "Como ler" com borda, no mesmo estilo em todas as abas."""
    with st.container(border=True):
        st.markdown(texto)


def tabela(rows: list[dict]) -> None:
    with st.expander("Ver em tabela"):
        st.dataframe(com_imagem_e_link(rows), column_config=colunas_produto())


def main() -> None:
    gold_dir = st.sidebar.text_input("Diretório da gold", str(DEFAULT_GOLD_DIR))
    moeda = st.sidebar.radio("Moeda", MOEDAS, index=0, horizontal=True)
    taxa = st.sidebar.radio("Taxa de venda (carteiras)", ("0.15", "0.0"), index=0)
    try:
        p = painel(gold_dir, id(Painel))
    except PainelError as exc:
        st.error(str(exc))
        st.stop()

    st.html(css_icones_abas())
    cab = p.cabecalho()
    st.title("ME02: Phantasmal Flames (PFL 24448)")
    st.caption(
        f"Período {cab.d0:%d/%m/%Y} a {cab.dn:%d/%m/%Y} · última data com preço "
        f"{cab.ultima_data_com_preco:%d/%m/%Y} · valores em {SIMBOLO[moeda]}"
    )
    if cab.n_lacunas:
        datas = ", ".join(f"{d:%d/%m}" for d in cab.datas_sem_preco)
        st.warning(f"{cab.n_lacunas} data(s) sem preço no período, sem ponto no gráfico: {datas}")
    if cab.usa_ptax_anterior:
        st.info("Há datas convertidas com a PTAX de Fechamento do dia útil anterior.")

    abas = st.tabs(list(ABAS))
    with abas[0]:
        titulo_aba(ABAS[0], PERGUNTAS[0])
        q1 = p.pergunta1(moeda)
        como_ler(resumo_pergunta1(q1, moeda))
        for titulo, chave in (
            ("Mais valorizaram", "valorizaram"),
            ("Mais desvalorizaram", "desvalorizaram"),
        ):
            st.markdown(f"**{titulo}** (cartas com market_price > US$ 1 em D0)")
            galeria(q1[chave], moeda)
            tabela(q1[chave])
    with abas[1]:
        titulo_aba(ABAS[1], PERGUNTAS[1])
        q2 = p.pergunta2(moeda)
        desenhar(
            grafico_pergunta2(q2),
            "Índice base 100 dos selados e das cartas avulsas Double Rare+ por dia",
        )
        como_ler(resumo_indice_base100(q2))
    with abas[2]:
        titulo_aba(ABAS[2], PERGUNTAS[2])
        q3 = p.pergunta3(moeda)
        st.info(q3["aviso"])
        desenhar(grafico_pergunta3(q3["serie"]), "Índice base 100 da coleção PFL e da PTAX por dia")
        como_ler(resumo_pergunta3(q3, moeda))
    with abas[3]:
        titulo_aba(ABAS[3], PERGUNTAS[3])
        q4 = p.pergunta4(moeda)
        st.info(q4["aviso"])
        st.metric("Valor das cartas em DN", formatar_moeda(q4["total"], moeda))
        st.metric(
            "Cartas para somar 80% do valor", f"{q4['cartas_para_80pct']} de {q4['total_cartas']}"
        )
        st.bar_chart(q4["participacao"], x="raridade", y="participacao")
        como_ler(resumo_pergunta4(q4, moeda))
    with abas[4]:
        titulo_aba(ABAS[4], PERGUNTAS[4])
        q5 = p.pergunta5(moeda)
        st.info(q5["aviso"])
        st.scatter_chart(q5["cartas"], x="volatilidade", y="retorno_acumulado")
        como_ler(resumo_pergunta5(q5, moeda))
        galeria(q5["cartas"], moeda)
        tabela(q5["cartas"])
    with abas[5]:
        titulo_aba(ABAS[5], "Carteiras de R$ 1.000 (valores em R$, como no contrato da turma)")
        carteiras = p.carteiras(Decimal(taxa))
        desenhar(grafico_carteiras(carteiras), "Valor diário das 5 carteiras em R$")
        como_ler(resumo_carteiras(carteiras, p.regras_carteiras(), Decimal(taxa)))


main()
