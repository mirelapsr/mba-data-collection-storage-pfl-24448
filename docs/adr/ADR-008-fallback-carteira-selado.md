# ADR-008: Fallback da carteira `selado`

**Status:** Aprovado (regra definida pela aluna em 2026-12-08; registro em docs/prompts.md, Etapa 6, Bloco 2)

**Data:** 2026-12-08

**Requisitos:** RF-15 (CA-15.2, CA-15.3); plano §4.5, E21, RT-13; tarefa T-29.

## Contexto

A regra principal da carteira `selado` compra **booster box em unidades inteiras** no D0, pelo preço convertido para BRL (`market_price × PTAX de venda`, [D] P09, P10). A booster box da coleção é o `productId 654137` "Phantasmal Flames Booster Box" ([F] L20, docs/fontes.md §1.5).

A spec (CA-15.3) exige um fallback documentado em ADR quando a booster box não tem preço válido em D0 ou quando R$ 1.000,00 não compram nem uma unidade. Sem este ADR, a simulação falha com a mensagem "fallback requer ADR-008". Isso aconteceu na primeira execução do `build-gold` sobre os dados reais, antes deste arquivo existir.

**Dados reais em D0 = 2026-12-04** (silver build `2261a0d53a06fa61`, partição `preco_diario/…/data=2026-12-04`; PTAX de Fechamento de 04/12, venda 5,6934):

| productId | Produto | `market_price` (US$) | Preço em D0 (R$) |
|---|---|---|---|
| 654137 | Phantasmal Flames Booster Box | 369,16 | 2.101,775544 |

A booster box custa **R$ 2.101,78, acima dos R$ 1.000,00 iniciais**. A regra principal compraria 0 unidades.

## Decisão

Quando a booster box não tem preço válido em D0 ou custa mais de R$ 1.000,00, a carteira `selado` compra o **produto selado elegível de maior valor que caiba no orçamento em D0**:

1. **Elegíveis:** produtos da coleção com `tipo_produto = selado` (sem raridade, portanto sem cartas e sem Code Card), com `market_price` válido em D0 (não nulo e maior que zero) e preço em BRL ≤ R$ 1.000,00.
2. **Escolha:** o elegível de maior preço em BRL em D0. Em empate, vence o menor `productId` e depois o menor `subTypeName`, para a escolha ser determinística (RNF-05).
3. **Compra:** `floor(1000 / preço_BRL)` unidades inteiras, pela PTAX de venda de D0, sem taxa.
4. **Sobra:** vai para o caixa e rende 100% do CDI nos dias com taxa publicada ([D] L18).
5. **Sem rebalanceamento:** a composição não muda até DN. A avaliação diária e a taxa de venda seguem as regras comuns: `unidades × market_price × (1 − taxa_venda) × PTAX de compra`, com o último preço observado (carry-forward) quando faltar preço no dia ([D] P06, P09).
6. **Marca:** o resultado registra `fallback_usado = true` (`dim_carteira` e `fato_carteira_diaria`).
7. Se nenhum selado for elegível, a execução falha com mensagem explícita. Nenhuma outra regra é inventada.

## Aplicação em D0 = 2026-12-04

Os selados com preço em BRL ≤ R$ 1.000,00 em D0, do maior para o menor (os 5 primeiros):

| productId | Produto | US$ | R$ em D0 |
|---|---|---|---|
| **654136** | **Phantasmal Flames Elite Trainer Box** | **149,12** | **848,999808** |
| 654160 | Phantasmal Flames Booster Bundle | 78,35 | 446,08 |
| 662725 | Phantasmal Flames Build & Battle Box | 64,88 | 369,39 |
| 664903 | Phantasmal Flames Sleeved Booster Pack Art Bundle [Set of 4] | 55,29 | 314,79 |
| 654174 | Phantasmal Flames Booster Pack Art Bundle [Set of 4] | 46,93 | 267,19 |

- Ficaram fora pelo orçamento os cases, a Build & Battle Box Display, a Booster Box (R$ 2.101,78) e a Pokemon Center Elite Trainer Box (R$ 1.341,93). Ficou fora por preço nulo o `685215` (3-Pack Blister Case).
- **Escolhido:** `654136` Elite Trainer Box, acabamento `Normal`.
- **Compra:** `floor(1000 / 848,999808)` = **1 unidade**, custo R$ 848,999808.
- **Caixa inicial:** **R$ 151,000192**, rendendo CDI.

## Consequências

- A carteira `selado` passa a ter resultado. Ela deixa de representar a booster box e representa o selado mais caro acessível com R$ 1.000,00. O painel mostra a marca de fallback.
- A carteira concentra o risco num único item.
- Se a booster box ficar ≤ R$ 1.000,00 num D0 futuro (outra execução com `--d0`), a regra principal volta a valer sem mudar código.

## Alternativas consideradas

- **Fração de booster box:** descartada, porque a spec exige unidades inteiras (CA-15.2).
- **100% em caixa (CDI):** descartada, porque a carteira duplicaria a `cdi` e perderia o sentido de exposição a selados.
- **Vários selados até esgotar o orçamento:** descartada nesta etapa, porque a regra pedida usa um único produto, o de maior valor, e é mais simples de auditar.

## Verificação

- `tests/test_carteiras.py`:
  - X = 300 gera 3 unidades e caixa de 100 (CA-15.2);
  - X = 1.200 sem ADR-008 falha com "fallback requer ADR-008" (CA-15.3);
  - com ADR-008, o fallback escolhe o selado elegível de maior valor e marca `fallback_usado`;
  - teste do desempate.
- `uv run python -m pfl build-gold` mostra `selado: ok; caixa D0 R$ 151,00; fallback=True`.
