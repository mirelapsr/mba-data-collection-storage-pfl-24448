"""Testes da camada de dados do dashboard (RF-12 a RF-14), com DuckDB sobre a gold local.

O app Streamlit só desenha o que estas funções devolvem; aqui não se importa o Streamlit.
"""

import ast
import base64
import json
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest

from pfl.dashboard_data import (
    IMAGEM_INDISPONIVEL,
    PERGUNTAS,
    Painel,
    PainelError,
    com_imagem_e_link,
    formatar_moeda,
    formatar_pct,
)
from pfl.gold_io import build_gold, write_local
from test_carteiras import REPO, silver_sintetica

SEX, SAB, DOM, SEG = date(2026, 12, 4), date(2026, 12, 5), date(2026, 12, 6), date(2026, 12, 7)


@pytest.fixture
def painel(tmp_path):
    result = build_gold(silver_sintetica(), taxa_venda=D("0.15"), repo_root=REPO)
    return Painel(write_local(result, tmp_path / "gold"))


def test_perguntas_sao_o_texto_literal_da_spec():
    spec = (REPO / "specs" / "spec.md").read_text(encoding="utf-8")
    assert len(PERGUNTAS) == 5
    for texto in PERGUNTAS:
        assert f'"{texto}"' in spec


def test_enunciados_das_perguntas_3_e_5():
    assert PERGUNTAS[2] == "Qual coleção valorizou mais no período?"
    assert PERGUNTAS[4] == "Quais cartas deram mais retorno para o risco assumido?"


def test_formatacao_de_moeda_e_percentual():
    assert formatar_moeda(D("1234.5"), "BRL") == "R$ 1.234,50"
    assert formatar_moeda(0.5, "USD") == "US$ 0,50"
    assert formatar_moeda(None, "BRL") == "—"  # ausente nunca vira zero
    assert formatar_pct(D("0.1234")) == "+12,34%"
    with pytest.raises(ValueError):
        formatar_moeda(1, "EUR")


def test_cabecalho_periodo_e_lacunas(painel):
    cab = painel.cabecalho()
    assert (cab.d0, cab.dn, cab.ultima_data_com_preco) == (SEX, SEG, SEG)
    assert cab.datas_sem_preco == [SAB, DOM] and cab.n_lacunas == 2
    assert not cab.usa_ptax_anterior


def test_alternancia_de_moeda_le_usd_direto_da_gold(painel):
    brl = {r["product_id"]: r for r in painel.pergunta1("BRL", n=100)["valorizaram"]}
    usd = {r["product_id"]: r for r in painel.pergunta1("USD", n=100)["valorizaram"]}
    assert set(brl) == set(usd) == set(range(700, 710))  # cartas > US$ 1 (Zacian sem DN)
    assert usd[700]["preco_d0"] == D("10") and usd[700]["preco_dn"] == D("11")  # CA-12.2
    assert brl[700]["preco_d0"] == D("50") and brl[700]["preco_dn"] == D("60.5")
    assert brl[700]["variacao_pct"] == D("0.21") and usd[700]["variacao_pct"] == D("0.1")
    assert brl[700]["efeito_carta"] is not None and usd[700]["efeito_carta"] is None
    with pytest.raises(ValueError):
        painel.pergunta1("EUR")


def test_pergunta2_base_100_sem_ponto_nas_lacunas(painel):
    serie = {r["data"]: r for r in painel.pergunta2("USD")}
    assert serie[SEX]["indice_selados"] == 100.0
    assert serie[SAB]["indice_selados"] is None and serie[DOM]["indice_selados"] is None
    assert serie[SEG]["indice_selados"] == pytest.approx(110.0)
    assert serie[SEX]["indice_cartas"] is None  # nenhuma carta Double Rare+ na cesta sintética


def test_pergunta3_colecao_e_ptax_em_base_100(painel):
    q3 = painel.pergunta3("BRL")
    assert q3["aviso"] and q3["colecoes"] == [{"group_id": 24448, "sigla": "PFL"}]
    seg = next(r for r in q3["serie"] if r["data"] == SEG)
    assert seg["indice_ptax"] == pytest.approx(110.0)  # 5,5 / 5,0
    assert next(r for r in q3["serie"] if r["data"] == SAB)["indice"] is None


