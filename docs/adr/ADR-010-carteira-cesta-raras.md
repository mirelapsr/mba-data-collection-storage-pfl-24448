# ADR-010: Composição da carteira `cesta_raras`

**Status:** Aprovado (regra [D] P08 da T-06, formalizada a pedido da aluna em 2026-12-12; registro em docs/prompts.md, Etapa 6, ADR-010 e gates da Gold)

**Data:** 2026-12-12

**Requisitos:** RF-15 (CA-15.1, CA-15.4, CA-15.5), RF-17, RF-18; plano §4.5, E21; tarefas T-30 e T-41.

## Contexto

A carteira `cesta_raras` foi decidida na T-06 ([D] L10, P08): R$ 100,00 em cada uma das 10 cartas de maior `market_price` em D0. O plano (§4.5, E21) previa registrar essa regra no ADR-010, com o desempate e a definição de "carta". O código está em `alocar_cesta_raras` (`src/pfl/carteiras.py`) desde o commit `c52a95b`. Este ADR formaliza a regra e a aplica aos dados reais.

## Decisão

1. **Universo elegível em D0:** pares `productId` + `subTypeName` da coleção PFL (`group_id = 24448`).
   - Só cartas (`tipo_produto = carta`, ou seja, com `Rarity` preenchida). Ficam de fora os **selados** e os **Code Cards** (`Rarity == "Code Card"`, [F] F16).
   - Exige-se `market_price` válido em D0 (não nulo e maior que zero) e PTAX de venda disponível para D0.
2. **Seleção:** as **10** de maior `market_price` em USD em D0. Em empate, vence o menor `productId` e depois o menor `subTypeName` (determinístico, RNF-05). Cada acabamento de uma mesma carta conta como um par separado.
3. **Compra em D0:** **R$ 100,00 por par**, em `floor(100 / preço_BRL)` unidades inteiras, sendo `preço_BRL = market_price × PTAX de venda de D0`, sem taxa de compra ([D] P09, P10). Um par mais caro que R$ 100,00 recebe 0 unidades, e os R$ 100,00 dele vão para o caixa (CA-15.5).
4. **Caixa:** `1000 − Σ custos` rende 100% do CDI, composto só nos dias com taxa publicada (dias úteis, [D] L18).
5. **Sem rebalanceamento:** a composição de D0 não muda até DN, sem vendas nem compras intermediárias.
6. **Avaliação e liquidação** pelas regras da turma:
   - valor diário = `unidades × market_price × (1 − taxa_venda) × PTAX de compra`;
   - item sem preço no dia usa o último preço observado, com a marca `carry_forward` ([D] P06);
   - cenários `taxa_venda = SALE_FEE_RATE` (oficial 0,15) e 0,0 (RF-17).
7. **Publicação:** a série diária entra no contrato `gold_turma/carteira/group_id=24448/carteira.parquet` (RF-18), com `carteira = 'cesta_raras'` e o cenário oficial `taxa_venda = 0.15`. O cenário 0,0 fica na `gold/` da aluna e no dashboard.
8. Com menos de 10 cartas elegíveis em D0, a execução falha com mensagem explícita, sem completar a cesta com outra regra.

## Aplicação em D0 = 2026-12-04

Silver build `2261a0d53a06fa61`; PTAX de Fechamento de 04/12 (venda 5,6934). Os 4 Code Cards e os selados ficaram fora.

| # | Carta | productId | Raridade | US$ | R$ em D0 | Unidades | Custo (R$) |
|---|---|---|---|---|---|---|---|
| 1 | Mega Charizard X ex 125/094 | 662184 | Special Illustration Rare | 526,29 | 2.996,379486 | 0 | 0,00 |
| 2 | Mega Charizard X ex 130/094 | 662185 | Mega Hyper Rare | 175,76 | 1.000,671984 | 0 | 0,00 |
| 3 | Mega Charizard X ex 109/094 | 662183 | Ultra Rare | 20,53 | 116,885502 | 0 | 0,00 |
| 4 | Mega Sharpedo ex 127/094 | 662193 | Special Illustration Rare | 16,62 | 94,624308 | 1 | 94,624308 |
| 5 | Dawn 129/094 | 662150 | Special Illustration Rare | 15,27 | 86,938218 | 1 | 86,938218 |
| 6 | Meowth | 662195 | Illustration Rare | 13,78 | 78,455052 | 1 | 78,455052 |
| 7 | Mega Lopunny ex 128/094 | 662190 | Special Illustration Rare | 11,73 | 66,783582 | 1 | 66,783582 |
| 8 | Piplup 098/094 | 662215 | Illustration Rare | 11,71 | 66,669714 | 1 | 66,669714 |
| 9 | Rotom ex 126/094 | 662222 | Special Illustration Rare | 10,82 | 61,602588 | 1 | 61,602588 |
| 10 | Wigglytuff 105/094 | 662240 | Illustration Rare | 5,20 | 29,605680 | 3 | 88,817040 |

Todos os pares são `Holofoil`. O 11º par seria a Dawn 118/094 (`662149`, US$ 4,83), fora do corte.

- **Investido em cartas:** R$ 543,890502.
- **Caixa inicial:** **R$ 456,109498**, rendendo CDI.
- **Consequência da regra:** as 3 cartas mais caras custam mais que R$ 100,00 em D0 e recebem 0 unidades. A regra não olha o futuro e não redistribui esses valores.

## Consequências

- A cesta é reproduzível a partir da silver: a mesma silver e o mesmo D0 geram a mesma composição.
- Sem rebalanceamento, o retorno reflete só a variação dos preços das cartas compradas e o CDI do caixa.
- Uma parte grande do capital fica em caixa quando as cartas do topo custam mais que R$ 100. Isso reduz a exposição às cartas mais valiosas da coleção.
- Mudar o tamanho da cesta, o valor por carta ou o tratamento das cartas acima de R$ 100 exige um novo ADR.

## Alternativas consideradas

- **Pesos proporcionais ao preço:** descartados. A P08 fixa R$ 100 por carta.
- **Pular as cartas acima de R$ 100 e seguir para a próxima da lista:** descartada. Mudaria o critério "10 de maior `market_price`" decidido na P08.
- **Rebalanceamento periódico:** descartado ([D] P08).

## Verificação

- `tests/test_carteiras.py`:
  - `test_cesta_raras_dez_maiores_r100_cada`: CA-15.5 (R$ 30 → 3 unidades e R$ 10 de caixa; R$ 150 → 0 unidades e R$ 100 de caixa), desempate por `productId`, exclusão de selado e de Code Card;
  - `test_cesta_raras_exige_dez_cartas`;
  - valor de R$ 1.000,00 em D0 (CA-15.1);
  - taxa e cenários (CA-17.1, CA-17.2);
  - contrato `gold_turma` (RF-18).
- `uv run python -m pfl build-gold` gera `fato_alocacao` com a composição acima.
