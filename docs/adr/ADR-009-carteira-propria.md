# ADR-009: Estratégia da carteira `propria` (cartas prioridade da PFL)

**Status:** Aprovado (estratégia definida pela aluna em 2026-12-08; registro em docs/prompts.md, Etapa 6, Bloco 2)

**Data:** 2026-12-08

**Requisitos:** RF-15, RF-16 (CA-16.1, CA-16.2), OBJ-03; plano §4.5, E21; tarefas T-31 a T-33.

## Contexto

A carteira `propria` é a estratégia livre da aluna. A spec (RF-16) exige que ela esteja registrada em ADR **antes** do primeiro cálculo automatizado. Sem o ADR, o simulador marca a carteira como "bloqueada: ADR ausente". O commit deste ADR precisa vir antes do commit que implementa a estratégia (CA-16.2).

A aluna escolheu concentrar o capital nas **cartas prioridade** da coleção ME02: Phantasmal Flames, as cartas de destaque que ela quer acompanhar.

## Decisão

1. **Lista fixa de cartas prioridade**, nesta ordem:

| # | Carta | Número |
|---|---|---|
| 1 | Mega Charizard X ex | 125/094 |
| 2 | Mega Charizard X ex | 130/094 |
| 3 | Mega Charizard X ex | 109/094 |
| 4 | Toxtricity | 103/094 |
| 5 | Nymble | 096/094 |
| 6 | Zacian | 100/094 |

2. **Mapeamento pelos dados reais da PFL em D0:** cada carta é localizada na silver pelo número impresso (`numero`) e pelo início do nome (`nome` começa com o nome da carta).
   - Ficam de fora Code Cards e selados (`tipo_produto = carta`).
   - Exige-se `market_price` válido em D0 (não nulo e maior que zero) e PTAX de venda disponível.
3. **Variações e acabamentos:** se uma carta tiver mais de um par `productId` + `subTypeName` elegível, vale um só: o primeiro por `productId` e depois `subTypeName` crescentes (determinístico, RNF-05).
4. **Cota igual:** o capital de R$ 1.000,00 é dividido igualmente entre as N cartas elegíveis. A cota é `1000 / N` truncada no centavo.
5. **Compra em D0:** em cada carta, `floor(cota / preço_BRL)` unidades inteiras, sendo `preço_BRL = market_price × PTAX de venda de D0`, sem taxa de compra ([D] P09, P10). Uma carta mais cara que a cota recebe 0 unidades, e a cota inteira dela vai para o caixa.
6. **Caixa:** `1000 − Σ custos` (sobras das cotas e o resto do truncamento) rende 100% do CDI nos dias úteis com taxa publicada ([D] L18).
7. **Sem rebalanceamento** e sem novas compras até DN.
8. **Avaliação e liquidação** pelas regras da turma:
   - valor diário = `unidades × market_price × (1 − taxa_venda) × PTAX de compra`;
   - item sem preço no dia usa o último preço observado, com a marca `carry_forward` ([D] P06);
   - dois cenários de taxa de venda: `SALE_FEE_RATE` (oficial 0,15) e 0,0 ([D] P09, RF-17).
9. Uma carta da lista sem preço válido em D0 fica fora de N. Isso aparece no `detalhe` da carteira. Se nenhuma for elegível, a execução falha com mensagem explícita.

## Aplicação em D0 = 2026-12-04

Silver build `2261a0d53a06fa61`; PTAX de Fechamento de 04/12 (venda 5,6934). As 6 cartas foram mapeadas, cada uma com um único acabamento (`Holofoil`) e nenhuma é Code Card, portanto **N = 6** e a cota é **R$ 166,66**.

| Carta | productId | US$ | R$ em D0 | Unidades | Custo (R$) |
|---|---|---|---|---|---|
| Mega Charizard X ex 125/094 | 662184 | 526,29 | 2.996,379486 | 0 | 0,00 |
| Mega Charizard X ex 130/094 | 662185 | 175,76 | 1.000,671984 | 0 | 0,00 |
| Mega Charizard X ex 109/094 | 662183 | 20,53 | 116,885502 | 1 | 116,885502 |
| Toxtricity 103/094 | 662235 | 1,64 | 9,337176 | 17 | 158,731992 |
| Nymble 096/094 | 662204 | 1,21 | 6,889014 | 24 | 165,336336 |
| Zacian 100/094 | 662245 | 3,41 | 19,414494 | 8 | 155,315952 |

- **Investido em cartas:** R$ 596,269782.
- **Caixa inicial:** **R$ 403,730218**, rendendo CDI.
- **Atenção (consequência da regra aprovada):** as duas cartas mais valiosas (125/094 e 130/094) custam mais que a cota em D0 e recebem 0 unidades. Cerca de 40% da carteira começa em caixa.

## Consequências

- A carteira é reproduzível a partir da silver, sem escolha manual: a mesma silver e o mesmo D0 geram a mesma composição.
- A carteira reflete a preferência por cartas específicas da coleção, não um critério de mercado. Ela se sobrepõe à `cesta_raras` nas cartas de Charizard.
- Mudar a lista de cartas, a cota ou a regra de cartas acima da cota exige um novo ADR.

## Alternativas consideradas

- **Pesos proporcionais ao preço:** descartados, porque concentrariam quase tudo na 125/094 e a carteira dependeria de uma carta só.
- **Redistribuir a cota das cartas caras entre as que cabem:** possível em um ADR futuro. Não faz parte da regra aprovada.
- **Rebalanceamento periódico:** descartado para manter a regra simples e comparável à `cesta_raras`, também sem rebalanceamento.

## Verificação

- `tests/test_carteiras.py`:
  - sem ADR-009, a `propria` fica "bloqueada: ADR ausente" e as outras 4 carteiras são simuladas (CA-16.1);
  - com o ADR, o mapeamento, a cota truncada, as unidades inteiras, o desempate de acabamentos e a exclusão de Code Card e de preço nulo seguem este ADR;
  - o valor em D0 é R$ 1.000,00 (custo + caixa).
- CA-16.2: `git log --oneline -- docs/adr/ADR-009* src/pfl/carteiras.py` precisa mostrar o commit deste ADR antes do commit da implementação.