def test_pergunta4_participacao_e_cartas_para_80pct(painel):
    q4 = painel.pergunta4("USD")
    assert q4["total_cartas"] == 10  # Zacian sem preço em DN fica fora
    assert sum(r["participacao"] for r in q4["participacao"]) == pytest.approx(1.0)
    valores = sorted((D(10 + i) * D("1.1") for i in range(10)), reverse=True)
    total, acc, n = sum(valores), D(0), 0
    while acc < D("0.8") * total:
        acc += valores[n]
        n += 1
    assert q4["cartas_para_80pct"] == n


def test_pergunta5_retorno_e_volatilidade(painel):
    q5 = painel.pergunta5("USD")
    ids = {r["product_id"] for r in q5["cartas"]}
    assert ids == set(range(700, 710))  # > US$ 5 em D0; Zacian (US$ 4) fora
    r = q5["cartas"][0]
    assert r["retorno_acumulado"] == pytest.approx(0.1)
    assert r["volatilidade"] is None and r["observacoes"] == 2  # 1 retorno só


def test_imagem_e_link_do_tcgplayer():
    rows = com_imagem_e_link(
        [{"image_url": None, "url": "https://tcg/1"}, {"image_url": "https://img/2", "url": "u"}]
    )
    assert rows[0]["aviso_imagem"] == IMAGEM_INDISPONIVEL and rows[0]["imagem"] is None
    assert rows[0]["link_tcgplayer"] == "https://tcg/1"
    assert rows[1]["imagem"] == "https://img/2" and rows[1]["aviso_imagem"] is None


def test_carteiras_nos_dois_cenarios(painel):
    com, sem = painel.carteiras(D("0.15")), painel.carteiras(D("0"))
    assert len(com) == len(sem) == 5 * 4
    assert {r["carteira"] for r in com} == {"selado", "cesta_raras", "propria", "dolar", "cdi"}


def test_sem_gold_falha_com_mensagem(tmp_path):
    with pytest.raises(PainelError, match="build-gold"):
        Painel(tmp_path)


def test_app_streamlit_so_usa_a_camada_de_dados():
    fonte = (Path(REPO) / "src" / "pfl" / "dashboard_app.py").read_text(encoding="utf-8")
    tree = ast.parse(fonte)
    modulos = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module} | {
        a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names
    }
    assert "pfl.dashboard_data" in modulos and "streamlit" in modulos
    assert not modulos & {"boto3", "pfl.storage", "pfl.silver_io", "urllib.request"}
    assert "PERGUNTAS[4]" in fonte  # as 5 perguntas têm aba


# Visual: pokébolas das abas e cartões das cartas (sem rede) ------------------------------


def test_pokebolas_extraidas_da_grade_e_pngs_versionados():
    from PIL import Image

    from pfl.pokebolas import (
        ARQUIVOS,
        DIR_POKEBOLAS,
        ESCALA,
        GRADE_REFERENCIA,
        SPRITES,
        extrair_sprites,
        renderizar,
    )

    assert extrair_sprites(GRADE_REFERENCIA) == SPRITES  # a extração reproduz o revisado
    for nome in ARQUIVOS:
        png = Image.open(DIR_POKEBOLAS / nome).convert("RGBA")
        assert png.size == (7 * ESCALA, 7 * ESCALA)
        assert png.tobytes() == renderizar(SPRITES[nome]).tobytes()
        assert png.getpixel((0, 0))[3] == 0  # fundo transparente, sem a grade
        assert png.getpixel((3 * ESCALA + 1, 6 * ESCALA + 1)) == (0, 0, 0, 255)  # contorno
        cinzas = {c for _, c in png.getcolors() if c[3] and 180 < c[0] < 235 and c[0] == c[1]}
        assert not cinzas  # nada da linha cinza da grade


def test_cada_aba_tem_sua_pokebola_na_ordem():
    from pfl.dashboard_data import ABAS, ICONES_ABAS, css_icones_abas

    assert list(ICONES_ABAS) == list(ABAS) == [f"Pergunta {i}" for i in range(1, 6)] + ["Carteiras"]
    assert [p.name for p in ICONES_ABAS.values()][:5] == [f"q{i}.png" for i in range(1, 6)]
    css = css_icones_abas()
    assert css.startswith("<style>") and css.endswith("</style>") and css.count("<") == 2
    for i, caminho in enumerate(ICONES_ABAS.values(), start=1):
        b64 = base64.b64encode(caminho.read_bytes()).decode("ascii")
        assert (
            f':nth-of-type({i})::before{{background-image:url("data:image/png;base64,{b64}")' in css
        )


