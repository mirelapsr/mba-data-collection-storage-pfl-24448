"""Blocos "Como ler" das visões do dashboard (Perguntas 1, 3, 4 e 5 e Carteiras).

Mesmo estilo do bloco da Pergunta 2 (`dashboard_graficos.resumo_indice_base100`): um
Markdown curto com o que a visão mede, os filtros e as regras que valem ali e a leitura do
último dia ou do estado atual.

Regras:
- o texto é montado só com o que a visão já carregou de `pfl.dashboard_data`: nenhuma
  métrica é recalculada;
- falta de dado vira uma frase explícita ("sem dado em DN"), nunca um valor;
- todo texto vindo da gold (nomes, regras, detalhes) passa por `escapar_markdown`, e valores
  em moeda escapam o `$` para o Streamlit não abrir fórmula.
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from pfl import SET_CODE
from pfl.dashboard_data import (
    escapar_markdown,
    formatar_moeda,
    formatar_pct,
    formatar_pct_sem_sinal,
)
from pfl.dashboard_graficos import (
    SERIES_CARTEIRAS,
    SERIES_P3,
    _fmt_indice,
    _fmt_variacao,
    _numero,
    rotulos_de_data,
)

SEM_DADO = "sem dado"


def _moeda(valor: Any, moeda: str) -> str:
    return formatar_moeda(valor, moeda).replace("$", "\\$")


def _carta(r: dict[str, Any]) -> str:
    nome = r.get("nome") or f"Produto {r.get('product_id')}"
    acab = f" ({r['acabamento']})" if r.get("acabamento") else ""
    return escapar_markdown(f"{nome}{acab}")


def _conversao(moeda: str) -> str:
    if moeda == "BRL":
        return (
            "Valores em R\\$: preço em US\\$ do TCGplayer convertido pela PTAX de venda do dia "
            "(nos dias sem boletim, a do dia útil anterior, como na gold)."
        )
    return "Valores em US\\$, lidos direto do TCGplayer (sem conversão)."


# Pergunta 1 -----------------------------------------------------------------------------


def resumo_pergunta1(q1: dict[str, list[dict[str, Any]]], moeda: str) -> str:
    altas, baixas = q1.get("valorizaram") or [], q1.get("desvalorizaram") or []
    linhas = [
        "**Como ler as maiores altas e baixas**",
        "",
        "- Mede a variação percentual de cada carta (por acabamento) entre D0 e DN.",
        "- Recorte: só cartas com market_price acima de US\\$ 1 em D0. O corte é sempre em "
        "US\\$, qualquer que seja a moeda exibida.",
        f"- {_conversao(moeda)}",
        "- Só entram cartas com preço em D0 e em DN: nenhuma carta é completada.",
    ]
    if not altas and not baixas:
        linhas.append("- **Leitura em DN:** nenhuma carta atende ao recorte; sem dado.")
        return "\n".join(linhas)
    linhas.append("- **Leitura em DN:**")
    for rotulo, rows in (("Maior alta", altas), ("Maior baixa", baixas)):
        if not rows:
            linhas.append(f"    - {rotulo}: {SEM_DADO}")
            continue
        r = rows[0]
        var = r.get("variacao_pct")
        texto = "variação sem dado" if var is None else formatar_pct(var)
        linhas.append(f"    - {rotulo}: {_carta(r)}, {texto}")
    return "\n".join(linhas)


# Pergunta 3 -----------------------------------------------------------------------------


def resumo_pergunta3(q3: dict[str, Any], moeda: str) -> str:
    serie = sorted(q3.get("serie") or [], key=lambda r: r["data"])
    rotulos = rotulos_de_data([r["data"] for r in serie])
    d0 = f" ({rotulos[0]})" if rotulos else ""
    colecoes = ", ".join(escapar_markdown(c.get("sigla")) for c in q3.get("colecoes") or [])
    linhas = [
        "**Como ler a comparação entre coleções**",
        "",
        "- Mede o valor de cada coleção (soma de 1 exemplar de cada carta) em índice base 100 "
        f"a partir de D0{d0}, ao lado da PTAX de venda também em base 100.",
        f"- {_conversao(moeda)}",
        f"- Coleções carregadas: {colecoes or SEM_DADO}. As dos colegas ainda não entram.",
        "- Dias sem dado ficam em branco (linha interrompida): nada é interpolado.",
    ]
    if not serie:
        linhas.append("- **Leitura em DN:** sem dados no período.")
        return "\n".join(linhas)
    dn, ultimo = rotulos[-1], serie[-1]
    linhas.append(f"- **Leitura em DN ({dn}):**")
    for s in SERIES_P3:
        v = _numero(ultimo.get(s.coluna))
        if v is None:
            linhas.append(f"    - {s.rotulo}: {SEM_DADO} em {dn}, nenhum valor preenchido")
            continue
        extra = ""
        if s.coluna_repetido and ultimo.get(s.coluna_repetido):
            extra = f"; {s.aviso_repetido}"
        linhas.append(f"    - {s.rotulo}: {_fmt_indice(v)} ({_fmt_variacao(v)} desde D0{extra})")
    return "\n".join(linhas)


# Pergunta 4 -----------------------------------------------------------------------------


def resumo_pergunta4(q4: dict[str, Any], moeda: str) -> str:
    linhas = [
        "**Como ler a concentração de valor**",
        "",
        "- Mede a participação de cada raridade no valor das cartas no último dia com preço "
        "(DN) e quantas cartas, das mais caras para as mais baratas, somam 80% desse valor.",
        f"- Coleção: {escapar_markdown(q4.get('colecao') or SET_CODE)}. "
        "As coleções dos colegas ainda não entram.",
        f"- {_conversao(moeda)}",
        "- Cartas sem preço em DN ficam fora da conta (não entram como zero).",
    ]
    n = q4.get("total_cartas") or 0
    participacao = [r for r in q4.get("participacao") or [] if r.get("participacao") is not None]
    if not n or not participacao:
        linhas.append("- **Leitura em DN:** nenhuma carta com preço em DN; sem dado.")
        return "\n".join(linhas)
    maior = participacao[0]
    linhas += [
        "- **Leitura em DN:**",
        f"    - Valor das cartas: {_moeda(q4.get('total'), moeda)} ({n} cartas com preço)",
        f"    - Raridade com mais valor: {escapar_markdown(maior.get('raridade') or SEM_DADO)}, "
        f"{formatar_pct_sem_sinal(maior['participacao'])} do total",
        f"    - {q4.get('cartas_para_80pct')} de {n} cartas somam 80% do valor",
    ]
    return "\n".join(linhas)


# Pergunta 5 -----------------------------------------------------------------------------


def resumo_pergunta5(q5: dict[str, Any], moeda: str) -> str:
    cartas = q5.get("cartas") or []
    linhas = [
        "**Como ler retorno × risco**",
        "",
        "- Retorno acumulado: último preço observado ÷ preço em D0 − 1. Risco (volatilidade): "
        "desvio-padrão dos retornos diários.",
        "- Recorte: só cartas com market_price acima de US\\$ 5 em D0 (corte sempre em US\\$).",
        f"- {_conversao(moeda)}",
        "- Os retornos diários usam só os dias com preço: dias sem dado são pulados, não "
        "preenchidos. Com menos de 2 retornos, a volatilidade fica sem dado.",
    ]
    if not cartas:
        linhas.append("- **Leitura atual:** nenhuma carta atende ao recorte; sem dado.")
        return "\n".join(linhas)
    com_retorno = [r for r in cartas if r.get("retorno_acumulado") is not None]
    sem_vol = sum(1 for r in cartas if r.get("volatilidade") is None)
    linhas.append(f"- **Leitura atual ({len(cartas)} cartas):**")
    if com_retorno:
        r = max(com_retorno, key=lambda c: c["retorno_acumulado"])
        vol = r.get("volatilidade")
        vol_txt = SEM_DADO if vol is None else formatar_pct_sem_sinal(vol)
        linhas.append(
            f"    - Maior retorno: {_carta(r)}, {formatar_pct(r['retorno_acumulado'])} "
            f"(volatilidade {vol_txt})"
        )
    else:
        linhas.append(f"    - Maior retorno: {SEM_DADO}")
    linhas.append(f"    - Cartas sem volatilidade (poucos dias com preço): {sem_vol}")
    return "\n".join(linhas)


# Carteiras ------------------------------------------------------------------------------


def resumo_carteiras(
    rows: Sequence[dict[str, Any]], regras: Sequence[dict[str, Any]], taxa_venda: Decimal
) -> str:
    rotulo = {s.coluna: s.rotulo for s in SERIES_CARTEIRAS}
    ordem = [s.coluna for s in SERIES_CARTEIRAS]
    cenario = (
        "taxa de venda de 15% (cenário oficial)"
        if Decimal(taxa_venda) > 0
        else "sem taxa de venda (sensibilidade 0%)"
    )
    linhas = [
        "**Como ler as carteiras**",
        "",
        "- Cada carteira recebe R\\$ 1.000 em D0; a linha mostra o valor de liquidação em R\\$ "
        "a cada dia.",
        f"- Cenário exibido: **{cenario}**. A taxa incide só sobre a venda de cartas e selados; "
        "Dólar e CDI não pagam taxa.",
        "- Cartas e selados são comprados em unidades inteiras; o que não é alocado fica em "
        "caixa rendendo CDI.",
    ]
    por_carteira = {r.get("carteira"): r for r in regras}
    if por_carteira:
        linhas.append("- **Regras (da gold):**")
        for c in sorted(por_carteira, key=lambda k: ordem.index(k) if k in ordem else len(ordem)):
            r = por_carteira[c]
            partes = [escapar_markdown(r.get("regra") or SEM_DADO)]
            if r.get("adr"):
                partes.append(escapar_markdown(r["adr"]))
            if r.get("caixa_inicial_brl") is not None:
                partes.append(f"caixa inicial {_moeda(r['caixa_inicial_brl'], 'BRL')}")
            if r.get("detalhe"):
                partes.append(escapar_markdown(r["detalhe"]))
            nome = escapar_markdown(rotulo.get(c, c))
            linhas.append(f"    - {nome}: {'; '.join(partes)}")
    if not rows:
        linhas.append("- **Leitura em DN:** sem dados neste cenário.")
        return "\n".join(linhas)
    dn = max(r["data"] for r in rows)
    (dn_txt,) = rotulos_de_data([dn])
    no_dn = {r["carteira"]: r for r in rows if r["data"] == dn}
    linhas.append(f"- **Leitura em DN ({dn_txt}):**")
    for c in ordem:
        r = no_dn.get(c)
        if r is None or r.get("valor_brl") is None:
            linhas.append(f"    - {rotulo[c]}: {SEM_DADO} em {dn_txt}, nenhum valor preenchido")
            continue
        avisos = [
            texto
            for campo, texto in (
                ("carry_forward", "algum preço repete o último dia observado"),
                ("ptax_anterior", "PTAX do dia útil anterior"),
                ("cdi_pendente", "CDI do dia ainda pendente"),
            )
            if r.get(campo)
        ]
        extra = f" ({'; '.join(avisos)})" if avisos else ""
        linhas.append(
            f"    - {rotulo[c]}: {_moeda(r['valor_brl'], 'BRL')}, "
            f"{formatar_pct(r.get('retorno_acumulado'))} desde D0{extra}"
        )
    return "\n".join(linhas)