def test_escape_de_markdown_e_url_segura():
    from pfl.dashboard_data import escapar_markdown, url_segura

    ataque = "<img src=x onerror=alert(1)> [x](javascript:alert(1)) $a$ :red[b]\n# t"
    texto = escapar_markdown(ataque)
    for c in "<>[]()$:#":
        assert c not in texto.replace(f"\\{c}", "")  # todo caractere ativo vem escapado
    assert "\n" not in texto and escapar_markdown(None) == ""
    assert url_segura(" https://tcgplayer.com/p/1 ") == "https://tcgplayer.com/p/1"
    for ruim in (
        None,
        "",
        "javascript:alert(1)",
        "data:image/png;base64,x",
        "//x.com/a",
        'https://x.com/a"onerror="1',
        "https://x.com/a b",
        123,
    ):
        assert url_segura(ruim) is None


def test_cartao_da_pergunta1_com_e_sem_imagem():
    from pfl.dashboard_data import cartao_carta

    base = {
        "product_id": 1,
        "raridade": "Ultra Rare",
        "numero": "125/094",
        "acabamento": "Holofoil",
        "preco_d0": D("50"),
        "preco_dn": D("60.5"),
        "variacao_pct": D("0.21"),
        "url": "https://www.tcgplayer.com/product/1",
    }
    c = cartao_carta(
        {
            **base,
            "nome": "Mega Charizard X ex",
            "image_url": "https://tcgplayer-cdn.tcgplayer.com/product/1_200w.jpg",
        },
        "BRL",
    )
    assert c.imagem == "https://tcgplayer-cdn.tcgplayer.com/product/1_200w.jpg"
    assert c.link == "https://www.tcgplayer.com/product/1"
    assert c.titulo == "**Mega Charizard X ex**" and c.alt == "Foto da carta Mega Charizard X ex"
    assert c.detalhes == "Ultra Rare · nº 125/094 · Holofoil"
    assert c.variacao == "Variação D0→DN: :green[\\+21,00%]"
    assert c.precos == "R\\$ 50,00 → R\\$ 60,50"  # `$` escapado: nada de LaTeX
    sem = cartao_carta(
        {
            **base,
            "nome": "<b>x</b>",
            "image_url": None,
            "url": "javascript:alert(1)",
            "variacao_pct": D("-0.1"),
        },
        "USD",
    )
    assert sem.imagem is None and sem.link is None  # fallback do app
    assert sem.titulo == "**\\<b\\>x\\</b\\>**" and ":red[" in sem.variacao


def test_cartao_da_pergunta5_retorno_e_volatilidade():
    from pfl.dashboard_data import cartao_carta

    c = cartao_carta(
        {
            "product_id": 9,
            "nome": None,
            "raridade": "Rare",
            "image_url": "",
            "url": "https://tcg/9",
            "retorno_acumulado": 0.1,
            "volatilidade": None,
        },
        "BRL",
    )
    assert c.titulo == "**Produto 9**" and c.imagem is None and c.link == "https://tcg/9"
    assert c.variacao.startswith("Retorno acumulado: :green[") and c.precos.endswith("—")


def test_app_mostra_fotos_das_cartas_icones_e_links_sem_rede(tmp_path):
    from streamlit.testing.v1 import AppTest

    silver = silver_sintetica()
    for p in silver.produto:
        if p["product_id"] == 700:
            p["image_url"] = "https://img.example/700.jpg"
    gold = write_local(build_gold(silver, taxa_venda=D("0.15"), repo_root=REPO), tmp_path / "g")
    at = AppTest.from_file(str(REPO / "src" / "pfl" / "dashboard_app.py"), default_timeout=60)
    at.run()
    at.sidebar.text_input[0].set_value(str(gold)).run()
    assert not at.exception
    assert [t.label for t in at.tabs] == [f"Pergunta {i}" for i in range(1, 6)] + ["Carteiras"]
    assert "data:image/png;base64," in at.get("html")[0].proto.body

    imgs = [i for e in at.get("image") for i in e.proto.imgs]
    alts = [i.alt for i in imgs]
    icones = [a for a in alts if a.startswith("Pokébola: ")]
    assert icones == [f"Pokébola: Pergunta {i}" for i in range(1, 6)] + ["Pokébola: Carteiras"]
    fotos = [i for i in imgs if i.alt.startswith("Foto da carta")]
    assert len(fotos) == 3  # carta 700: altas, baixas (só 10 cartas) e Pergunta 5
    assert {i.url for i in fotos} == {"https://img.example/700.jpg"}  # URL repassada, sem fetch

    avisos = [e.value for e in at.info if e.value == IMAGEM_INDISPONIVEL]
    assert len(avisos) == 30 - 3  # 10 + 10 + 10 cartões, só a 700 com foto
    links = {e.proto.url for e in at.get("link_button")}
    assert links == {f"https://tcg/{700 + i}" for i in range(10)}
    fonte = (REPO / "src" / "pfl" / "dashboard_app.py").read_text(encoding="utf-8")
    assert "unsafe_allow_html" not in fonte


# Gráficos temporais (Perguntas 2 e 3, carteiras) -----------------------------------------


def _camadas(g):
    spec = g.chart.to_dict()  # valida contra o schema do Vega-Lite
    marcas = {}
    for camada in spec["layer"]:
        marca = camada["mark"]["type"]
        marcas[marca] = camada
    return spec, marcas


def test_grafico_pergunta2_eixos_lacunas_e_serie_vazia(painel):
    from pfl.dashboard_graficos import CORES, grafico_pergunta2

    rows = painel.pergunta2("USD")
    g = grafico_pergunta2(rows)
    assert g.datas == ["04/12", "05/12", "06/12", "07/12"]
    assert g.datas_sem_medicao == ["05/12", "06/12"]  # sábado e domingo sem preço
    assert g.series_sem_ponto == ["Cartas avulsas (Double Rare+)"]  # cesta vazia
    assert g.dominio_y == (98.0, 112.0)  # 100 a 110 com folga, sem começar em 0
    assert "05/12, 06/12" in g.nota and "Cartas avulsas" in g.nota

    spec, marcas = _camadas(g)
    texto = json.dumps(spec)
    assert "temporal" not in texto and "timeUnit" not in texto  # sem marcas de hora
    linha = marcas["line"]
    assert linha["mark"]["invalid"] == "break-paths-show-domains"  # interrompe na lacuna
    x, y = linha["encoding"]["x"], linha["encoding"]["y"]
    assert x["type"] == "ordinal" and x["title"] == "Data" and x["scale"]["domain"] == g.datas
    assert y["scale"] == {"domain": [98.0, 112.0], "zero": False, "nice": False}
    cor = linha["encoding"]["color"]["scale"]
    assert cor == {"domain": ["Selados", "Cartas avulsas (Double Rare+)"], "range": list(CORES[:2])}
    assert marcas["rule"]["encoding"]["y"]["scale"]["domain"] == [98.0, 112.0]

    # Valores exatamente os da camada de dados; lacunas continuam nulas (nada preenchido).
    valores = {(d["data"], d["serie"]): d["valor"] for d in linha["data"]["values"]}
    assert valores[("04/12", "Selados")] == 100.0
    assert valores[("05/12", "Selados")] is None and valores[("06/12", "Selados")] is None
    assert valores[("07/12", "Selados")] == pytest.approx(rows[-1]["indice_selados"])
    assert all(valores[(d, "Cartas avulsas (Double Rare+)")] is None for d in g.datas)
    pontos = marcas["point"]
    assert pontos["transform"] == [{"filter": "isValid(datum.valor)"}]  # marcador só se medido
    assert pontos["encoding"]["shape"]["scale"]["range"] == ["circle", "square"]


def test_grafico_pergunta3_serie_parcial_e_ptax_repetida():
    from pfl.dashboard_graficos import grafico_pergunta3

    serie = [
        {"data": date(2026, 12, 4), "indice": 100.0, "indice_ptax": 100.0, "ptax_anterior": False},
        {"data": date(2026, 12, 5), "indice": None, "indice_ptax": 100.0, "ptax_anterior": True},
        {"data": date(2026, 12, 7), "indice": 99.6, "indice_ptax": 99.5, "ptax_anterior": False},
        {"data": date(2026, 12, 8), "indice": 101.7, "indice_ptax": 101.4, "ptax_anterior": False},
    ]
    g = grafico_pergunta3(list(reversed(serie)))  # ordem de entrada não importa
    assert g.datas == ["04/12", "05/12", "07/12", "08/12"]
    assert g.datas_sem_medicao == [] and g.series_sem_ponto == []
    colecao = "Coleção PFL (ME02: Phantasmal Flames)"
    assert g.lacunas_por_serie == {colecao: ["05/12"]}
    assert g.repetidos_por_serie == {"PTAX de venda (USD/BRL)": ["05/12"]}
    assert g.dominio_y == (98.0, 103.0)
    assert "05/12, valor da PTAX do dia útil anterior (marcador vazado)" in g.nota

    _, marcas = _camadas(g)
    dados = {(d["data"], d["serie"]): d for d in marcas["point"]["data"]["values"]}
    ptax = dados[("05/12", "PTAX de venda (USD/BRL)")]
    assert ptax["valor"] == 100.0 and ptax["repetido"] and "anterior" in ptax["obs"]
    assert dados[("05/12", colecao)]["valor"] is None
    assert dados[("08/12", colecao)]["valor_txt"] == "101,70"  # tooltip em pt-BR
    fill = marcas["point"]["encoding"]["fillOpacity"]
    assert fill["condition"] == {"test": "datum.repetido", "value": 0} and fill["value"] == 1


def test_grafico_sem_dados_e_periodo_entre_anos():
    from pfl.dashboard_graficos import dominio_y, grafico_pergunta2, rotulos_de_data

    g = grafico_pergunta2([])
    assert g.datas == [] and g.dominio_y == (99.0, 101.0)
    assert g.nota == "Sem pontos no período: Selados, Cartas avulsas (Double Rare+)."
    g.chart.to_dict()  # especificação válida mesmo vazia
    vazio = grafico_pergunta2([{"data": SEX, "indice_selados": None, "indice_cartas": None}])
    assert vazio.series_sem_ponto == ["Selados", "Cartas avulsas (Double Rare+)"]
    assert vazio.datas_sem_medicao == ["04/12"]
    assert dominio_y([120.0, 130.0], 100.0, 1.0) == (95.0, 135.0)  # a base 100 fica visível
    assert rotulos_de_data([date(2026, 12, 31), date(2027, 1, 1)]) == ["31/12/26", "01/01/27"]


def test_grafico_carteiras_cinco_series_e_capital_inicial(painel):
    from pfl.dashboard_graficos import grafico_carteiras

    g = grafico_carteiras(painel.carteiras(D("0.15")))
    lo, hi = g.dominio_y
    assert lo <= 1000.0 <= hi and lo > 0
    _, marcas = _camadas(g)
    nomes = marcas["line"]["encoding"]["color"]["scale"]["domain"]
    assert nomes == ["Selado", "Cesta de raras", "Própria", "Dólar (PTAX)", "CDI"]
    assert marcas["text"]["data"]["values"][0]["rotulo"] == "capital inicial R$ 1.000"


def test_app_usa_os_graficos_diarios():
    fonte = (REPO / "src" / "pfl" / "dashboard_app.py").read_text(encoding="utf-8")
    assert "st.line_chart" not in fonte
    for nome in ("grafico_pergunta2", "grafico_pergunta3", "grafico_carteiras"):
        assert f"{nome}(" in fonte


# Resumo do Índice Base 100 (Pergunta 2) --------------------------------------------------


def test_resumo_indice_base100_com_lacunas_e_serie_vazia(painel):
    from pfl.dashboard_graficos import resumo_indice_base100

    texto = resumo_indice_base100(painel.pergunta2("USD"))
    assert texto.startswith("**Como ler o Índice Base 100**")
    assert "**Selados:** média dos preços dos produtos selados" in texto
    assert "**Cartas avulsas (Double Rare+):** soma dos preços das cartas" in texto
    assert "**100** é o ponto de partida em D0 (04/12)" in texto
    assert "Acima de 100 é ganho acumulado" in texto and "abaixo de 100 é queda" in texto
    assert "Dias sem dado (05/12, 06/12) ficam em branco" in texto
    assert "**Leitura em DN (07/12):**" in texto
    assert "Selados: 110,00 (+10,00% desde D0)" in texto
    # A cesta de cartas não tem valor em DN: nada é buscado em outro dia nem preenchido.
    assert "Cartas avulsas (Double Rare+): sem dado em 07/12, nenhum valor preenchido" in texto


def test_resumo_indice_base100_queda_dn_sem_dado_e_vazio():
    from pfl.dashboard_graficos import resumo_indice_base100

    rows = [
        {"data": SEX, "indice_selados": 100.0, "indice_cartas": 100.0},
        {"data": SAB, "indice_selados": 97.5, "indice_cartas": None},
    ]
    texto = resumo_indice_base100(rows)
    assert "Selados: 97,50 (-2,50% desde D0)" in texto
    assert "Cartas avulsas (Double Rare+): sem dado em 05/12" in texto
    assert "Dias sem dado ficam em branco" in texto  # nenhum dia sem as duas séries
    assert "100,00" not in texto.split("Leitura em DN")[1]  # não volta para o valor de D0
    vazio = resumo_indice_base100([])
    assert "Leitura em DN: sem dados no período." in vazio
    assert "ponto de partida em D0. " in vazio  # sem data de D0 inventada


def test_app_mostra_resumo_base100_na_pergunta2(tmp_path):
    from streamlit.testing.v1 import AppTest

    gold = write_local(
        build_gold(silver_sintetica(), taxa_venda=D("0.15"), repo_root=REPO), tmp_path / "g"
    )
    at = AppTest.from_file(str(REPO / "src" / "pfl" / "dashboard_app.py"), default_timeout=60)
    at.run()
    at.sidebar.text_input[0].set_value(str(gold)).run()
    assert not at.exception
    na_p2 = [m.value for m in at.tabs[1].markdown]
    assert any(v.startswith("**Como ler o Índice Base 100**") for v in na_p2)
    for i in (0, 2, 3, 4, 5):  # só na Pergunta 2
        assert not any("Índice Base 100" in m.value for m in at.tabs[i].markdown)


# Blocos "Como ler" das Perguntas 1, 3, 4, 5 e Carteiras ---------------------------------


def test_resumo_pergunta1_recorte_leitura_e_vazio(painel):
    from pfl.dashboard_resumos import resumo_pergunta1

    texto = resumo_pergunta1(painel.pergunta1("USD"), "USD")
    assert texto.startswith("**Como ler as maiores altas e baixas**")
    assert "acima de US\\$ 1 em D0" in texto and "Valores em US\\$, lidos direto" in texto
    assert "Maior alta: Carta 0 \\(Holofoil\\), +10,00%" in texto
    assert "PTAX de venda do dia" in resumo_pergunta1(painel.pergunta1("BRL"), "BRL")
    vazio = resumo_pergunta1({"valorizaram": [], "desvalorizaram": []}, "BRL")
    assert "nenhuma carta atende ao recorte; sem dado" in vazio and "Maior alta" not in vazio
    ataque = {
        "nome": "[x](javascript:alert(1)) $a$",
        "acabamento": "Holofoil",
        "variacao_pct": None,
    }
    parcial = resumo_pergunta1({"valorizaram": [ataque], "desvalorizaram": []}, "USD")
    assert "\\[x\\]\\(javascript\\:alert\\(1\\)\\) \\$a\\$" in parcial
    assert "variação sem dado" in parcial and "Maior baixa: sem dado" in parcial


def test_resumo_pergunta3_dn_sem_valor_ptax_repetida_e_vazio(painel):
    from pfl.dashboard_resumos import resumo_pergunta3

    texto = resumo_pergunta3(painel.pergunta3("BRL"), "BRL")
    assert texto.startswith("**Como ler a comparação entre coleções**")
    assert "Coleções carregadas: PFL" in texto and "nada é interpolado" in texto
    assert "**Leitura em DN (07/12):**" in texto
    assert "Coleção PFL (ME02: Phantasmal Flames): sem dado em 07/12, nenhum valor" in texto
    assert "PTAX de venda (USD/BRL): 110,00 (+10,00% desde D0)" in texto
    repetida = {
        "colecoes": [{"sigla": "PFL"}],
        "serie": [
            {"data": SEX, "indice": 100.0, "indice_ptax": 100.0, "ptax_anterior": False},
            {"data": SAB, "indice": 98.0, "indice_ptax": 100.0, "ptax_anterior": True},
        ],
    }
    t = resumo_pergunta3(repetida, "USD")
    assert "(-2,00% desde D0)" in t and "valor da PTAX do dia útil anterior" in t
    vazio = resumo_pergunta3({"colecoes": [], "serie": []}, "BRL")
    assert "Coleções carregadas: sem dado" in vazio and "sem dados no período" in vazio


def test_resumo_pergunta4_leitura_e_sem_cartas(painel):
    from pfl.dashboard_resumos import resumo_pergunta4

    q4 = painel.pergunta4("USD")
    texto = resumo_pergunta4(q4, "USD")
    assert texto.startswith("**Como ler a concentração de valor**")
    assert "não entram como zero" in texto
    assert "Valor das cartas: US\\$ 159,50 (10 cartas com preço)" in texto
    assert "Raridade com mais valor: Rare, 100,00% do total" in texto
    assert f"{q4['cartas_para_80pct']} de 10 cartas somam 80% do valor" in texto
    vazio = resumo_pergunta4(
        {
            "colecao": "PFL",
            "total": 0.0,
            "participacao": [],
            "cartas_para_80pct": 0,
            "total_cartas": 0,
        },
        "BRL",
    )
    assert "nenhuma carta com preço em DN; sem dado" in vazio and "R\\$ 0,00" not in vazio


def test_resumo_pergunta5_sem_volatilidade_e_vazio(painel):
    from pfl.dashboard_resumos import resumo_pergunta5

    texto = resumo_pergunta5(painel.pergunta5("USD"), "USD")
    assert texto.startswith("**Como ler retorno × risco**")
    assert "acima de US\\$ 5 em D0" in texto and "não preenchidos" in texto
    assert "**Leitura atual (10 cartas):**" in texto
    assert "+10,00% (volatilidade sem dado)" in texto
    assert "Cartas sem volatilidade (poucos dias com preço): 10" in texto
    sem_retorno = {"cartas": [{"nome": "X", "retorno_acumulado": None, "volatilidade": 0.02}]}
    assert "Maior retorno: sem dado" in resumo_pergunta5(sem_retorno, "BRL")
    vazio = resumo_pergunta5({"cartas": []}, "BRL")
    assert "nenhuma carta atende ao recorte; sem dado" in vazio


def test_resumo_carteiras_cenarios_regras_da_gold_e_lacunas(painel):
    from pfl.dashboard_resumos import resumo_carteiras

    regras = painel.regras_carteiras()
    com = resumo_carteiras(painel.carteiras(D("0.15")), regras, D("0.15"))
    sem = resumo_carteiras(painel.carteiras(D("0")), regras, D("0"))
    assert com.startswith("**Como ler as carteiras**")
    assert "**taxa de venda de 15% (cenário oficial)**" in com
    assert "**sem taxa de venda (sensibilidade 0%)**" in sem
    for texto in (com, sem):
        assert "unidades inteiras" in texto and "caixa rendendo CDI" in texto
        assert "Dólar e CDI não pagam taxa" in texto
    # Regras citadas da dim_carteira, na ordem das séries do gráfico.
    assert "    - Selado: booster box 654137 em unidades inteiras; ADR\\-008;" in sem
    assert "    - CDI: R\\$ 1\\.000 rendendo 100% do CDI em dias úteis" in sem
    assert sem.index("- Selado:") < sem.index("- Cesta de raras:") < sem.index("- CDI:")
    assert "**Leitura em DN (07/12):**" in sem
    assert "Selado: R\\$ 1.169,25, +16,93% desde D0" in sem
    assert "Própria: R\\$ 1.080,00, +8,00% desde D0 (algum preço repete" in sem
    # Carteira sem linha em DN e cenário sem dados: dito explicitamente, nada preenchido.
    so_cdi = [r for r in painel.carteiras(D("0")) if r["carteira"] == "cdi"]
    parcial = resumo_carteiras(so_cdi, [], D("0"))
    assert "Selado: sem dado em 07/12, nenhum valor preenchido" in parcial
    assert "Regras (da gold)" not in parcial
    assert "sem dados neste cenário" in resumo_carteiras([], regras, D("0.15"))


def test_app_tem_bloco_como_ler_em_todas_as_abas(tmp_path):
    from streamlit.testing.v1 import AppTest

    gold = write_local(
        build_gold(silver_sintetica(), taxa_venda=D("0.15"), repo_root=REPO), tmp_path / "g"
    )
    at = AppTest.from_file(str(REPO / "src" / "pfl" / "dashboard_app.py"), default_timeout=60)
    at.run()
    at.sidebar.text_input[0].set_value(str(gold)).run()
    assert not at.exception
    titulos = [
        "**Como ler as maiores altas e baixas**",
        "**Como ler o Índice Base 100**",
        "**Como ler a comparação entre coleções**",
        "**Como ler a concentração de valor**",
        "**Como ler retorno × risco**",
        "**Como ler as carteiras**",
    ]
    for aba, titulo in zip(at.tabs, titulos, strict=True):
        blocos = [m.value for m in aba.markdown if m.value.startswith("**Como ler")]
        assert len(blocos) == 1 and blocos[0].startswith(titulo)
    assert "taxa de venda de 15%" in [m.value for m in at.tabs[5].markdown][-1]
    at.sidebar.radio[1].set_value("0.0").run()  # troca o cenário das carteiras
    assert "sensibilidade 0%" in [m.value for m in at.tabs[5].markdown][-1]


def _rodar_app_e_recarregar_dados(app: Path, gold: Path):
    """Abre o app, recarrega `pfl.dashboard_data` e tira o método novo da classe antiga.

    Reproduz o Streamlit aberto enquanto o código muda: o objeto em cache é da classe
    antiga, que não tem `regras_carteiras`.
    """
    import importlib

    from streamlit.testing.v1 import AppTest

    import pfl.dashboard_data as dados

    at = AppTest.from_file(str(app), default_timeout=60)
    at.run()
    at.sidebar.text_input[0].set_value(str(gold)).run()
    assert not at.exception
    antiga = dados.Painel
    metodo = antiga.regras_carteiras
    importlib.reload(dados)
    del antiga.regras_carteiras
    try:
        at.run()  # mesma sessão, mesmo cache
    finally:
        antiga.regras_carteiras = metodo
        importlib.reload(dados)
    return at


def test_cache_do_painel_muda_com_a_versao_da_classe(tmp_path):
    """Regressão: AttributeError 'Painel' object has no attribute 'regras_carteiras'."""
    gold = write_local(
        build_gold(silver_sintetica(), taxa_venda=D("0.15"), repo_root=REPO), tmp_path / "g"
    )
    at = _rodar_app_e_recarregar_dados(REPO / "src" / "pfl" / "dashboard_app.py", gold)
    assert not at.exception
    assert any(m.value.startswith("**Como ler as carteiras**") for m in at.tabs[5].markdown)


def test_percentual_que_arredonda_para_zero_nao_mostra_menos_zero():
    from pfl.dashboard_data import formatar_pct_sem_sinal
    from pfl.dashboard_graficos import resumo_indice_base100

    assert formatar_pct(D("-0.00001")) == "0,00%" and formatar_pct(D("0.00004")) == "0,00%"
    assert formatar_pct(D("-0.0151")) == "-1,51%"
    assert formatar_pct_sem_sinal(0.0) == "0,00%" and formatar_pct_sem_sinal(0.0298) == "2,98%"
    assert formatar_pct_sem_sinal(None) == "—"
    rows = [
        {"data": SEX, "indice_selados": 100.0, "indice_cartas": 100.0},
        {"data": SEG, "indice_selados": 99.9999, "indice_cartas": 99.9},
    ]
    texto = resumo_indice_base100(rows)
    assert "Selados: 100,00 (0,00% desde D0)" in texto and "-0,00%" not in texto
    assert "Cartas avulsas (Double Rare+): 99,90 (-0,10% desde D0)" in texto
