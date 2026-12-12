# Especificação de requisitos: projeto PFL 24448

> Coleção: **ME02: Phantasmal Flames**. `groupId = 24448`. Sigla **PFL**.
> Etapa 3 do SDD. Fontes: [AGENTS.md](../AGENTS.md), [docs/00_persona.md](../docs/00_persona.md) e [docs/01_objetivos_negocio.md](../docs/01_objetivos_negocio.md).
> Este documento define **o quê** o sistema deve fazer e com que qualidade. **Como** fazer (arquitetura, C4, bibliotecas, nomes de tabelas e módulos) fica para o `specs/plan.md` (Etapa 4).
> Convenções do texto: **[F]** marca fato com origem, **[D]** marca decisão consolidada na T-06 (origem: diretrizes da disciplina consolidadas pela aluna em 2026-12-05, registro em [docs/prompts.md](../docs/prompts.md)), **[H]** marca `hipótese, validação pendente` e **[L]** marca `LACUNA`.
> **Revisão T-07 (2026-12-05):** as lacunas e hipóteses respondidas na T-06 foram incorporadas ao texto e movidas para a §4. Continua aberto, por decisão, **apenas o ADR-009** (carteira `propria`). A §4.4 lista o que ainda depende de dado ou de ADR sem bloquear a `silver/`.
> **Revisão de 2026-12-08:** ADR-008 (fallback do `selado`) e ADR-009 (carteira `propria`) escritos e aprovados pela aluna ([docs/adr/](../docs/adr/)). Nenhum ADR de carteira continua aberto. **2026-12-12:** a regra da `cesta_raras` ([D] P08) foi formalizada no [ADR-010](../docs/adr/ADR-010-carteira-cesta-raras.md).

---

## 0. Glossário

| Termo | Significado nesta spec |
|---|---|
| **D** | Data da coleta: data civil da execução no fuso **America/Sao_Paulo (UTC−3)** [D] L13. É a partição `dt=` de `raw/` |
| **Data de referência** | Data de negócio de um registro. No TCGCSV é a data (UTC) do build servido no momento da coleta, que pode ser anterior a D (P23). Na PTAX e no CDI é a data do boletim ou da taxa |
| **D0** | Primeiro dia de coleta ativa registrado na série do data lake: a menor data de referência com preços TCGCSV válidos na `silver/` [D] L9. Com os dados atuais, **D0 = 2026-12-04** (data de negócio do build contido em `dt=2026-12-05`), confirmado pela aluna em 2026-12-05 |
| **DN** | Último dia com dados coletados disponíveis no momento da consulta ao dashboard [D] L14 |
| **Execução** | Uma rodada do coletor para uma fonte e uma data D |
| **Boletim PTAX** | Cotação USD/BRL publicada pelo Banco Central para um dia útil |
| **Lacuna** | Data, fonte ou produto sem dado válido, registrado como tal e nunca preenchido silenciosamente |
| **Code Card** | Produto com `extendedData` `Rarity == "Code Card"` (4 produtos na PFL) [F] docs/fontes.md §1.5 |
| **Carta** | Produto com `Rarity` preenchida, exceto Code Card. A unidade de preço é o par `productId` + `subTypeName` (carta/acabamento) [F] docs/fontes.md §1.3 |
| **Selado** | Produto sem `Rarity` nem `Number` (25 na PFL: booster box, ETB, blisters, bundles, cases) [F] docs/fontes.md §1.4 |
| **Preço de referência** | `marketPrice` do TCGplayer, em USD (`market_price`) [D] L16 |
| **PTAX** | Boletim de **Fechamento** do dia. **Venda** para converter preços e para comprar em D0; **Compra** para liquidar as carteiras [D] L17 |
| **Taxa de venda** | 15% (`taxa_venda = 0.15`, cenário oficial) sobre a venda bruta de cartas e selados; sensibilidade com 0,0 [D] P09 |

---

## 1. Requisitos funcionais (RF)

Formato: cada RF indica os objetivos atendidos (OBJ-xx), a origem e um ou mais critérios de aceite (CA) no formato **Dado / Quando / Então**, verificáveis por comando ou teste.

### 1.1 Coleta (camada `raw/`)

#### RF-01: Coletar produtos e preços da coleção 24448 no TCGplayer via TCGCSV
- **Objetivos:** OBJ-01, OBJ-02, OBJ-04
- **Origem:** [F] AGENTS.md §1.2; prompt da Etapa 3
- **Descrição:** uma vez por dia, às **18:00 de Brasília** (21:00 UTC) [D] P24, obter os **produtos** (com nome, imagem e URL do TCGplayer) e os **preços** do `group_id = 24448` e gravar a resposta bruta, como recebida, no bucket `tcg` sob `raw/tcgplayer/group_id=24448/...` [D] L22.
- **Fontes confirmadas:** endpoints, categoria (3), campos e envelope em [docs/fontes.md](../docs/fontes.md) §1 [F]. O preço de referência é o `marketPrice` [D] L16.

**CA-01.1**
- **Dado** um ambiente com credenciais válidas do RustFS e nenhuma coleta TCGplayer registrada para a data D,
- **Quando** o coletor TCGplayer é executado em D,
- **Então** existe pelo menos um objeto novo sob `raw/tcgplayer/group_id=24448/` associado à data D, com o conteúdo bruto da resposta, e com metadados de coleta (fonte, data D, timestamp da execução) consultáveis.

**CA-01.2**
- **Dado** que a fonte TCGCSV responde com erro ou fica indisponível em D,
- **Quando** o coletor é executado,
- **Então** nenhum objeto parcial ou vazio é gravado como coleta válida, a execução termina com status de falha observável (código de saída diferente de zero ou log de erro) e a falha fica registrada como lacuna candidata da data D (RF-19).

#### RF-02: Coletar a PTAX (USD/BRL) do Banco Central via API OData
- **Objetivos:** OBJ-01, OBJ-02, OBJ-04
- **Origem:** [F] AGENTS.md §1.2
- **Descrição:** obter os boletins PTAX do dólar (recurso `CotacaoMoedaPeriodo`, todos os boletins, janela de 7 dias) e gravar a resposta bruta em `raw/bcb_ptax/group_id=24448/...` [D] L23.
- **Regras de uso [D] L17:** a `silver/` e a `gold/` usam o boletim de **Fechamento**. Conversão de preços e compra em D0: cotação de **venda**. Liquidação diária das carteiras: cotação de **compra**. Como todos os boletins ficam no bruto, mudar a regra não exige recoletar [F] docs/fontes.md §2.2.

**CA-02.1**
- **Dado** um dia útil D sem coleta PTAX registrada,
- **Quando** o coletor PTAX é executado para D,
- **Então** existe um objeto novo sob `raw/bcb_ptax/group_id=24448/` associado a D, com a resposta bruta e os metadados de coleta.

**CA-02.2**
- **Dado** um dia D sem boletim PTAX publicado (fim de semana ou feriado),
- **Quando** o coletor é executado para D,
- **Então** a ausência de boletim é registrada como um fato da fonte (não como erro do pipeline) e nenhum valor é inventado para D.

#### RF-03: Coletar o CDI do Banco Central via SGS série 12
- **Objetivos:** OBJ-02, OBJ-04
- **Origem:** [F] AGENTS.md §1.2
- **Descrição:** obter a série 12 do SGS (CDI), com janela de 7 dias, e gravar a resposta bruta em `raw/bcb_cdi/group_id=24448/...` [D] L23.
- **Unidade e acúmulo [D] L18:** o valor é **% ao dia** (`0.050788` = 0,050788% a.d.). O acúmulo é composto, `∏(1 + taxa_dia / 100)`, **só nos dias úteis** com taxa publicada; sábados, domingos e feriados não rendem.

**CA-03.1**
- **Dado** que não existe coleta CDI registrada para a data D,
- **Quando** o coletor CDI é executado em D,
- **Então** existe um objeto novo sob `raw/bcb_cdi/group_id=24448/` associado a D, com a resposta bruta e os metadados de coleta.

#### RF-04: Garantir gravação idempotente e append-only em `raw/`
- **Objetivos:** OBJ-04, OBJ-05
- **Origem:** [F] AGENTS.md §1.3; prompt da Etapa 3
- **Descrição:** para qualquer fonte, reexecutar a coleta na mesma data D nunca apaga nem sobrescreve objetos existentes em `raw/` e nunca gera uma segunda série para D.
- **Regra:** a mesma série é a mesma chave (fonte, D), gravada com PUT condicional `If-None-Match: *`, suportado pelo RustFS da turma [F] H22, T-17. **Imutabilidade total:** um objeto de `raw/` nunca é corrigido no lugar, mesmo quando contém um build anterior a D (P23); a adequação da data de negócio é feita na `silver/`.

**CA-04.1**
- **Dado** que já existe uma coleta bruta gravada em `raw/` para a data D e a coleção 24448,
- **Quando** o coletor é reexecutado no mesmo dia D,
- **Então** os objetos existentes em `raw/` não são apagados nem sobrescritos (a listagem de chaves e o ETag/hash de cada objeto anterior são idênticos antes e depois) e a série de D não é duplicada (a contagem de registros de D na `silver/` é a mesma depois da reexecução e da reconstrução).

**CA-04.2**
- **Dado** que a coleta de D falhou (RF-01, CA-01.2),
- **Quando** o coletor é reexecutado em D e a fonte responde,
- **Então** a coleta de D é gravada uma única vez e a lacuna candidata de D é encerrada.

**CA-04.3**
- **Dado** o mesmo cenário de reexecução para PTAX (`raw/bcb_ptax/group_id=24448/`) ou CDI (`raw/bcb_cdi/group_id=24448/`),
- **Quando** o coletor é reexecutado,
- **Então** valem os mesmos resultados do CA-04.1, ou seja, nenhum boletim ou taxa diária aparece em duplicidade na `silver/`.

#### RF-05: Organizar as chaves de `raw/` por fonte e data
- **Objetivos:** OBJ-04, OBJ-05, OBJ-07
- **Origem:** [F] prefixos definidos no prompt da Etapa 3 e no README.md
- **Descrição:** todo objeto bruto fica no bucket `tcg`, sob um destes prefixos [D] L22, L23:
  - `raw/tcgplayer/group_id=24448/dt=AAAA-MM-DD/{products,prices}.json`
  - `raw/bcb_ptax/group_id=24448/dt=AAAA-MM-DD/ptax.json`
  - `raw/bcb_cdi/group_id=24448/dt=AAAA-MM-DD/cdi.json`
- `dt` é a data D da coleta (UTC−3). Layout implementado e testado na T-11 [F].

**CA-05.1**
- **Dado** uma execução completa das três fontes em D,
- **Quando** se listam os objetos gravados por essa execução,
- **Então** todos os objetos estão sob um dos três prefixos acima, e nenhum objeto é gravado fora de `raw/` pelos coletores.

### 1.2 Camada `silver/`

#### RF-06: Gerar `silver/` em Parquet validado com Pydantic
- **Objetivos:** OBJ-04, OBJ-05
- **Origem:** [F] AGENTS.md §1.3
- **Descrição:** transformar o bruto de cada fonte em tabelas Parquet tipadas. Cada registro é validado por um modelo Pydantic. Os registros inválidos vão para um relatório de rejeições com o motivo, e nunca são descartados em silêncio.
- **Campos:** só os confirmados em [docs/fontes.md](../docs/fontes.md) [F]. Preço nulo na fonte (por exemplo `marketPrice` nulo) **permanece NULL**, nunca zero, e é ignorado nas médias [D] P06.
- **Data de referência do TCGCSV [D] P23:** cada registro guarda D (partição) e a data de referência do build. A coleta de 05/12 às 00:54 (BRT) contém o build de 2026-12-04 20:04 UTC e recebe a data de referência 2026-12-04 [F] docs/prompts.md (T-17/T-18). Regra implementada na T-20 (plano §4.3): coleta antes de 20:00 UTC recebe o build do dia UTC anterior; entre 20:00 e 21:00 UTC a data fica marcada como incerta. Cada objeto TCGCSV tem a sua decisão registrada na tabela de auditoria `datas_referencia`.

**CA-06.1**
- **Dado** um bruto em `raw/` com N registros, dos quais K violam o modelo Pydantic,
- **Quando** a transformação para `silver/` é executada,
- **Então** a `silver/` contém N − K registros válidos, o relatório de rejeições contém K registros com o motivo de cada um, e N − K + K = N.

**CA-06.2**
- **Dado** um registro da `silver/` de preços,
- **Quando** ele é inspecionado,
- **Então** contém pelo menos a identificação do produto, a data D, o preço em USD e a referência ao objeto bruto de origem (linhagem).

#### RF-07: Reconstruir a `silver/` a partir de `raw/` com um único comando
- **Objetivos:** OBJ-05
- **Origem:** [F] AGENTS.md §1.3
- **Descrição:** um único comando documentado no README recria toda a `silver/` a partir do conteúdo de `raw/`, sem acessar as APIs.

**CA-07.1**
- **Dado** uma `silver/` existente e um `raw/` inalterado,
- **Quando** a `silver/` é apagada no ambiente de trabalho e o comando único de reconstrução é executado,
- **Então** a nova `silver/` tem as mesmas contagens por tabela e por data e o mesmo conteúdo (comparação definida no plano) que a anterior, e nenhuma chamada de rede às fontes é feita.

Apagar a `silver/` para testar é permitido. Apagar `raw/` nunca é (AGENTS.md §2.3).

### 1.3 Camada `gold/` e regras de cálculo

#### RF-08: Disponibilizar a `gold/` em esquema estrela legível com DuckDB
- **Objetivos:** OBJ-01, OBJ-02, OBJ-05
- **Origem:** [F] AGENTS.md §1.3
- **Descrição:** a partir da `silver/`, gerar tabelas de fatos (por exemplo preço diário por produto e cotações e taxas diárias) e de dimensões (por exemplo produto e data), consultáveis com DuckDB. Os nomes e as colunas finais ficam para o plano.

**CA-08.1**
- **Dado** uma `gold/` gerada,
- **Quando** uma consulta DuckDB junta o fato de preços com as dimensões de produto e de data,
- **Então** a consulta executa sem erro e cada linha de fato tem uma correspondência na dimensão de produto e na de data, sem chave órfã.

#### RF-09: Converter USD para BRL pela PTAX, com regra para dias sem boletim
- **Objetivos:** OBJ-01, OBJ-02
- **Origem:** [F] AGENTS.md §1.4; prompt da Etapa 3
- **Descrição:** todo preço em BRL no fato e no dashboard é `market_price_USD × PTAX_venda` do boletim de Fechamento [D] L17. Em datas sem boletim (fim de semana ou feriado), usa-se o Fechamento do **último dia útil anterior** por `ASOF JOIN`, **nunca uma data futura** [D] P10. A data do boletim efetivamente usado é guardada junto ao valor convertido.

**CA-09.1**
- **Dado** um preço em USD na data D, que é dia útil com boletim PTAX,
- **Quando** o preço é convertido,
- **Então** o valor em BRL é igual a `preço_USD × PTAX(D)` (com a regra de arredondamento do plano) e a data do boletim registrada é D.

**CA-09.2**
- **Dado** um preço em USD num sábado D, com o último boletim publicado na sexta-feira D−1,
- **Quando** o preço é convertido,
- **Então** a PTAX usada é a de D−1, a data do boletim registrada é D−1 e o valor fica identificável como "PTAX de dia anterior".

**CA-09.3**
- **Dado** uma data D sem nenhum boletim anterior disponível na série,
- **Quando** a conversão é executada,
- **Então** o valor em BRL fica nulo e marcado como lacuna. Ele nunca é estimado.

#### RF-10: Separar a valorização em BRL em efeito carta, efeito câmbio e efeito cruzado
- **Objetivos:** OBJ-01, OBJ-02
- **Origem:** [F] prompt da Etapa 3 (separação em efeitos carta, câmbio e cruzado)
- **Descrição [D] P11:** para um produto entre D0 e DN, com `P` o preço em USD e `C` a PTAX:
  - efeito carta: `r_usd = P_DN / P_D0 − 1`
  - efeito câmbio: `r_cambio = PTAX_DN / PTAX_D0 − 1`
  - efeito cruzado: `r_usd · r_cambio`
  - retorno total em BRL: `r_brl = r_usd + r_cambio + r_usd · r_cambio = (P_DN·C_DN)/(P_D0·C_D0) − 1`

  A identidade é exata. Multiplicando cada termo por `P_D0 · C_D0`, obtém-se a mesma decomposição em R$.

**CA-10.1**
- **Dado** P0 = 10,00 USD, P1 = 12,00 USD, C0 = 5,00 e C1 = 5,50 (valores sintéticos, só para teste),
- **Quando** a decomposição é calculada,
- **Então** `r_usd` = 0,20, `r_cambio` = 0,10, cruzado = 0,02 e `r_brl` = 0,32 (66,00 / 50,00 − 1). Em R$ (× 50,00): 10,00 / 5,00 / 1,00, total 16,00.

**CA-10.2**
- **Dado** qualquer produto e qualquer par de datas na `gold/`,
- **Quando** se compara a soma dos três efeitos com a variação total,
- **Então** a diferença absoluta é ≤ tolerância de arredondamento definida no plano (E13).

#### RF-11: Aplicar filtros de preço mínimo (US$ 1 e US$ 5) e excluir Code Card
- **Objetivos:** OBJ-01, OBJ-02
- **Origem:** [F] prompt da Etapa 3
- **Descrição [D] P12, L19:** os cortes comparam o `market_price` em USD e são **estritos (>)**:
  - **Pergunta 1:** `market_price > US$ 1` em **D0**;
  - **Pergunta 5:** `market_price > US$ 5`, também medido em **D0**.
  - Code Card fica fora das análises de cartas, identificado por `Rarity == "Code Card"` [F] L15.

**CA-11.1**
- **Dado** um conjunto sintético com produtos de preço USD 0,50, 1,00, 3,00, 5,00 e 8,00 e um Code Card de USD 2,00,
- **Quando** se aplicam o filtro de US$ 1 e a exclusão de Code Card,
- **Então** o Code Card não aparece no resultado, nem os produtos de 0,50 e de 1,00 (corte estrito). Restam 3,00, 5,00 e 8,00.

**CA-11.2**
- **Dado** o mesmo conjunto,
- **Quando** se aplica o filtro de US$ 5,
- **Então** só resta o produto de 8,00 (5,00 fica fora pelo corte estrito), e o resultado é um subconjunto do resultado do filtro de US$ 1.

### 1.4 Dashboard

#### RF-12: Responder às 5 perguntas do projeto em BRL, com alternância para USD
- **Objetivos:** OBJ-01
- **Origem:** [F] AGENTS.md §1.4
- **Descrição:** o dashboard em Python tem uma visão por pergunta (5 no total), lendo a `gold/`. A moeda padrão é BRL, e um controle único alterna todas as visões para USD.
- **As 5 perguntas, com o texto literal [D] L1:**

| # | Pergunta (literal) | Métrica |
|---|---|---|
| 1 | "Quais cartas da minha coleção mais valorizaram e quais mais desvalorizaram desde o início da coleta?" | Variação % em BRL entre D0 e DN por carta/acabamento, decomposta em carta, câmbio e cruzado (RF-10). Filtro `market_price > US$ 1` em D0 |
| 2 | "Na minha coleção, o produto selado guardou valor melhor que as cartas avulsas?" | Índice base 100 em D0: **média** do preço dos selados × **soma** dos preços das cartas de raridade Double Rare em diante (Double Rare, Ultra Rare, Illustration Rare, Special Illustration Rare e Mega Hyper Rare, conforme as raridades observadas em docs/fontes.md §1.4) |
| 3 | "Qual coleção valorizou mais no período?" | Valor total de cada coleção em BRL (soma de `market_price_brl` de 1 exemplar de cada carta) em índice base 100 por coleção, com a PTAX em base 100 no mesmo gráfico |
| 4 | "Onde está concentrado o valor de cada coleção?" | Participação % de cada raridade no valor total em DN e quantidade de cartas necessárias para somar 80% do valor total |
| 5 | "Quais cartas deram mais retorno para o risco assumido?" | Retorno acumulado × volatilidade (desvio-padrão dos retornos diários) das cartas com `market_price > US$ 5` |

- Os enunciados das perguntas 3 e 5 foram redefinidos pela aluna em 2026-12-12 (antes: "Qual coleção da turma valorizou mais no período?" e "Quais cartas da turma deram mais retorno para o risco assumido?"). Só o texto mudou: as métricas e o escopo seguem os da tabela.
- As perguntas 3, 4 e 5 envolvem as coleções da turma e leem os dados dos colegas em modo somente leitura (§4.4, item 3).
- Biblioteca do dashboard: Streamlit (plano, E09).

**CA-12.1**
- **Dado** a `gold/` carregada e o dashboard aberto,
- **Quando** a pessoa usuária navega pelas visões sem mexer na moeda,
- **Então** existem 5 visões, uma por pergunta, e todos os valores monetários aparecem em BRL e rotulados como "R$".

**CA-12.2**
- **Dado** o dashboard em BRL,
- **Quando** o controle de moeda é alternado para USD,
- **Então** todos os valores monetários de todas as visões aparecem em USD e rotulados como "US$", e os valores em USD batem com a `gold/` sem conversão.

#### RF-13: Exibir imagem e link do TCGplayer para cada produto mostrado
- **Objetivos:** OBJ-01
- **Origem:** [F] AGENTS.md §1.4
- **Descrição:** toda vez que um produto específico aparece no dashboard, ele vem acompanhado da imagem e de um link clicável para a página do produto no TCGplayer, ambos vindos dos dados coletados (RF-01).

**CA-13.1**
- **Dado** uma visão que lista produtos,
- **Quando** ela é renderizada,
- **Então** cada produto listado tem uma imagem (ou um aviso visível de "imagem indisponível" se a fonte não tiver a URL) e um link para o TCGplayer, cuja URL é a mesma registrada na `gold/` para aquele produto.

#### RF-14: Mostrar lacunas e datas de referência no dashboard
- **Objetivos:** OBJ-01, OBJ-07
- **Origem:** [F] AGENTS.md §4; P1 em 00_persona.md (dor com "ausente sem marcação")
- **Descrição:** toda visão informa o período coberto e a data da última coleta, e sinaliza quando há lacunas no período (RF-19) ou quando foi usada a PTAX de um dia anterior (RF-09).

**CA-14.1**
- **Dado** um período que contém pelo menos uma data registrada como lacuna,
- **Quando** uma visão que abrange esse período é exibida,
- **Então** a visão mostra um aviso com as datas ou o número de lacunas, e nenhum ponto é desenhado como valor nas datas de lacuna.

### 1.5 Simulação de carteiras

#### RF-15: Simular as 5 carteiras a partir de R$ 1.000 no D0
- **Objetivos:** OBJ-02, OBJ-03
- **Origem:** [F] AGENTS.md §1.5; prompt da Etapa 3
- **Descrição:** para cada carteira (`selado`, `cesta_raras`, `propria`, `dolar`, `cdi`), alocar R$ 1.000,00 no D0, registrar as compras, acompanhar o valor diário até DN e simular a venda (liquidação) em DN. O que não for alocado fica em **caixa rendendo CDI**.
- **Regras por carteira:**

| Carteira | Regra | Origem / pendência |
|---|---|---|
| `selado` | Compra de **booster box em unidades inteiras** pelo preço convertido para BRL no D0 (`market_price × PTAX_venda`). A sobra fica em caixa rendendo CDI. Se não houver booster box com preço válido no D0 ou se R$ 1.000 não comprarem nem uma unidade, aplica-se um **fallback documentado em ADR-008** | [F] prompt da Etapa 3. Booster box = `productId 654137` "Phantasmal Flames Booster Box" [F] L20. **Atenção:** no build de 04/12 o preço era US$ 369,16 × 5,6934 ≈ R$ 2.101,77, acima de R$ 1.000. Fallback **[D] ADR-008** (aprovado em 2026-12-08): o selado elegível de maior valor em BRL que caiba em R$ 1.000 em D0, em unidades inteiras, sobra no caixa; em D0 = 04/12, 1 Elite Trainer Box (`654136`, R$ 848,999808) e caixa R$ 151,000192 |
| `cesta_raras` | R$ 100,00 em D0 para **cada uma das 10 cartas de maior `market_price` em D0**, em unidades inteiras. A sobra de cada R$ 100,00 fica em caixa rendendo 100% do CDI. **Sem rebalanceamento** | [D] L10 (P08), formalizada no **ADR-010** (2026-12-12): pares `productId` + `subTypeName` sem selados nem Code Cards, desempate por `productId` e `subTypeName`; em D0 = 04/12, caixa inicial R$ 456,109498 |
| `propria` | Estratégia livre da aluna, justificada e registrada no **ADR-009 antes do primeiro cálculo automatizado** (RF-16) | [F] AGENTS.md §1.5. **[D] ADR-009** (aprovado em 2026-12-08): 6 cartas prioridade (Mega Charizard X ex 125/094, 130/094 e 109/094, Toxtricity 103/094, Nymble 096/094, Zacian 100/094), cota igual entre as elegíveis em D0, unidades inteiras, sobra no CDI, sem rebalanceamento |
| `dolar` | R$ 1.000 convertidos em USD pela PTAX de **venda** do D0 e avaliados todo dia pela PTAX de **compra**. Sem taxa de venda e sem outro custo além do spread compra/venda | [D] P09, P10, H15 |
| `cdi` | R$ 1.000 rendendo o CDI diário (série 12) de D0 a DN, composto só em dias úteis | [D] L18 |

- **Avaliação diária [D] P06, P09:** cartas e selados valem `unidades × market_price × (1 − taxa_venda) × PTAX_compra` em cada dia. Se faltar preço de um item num dia, usa-se o **último preço observado** (carry-forward), com sinalização no painel. O carry-forward é feito só na simulação; a `silver/` nunca recebe valor inventado (RF-19).

**CA-15.1**
- **Dado** a `gold/` com dados no D0,
- **Quando** a simulação é executada,
- **Então** em cada carteira o custo de aquisição dos ativos (pela PTAX de venda, sem taxa) mais o caixa é igual a R$ 1.000,00 no D0, e cada uma tem uma série diária de valor de D0 até DN. O valor de liquidação em D0 pode ficar abaixo de R$ 1.000 pelo spread compra/venda e, no cenário com taxa, pela taxa de venda.

**CA-15.2 (`selado`)**
- **Dado** uma booster box com preço de R$ X no D0, sendo X ≤ 1.000,
- **Quando** a carteira `selado` é montada,
- **Então** a quantidade comprada é `floor(1000 / X)`, sempre inteira, e o caixa inicial é `1000 − quantidade × X`.

**CA-15.3 (`selado`, fallback)**
- **Dado** que a booster box não tem preço válido no D0 ou que X > 1.000,
- **Quando** a carteira `selado` é montada,
- **Então** a simulação aplica a regra do ADR de fallback e registra no resultado que o fallback foi usado. Se esse ADR ainda não existir, a execução falha com mensagem explícita, sem inventar outra regra.

**CA-15.4 (caixa rendendo CDI)**
- **Dado** um caixa de R$ S no D0 e taxas CDI diárias conhecidas entre D0 e DN,
- **Quando** a simulação avança dia a dia,
- **Então** o caixa em DN é igual a S acumulado pelo CDI do período, conferível por recálculo independente num teste.

**CA-15.5 (`cesta_raras`)**
- **Dado** as 10 cartas de maior `market_price` em D0, uma delas a R$ 30,00 e outra a R$ 150,00 (valores sintéticos),
- **Quando** a carteira `cesta_raras` é montada,
- **Então** a primeira recebe 3 unidades e R$ 10,00 de caixa, a segunda 0 unidades e R$ 100,00 de caixa, e a composição não muda até DN.

#### RF-16: Bloquear a carteira `propria` até existir um ADR prévio
- **Objetivos:** OBJ-03
- **Origem:** [F] AGENTS.md §1.5; OBJ-03
- **Descrição:** a carteira `propria` só é simulada se existir um ADR aprovado (ADR-009) que descreva a estratégia, escolhida livremente pela aluna e justificada [D]. Sem ADR, ela aparece como "pendente de ADR" e não produz resultado.

**CA-16.1**
- **Dado** um repositório sem o ADR da carteira `propria`,
- **Quando** a simulação é executada,
- **Então** a carteira `propria` não gera valores, o resultado indica "bloqueada: ADR ausente" e as outras 4 carteiras são simuladas normalmente.

**CA-16.2**
- **Dado** o histórico do Git,
- **Quando** se comparam os commits,
- **Então** o commit que cria o ADR da `propria` vem antes do primeiro commit que implementa a lógica dessa carteira.

#### RF-17: Aplicar a taxa de venda (15%) e a sensibilidade sem taxa
- **Objetivos:** OBJ-02
- **Origem:** [F] prompt da Etapa 3 ("taxa de venda", parâmetro de 15% e sensibilidade sem taxa); `SALE_FEE_RATE` em `.env.example`
- **Descrição [D] P09:** a taxa de venda é um **parâmetro configurável** (`SALE_FEE_RATE`, cenário oficial 0,15). Toda simulação produz dois cenários: **com taxa** (parâmetro) e **sem taxa** (0,0).
  - Incide **só sobre a venda bruta** de cartas avulsas e selados, na liquidação diária: `unidades × market_price × (1 − taxa_venda) × PTAX_compra`.
  - **Não incide na compra** em D0, feita pela PTAX de venda sem taxa de marketplace.
  - As carteiras `dolar` e `cdi` são **isentas**.

**CA-17.1**
- **Dado** uma carteira `selado` com valor bruto de venda dos itens de R$ V em DN,
- **Quando** a liquidação é simulada com taxa de 0,15,
- **Então** o valor líquido dos itens é `V × (1 − 0,15)` e, no cenário sem taxa, é `V`; as carteiras `dolar` e `cdi` têm o mesmo valor nos dois cenários.

**CA-17.2**
- **Dado** a variável de configuração da taxa definida com outro valor (por exemplo 0,10),
- **Quando** a simulação é executada,
- **Então** o cenário "com taxa" usa 0,10, e o cenário "sem taxa" continua usando 0.

#### RF-18: Publicar o resultado das carteiras em `gold_turma/carteira/`
- **Objetivos:** OBJ-06
- **Origem:** [F] AGENTS.md §1.3
- **Descrição [D] L2:** publicar o resultado das 5 carteiras no contrato da turma, em `tcg/gold_turma/carteira/group_id=24448/carteira.parquet` (bucket `tcg`, chave `gold_turma/carteira/group_id=24448/carteira.parquet`):

| Coluna | Tipo | Conteúdo |
|---|---|---|
| `data` | DATE | Data de avaliação (D0 a DN) |
| `group_id` | INTEGER | 24448 |
| `carteira` | VARCHAR | `selado`, `cesta_raras`, `propria`, `dolar` ou `cdi` |
| `valor_brl` | DOUBLE | Valor da carteira na data, em R$ |
| `retorno_acumulado` | DOUBLE | `(valor_brl / 1000.0) − 1` |
| `taxa_venda` | DOUBLE | Cenário oficial **0.15**; a sensibilidade 0.0 é mostrada no dashboard |

- O arquivo publicado traz o cenário oficial (`taxa_venda = 0.15`). O cenário 0.0 fica na `gold/` da aluna e no dashboard (plano §4.6).

**CA-18.1**
- **Dado** o contrato de `gold_turma/carteira/` confirmado e a simulação executada,
- **Quando** o resultado é publicado,
- **Então** o arquivo publicado tem exatamente as 6 colunas e tipos do contrato, `retorno_acumulado = valor_brl / 1000 − 1` em todas as linhas, e a publicação não altera nem apaga dados de outros alunos.

### 1.6 Lacunas

#### RF-19: Registrar as lacunas reais da série sem inventar dados
- **Objetivos:** OBJ-04, OBJ-07
- **Origem:** [F] AGENTS.md §4
- **Descrição:** manter um registro consultável de lacunas por fonte e data, com o tipo de cada uma:
  - falha de coleta;
  - fonte sem publicação (por exemplo PTAX em feriado);
  - produto sem preço;
  - registro rejeitado na validação.

  Nenhuma lacuna é preenchida (interpolação, forward-fill) sem uma decisão documentada. As duas decisões documentadas são: a PTAX do dia útil anterior no RF-09 e o último preço observado na avaliação diária das carteiras (RF-15). Ambas ficam marcadas e nenhuma altera a `silver/`.
  A coleta de 05/12 às 00:54, com o build de 04/12, permanece intacta em `raw/` e é tratada pela data de referência (RF-06, P23).

**CA-19.1**
- **Dado** um período em que a coleta TCGplayer não rodou na data D,
- **Quando** o registro de lacunas é consultado,
- **Então** a data D aparece com fonte "tcgplayer" e tipo "falha/ausência de coleta", e a `silver/` e a `gold/` não têm preços com data D para essa fonte.

**CA-19.2**
- **Dado** um produto que existe no catálogo de D mas não tem preço em D,
- **Quando** a `silver/` é gerada,
- **Então** o produto aparece no registro de lacunas para D, e nenhum preço é atribuído a ele em D.

---

## 2. Requisitos não funcionais (RNF)

| ID | Categoria | Requisito | Meta / critério | Como medir | OBJ | Origem |
|---|---|---|---|---|---|---|
| RNF-01 | Confiabilidade / idempotência | Reexecuções não duplicam nem sobrescrevem | **0** objetos sobrescritos ou apagados em `raw/` e **0** registros duplicados por (fonte, data, chave natural) na `silver/` | Teste automatizado (pytest) que roda o coletor 2× com fonte simulada e compara listagem, ETag/hash e contagens; consulta DuckDB de duplicatas | OBJ-04 | [F] AGENTS.md §1.3 |
| RNF-02 | Confiabilidade / cobertura | Coleta diária efetiva das 3 fontes | Uma execução agendada por dia às 18:00 (BRT) [D] P24; % de dias com coleta bem-sucedida medida e mostrada, sem meta numérica definida | Dias com coleta válida ÷ dias do período, a partir do registro de lacunas e de `.pfl/logs/daily_runs.jsonl` | OBJ-04 | [D] |
| RNF-03 | Confiabilidade / falhas | Uma falha de fonte não corrompe o estado | **0** objetos parciais gravados como válidos depois de uma falha simulada. Número de tentativas e intervalo entre elas: [H] H18 | Teste com fonte simulada que falha no meio da resposta | OBJ-04 | [F] AGENTS.md §1.3; [H] |
| RNF-04 | Reprocessamento | A `silver/` é reconstruível de `raw/` | **1** comando; resultado igual ao anterior (RF-07). Tempo máximo de reconstrução: [H] H19 | Executar o comando num ambiente limpo, comparar contagens e conteúdo e cronometrar | OBJ-05 | [F] AGENTS.md §1.3 |
| RNF-05 | Reprocessamento / determinismo | O mesmo bruto gera a mesma `gold/` e as mesmas carteiras | Duas execuções sobre o mesmo `raw/` produzem resultados idênticos | Comparar as saídas de 2 execuções (hash ou comparação de tabelas) | OBJ-05 | [F] AGENTS.md §1.3 |
| RNF-06 | Segurança / segredos | Nenhum segredo no repositório | **0** credenciais, chaves ou `.env` em todo o histórico do Git; o `.env` coberto pelo `.gitignore` | `git check-ignore -v .env`; `git log --all -- .env` vazio; varredura de segredos nos arquivos versionados (ferramenta definida no plano) | OBJ-07 | [F] AGENTS.md §3 |
| RNF-07 | Segurança / configuração | Credenciais só por ambiente | **100%** das credenciais do RustFS lidas de variáveis de ambiente; nenhuma credencial em código, logs ou saída do dashboard | Revisão de código e teste que confere que os logs não contêm os valores das variáveis sensíveis | OBJ-07 | [F] AGENTS.md §3; `.env.example` |
| RNF-08 | Usabilidade / clareza de lacunas | Lacunas e referências visíveis | **100%** das visões mostram o período, a data da última coleta e um aviso de lacuna quando houver (RF-14) | Checklist manual por visão no gate do dashboard | OBJ-01, OBJ-07 | [F] AGENTS.md §4; P1 |
| RNF-09 | Usabilidade / moeda | Moeda sempre explícita | **100%** dos valores monetários rotulados (R$ ou US$) | Checklist manual por visão | OBJ-01 | [F] AGENTS.md §1.4 |
| RNF-10 | Usabilidade / desempenho | Dashboard responde em tempo aceitável | Tempo de carregamento e de troca de moeda: [H] H20, sem meta na fonte | Cronometrar abertura e troca de moeda localmente | OBJ-01 | [H] |
| RNF-11 | Rastreabilidade / linhagem | Todo dado derivado aponta para a origem | **100%** dos registros da `silver/` com referência ao objeto bruto (CA-06.2) | Consulta DuckDB: registros sem linhagem = 0 | OBJ-05, OBJ-07 | [F] AGENTS.md §1.3 |
| RNF-12 | Testabilidade | Critérios de aceite automatizáveis cobertos por testes | Todo CA verificável por código tem pelo menos 1 teste pytest. Meta de cobertura de linhas: [H] H21 | `pytest`; mapa CA → teste no plano/tasks | OBJ-05, OBJ-07 | [F] AGENTS.md §2.1 |
| RNF-13 | Uso responsável das fontes | Respeitar as fontes públicas | User-Agent identificado (`TCGCSV_USER_AGENT`) e no máximo 1 coleta agendada por fonte por dia. TCGCSV: ~100 ms entre requisições e até 10.000 por dia [F] docs/fontes.md §1.5. BCB: sem limite rígido publicado; uma chamada diária com janela de 7 dias [D] L12 | Revisão de configuração e logs de execução | OBJ-04 | [F]; [D] |
| RNF-14 | Reprodutibilidade | O projeto roda a partir do repositório | Uma pessoa nova consegue rodar coleta, reconstrução, testes e dashboard seguindo só o README e o `.env.example` | Execução guiada pelo README num clone limpo | OBJ-05, OBJ-08 | [F] OBJ-05; [H] H6 |
| RNF-15 | Prazos | Marcos da disciplina | Mentoria em **05/12/2026**: decisões consolidadas na T-06 (registro em docs/prompts.md, sem ata separada); entrega final até **12/12/2026, 23h59**, com o repositório público e o formulário enviado | Data dos commits e do envio do formulário | OBJ-08 | [F] AGENTS.md §4; README.md |
| RNF-16 | Rastreabilidade do processo | Histórico SDD completo | **100%** das etapas registradas em `docs/prompts.md` e **1** commit por etapa ou tarefa aprovada | Comparar `git log` com `docs/prompts.md` | OBJ-07 | [F] AGENTS.md §4 e §5 |

---

## 3. Matriz de rastreabilidade

### 3.1 RF × OBJ × personas

| RF | Título resumido | OBJ-01 | OBJ-02 | OBJ-03 | OBJ-04 | OBJ-05 | OBJ-06 | OBJ-07 | OBJ-08 | Personas |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|
| RF-01 | Coleta TCGplayer 24448 | ● | ● | | ● | | | | | P1, P2 |
| RF-02 | Coleta PTAX | ● | ● | | ● | | | | | P1, P2 |
| RF-03 | Coleta CDI | | ● | | ● | | | | | P1, P2 |
| RF-04 | Idempotência `raw/` | | | | ● | ● | | | | P2, P4 |
| RF-05 | Chaves de `raw/` | | | | ● | ● | | ● | | P2, P4 |
| RF-06 | `silver/` + Pydantic | | | | ● | ● | | | | P2 |
| RF-07 | Reconstrução da `silver/` | | | | | ● | | | | P2, P4 |
| RF-08 | `gold/` estrela + DuckDB | ● | ● | | | ● | | | | P1, P2, P4 |
| RF-09 | USD→BRL pela PTAX | ● | ● | | | | | | | P1 |
| RF-10 | Efeitos carta, câmbio e cruzado | ● | ● | | | | | | | P1 |
| RF-11 | Filtros US$ 1 e US$ 5 e Code Card | ● | ● | | | | | | | P1 |
| RF-12 | 5 perguntas BRL/USD | ● | | | | | | | | P1, P4 |
| RF-13 | Imagem e link | ● | | | | | | | | P1 |
| RF-14 | Lacunas no dashboard | ● | | | | | | ● | | P1, P4 |
| RF-15 | 5 carteiras com R$ 1.000 | | ● | ● | | | | | | P1, P3, P4 |
| RF-16 | ADR prévio da `propria` | | | ● | | | | | | P1, P4 |
| RF-17 | Taxa de 15% e sem taxa | | ● | | | | | | | P1, P3 |
| RF-18 | `gold_turma/carteira/` | | | | | | ● | | | P3, P4 |
| RF-19 | Registro de lacunas | | | | ● | | | ● | | P1, P2, P4 |

### 3.2 RNF × OBJ × personas

| RNF | OBJ-01 | OBJ-02 | OBJ-03 | OBJ-04 | OBJ-05 | OBJ-06 | OBJ-07 | OBJ-08 | Personas |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|---|
| RNF-01 Idempotência | | | | ● | | | | | P2 |
| RNF-02 Cobertura | | | | ● | | | | | P1, P2 |
| RNF-03 Falhas | | | | ● | | | | | P2 |
| RNF-04 Reconstrução | | | | | ● | | | | P2, P4 |
| RNF-05 Determinismo | | | | | ● | | | | P2, P3, P4 |
| RNF-06 Segredos no Git | | | | | | | ● | | P2, P4 |
| RNF-07 Credenciais por ambiente | | | | | | | ● | | P2 |
| RNF-08 Clareza de lacunas | ● | | | | | | ● | | P1 |
| RNF-09 Moeda explícita | ● | | | | | | | | P1 |
| RNF-10 Desempenho do dashboard | ● | | | | | | | | P1 |
| RNF-11 Linhagem | | | | | ● | | ● | | P2, P4 |
| RNF-12 Testabilidade | | | | | ● | | ● | | P2, P4 |
| RNF-13 Uso responsável | | | | ● | | | | | P2 |
| RNF-14 Reprodutibilidade | | | | | ● | | | ● | P4 |
| RNF-15 Prazos | | | | | | | | ● | P4 |
| RNF-16 Histórico SDD | | | | | | | ● | | P4 |

### 3.3 Cobertura dos objetivos

| OBJ | Coberto por |
|---|---|
| OBJ-01 | RF-01, 02, 08, 09, 10, 11, 12, 13, 14; RNF-08, 09, 10 |
| OBJ-02 | RF-01, 02, 03, 08, 09, 10, 11, 15, 17 |
| OBJ-03 | RF-15, RF-16 |
| OBJ-04 | RF-01 a 06, RF-19; RNF-01, 02, 03, 13 |
| OBJ-05 | RF-04 a 08; RNF-04, 05, 11, 12, 14 |
| OBJ-06 | RF-18 |
| OBJ-07 | RF-05, 14, 19; RNF-06, 07, 08, 11, 12, 16 |
| OBJ-08 | RNF-14, RNF-15 |

Todos os objetivos têm pelo menos um requisito.

---

## 4. Fatos, decisões, lacunas e hipóteses

### 4.1 Fatos (com origem)
| # | Fato | Origem |
|---|---|---|
| F9 | Prefixos de `raw/` no bucket `tcg`: `raw/tcgplayer/group_id=24448/`, `raw/bcb_ptax/group_id=24448/`, `raw/bcb_cdi/group_id=24448/`, com `dt=AAAA-MM-DD/` | Prompt da Etapa 3; revisado na T-07 (L22, L23) |
| F10 | É obrigatório decompor a valorização em efeito carta, efeito câmbio e efeito cruzado | Prompt da Etapa 3 |
| F11 | Filtros de preço mínimo de US$ 1 e US$ 5 e exclusão de Code Card onde aplicável | Prompt da Etapa 3 |
| F12 | A carteira `selado` compra booster box em unidades inteiras, ou usa um fallback documentado em ADR | Prompt da Etapa 3 |
| F13 | A taxa de 15% é uma **taxa de venda** e há uma sensibilidade sem taxa | Prompt da Etapa 3 |
| F14 | É preciso uma regra para dias sem boletim PTAX (fins de semana e feriados) | Prompt da Etapa 3 |
| F15 | Endpoints, campos e comportamentos reais das 3 fontes | [docs/fontes.md](../docs/fontes.md) (T-12) |
| F16 | Code Card = `Rarity == "Code Card"`; booster box = `productId 654137` | docs/fontes.md §1.5 (L15, L20) |
| F17 | O RustFS da turma aceita PUT condicional (`If-None-Match: *`) | storage-check, T-17 (H22) |
| F18 | O TCGCSV mantém arquivo diário de **preços** desde 2024-02-08; os produtos não têm arquivo | FAQ do TCGCSV, docs/fontes.md §1.5 (H2 refutada em parte) |
| F19 | America/Sao_Paulo não tem horário de verão desde 2019 (Decreto nº 9.772/2019): o fuso é UTC−3 fixo | Legislação federal (L13) |

Os fatos F1 a F8 estão em [docs/01_objetivos_negocio.md](../docs/01_objetivos_negocio.md) §5.

### 4.2 Decisões consolidadas na T-06 (2026-12-05)
Origem de todas: diretrizes da disciplina e evidências técnicas verificadas, consolidadas pela aluna em 2026-12-05, registro em [docs/prompts.md](../docs/prompts.md) (Etapa 6, T-06/T-07/T-18).

| Item | Decisão | Onde se aplica |
|---|---|---|
| L22, L23, L13 (P01, P02, P17) | Bucket `tcg`; `RAW_PREFIX=raw/`; `BCB_PREFIX_INCLUDE_GROUP_ID=true`; fuso America/Sao_Paulo (UTC−3) | RF-01 a RF-05 |
| H22 (P03) | PUT condicional suportado; gravador em modo `conditional` | RF-04 |
| L1 (P04) | Texto literal e métrica das 5 perguntas | RF-12 |
| L2 (P05) | Contrato `gold_turma/carteira/group_id=24448/carteira.parquet` com 6 colunas | RF-18 |
| L16 (P06) | Preço de referência `market_price`; NULL nunca vira zero; carry-forward só na avaliação das carteiras, sinalizado | RF-06, RF-15, RF-19 |
| L9, L14 (P07) | D0 = primeiro dia de coleta ativa na série; DN = último dia com dados no momento da consulta | Glossário, RF-15 |
| L10 (P08) | `cesta_raras`: R$ 100 em cada uma das 10 cartas de maior `market_price` em D0, unidades inteiras, sobra no CDI, sem rebalanceamento | RF-15 |
| L8, H16, H17 (P09) | Taxa de 15% só na venda bruta de cartas e selados, na liquidação diária; compra sem taxa; `dolar` e `cdi` isentas | RF-17 |
| L17, H12 (P10) | Boletim de Fechamento; venda para preços e compra em D0; compra para liquidação; dia sem boletim = Fechamento anterior por ASOF JOIN | RF-09, RF-15 |
| L18 (P15) | % ao dia; acúmulo composto só em dias úteis | RF-03, RF-15 |
| H13 (P11) | `r_brl = r_usd + r_cambio + r_usd · r_cambio` | RF-10 |
| L19 (P12) | Corte estrito: `> US$ 1` em D0 na Pergunta 1; `> US$ 5` na Pergunta 5 | RF-11 |
| L12 (BCB) | Sem limite rígido publicado; uma chamada diária com janela de 7 dias | RNF-13 |
| P23 | `raw/` imutável; a coleta de 05/12 às 00:54 fica intacta; a data de negócio é ajustada na `silver/` | RF-04, RF-06, RF-19 |
| P24 | Coleta diária às 18:00 BRT (21:00 UTC) | RF-01, RNF-02 |
| P25 | Arquivo histórico de preços do TCGCSV = extensão opcional ("ir além"); o pipeline principal usa a série própria | RF-01, RT-04 do plano |
| `propria` | Estratégia livre, justificada no ADR-009 antes do primeiro cálculo automatizado | RF-16 |

**Confirmações da revisão da aluna (2026-12-05)** sobre as interpretações propostas na T-07:

| Item | Confirmação |
|---|---|
| D0 | 2026-12-04, pela data de negócio (P07 combinado com P23) |
| Pergunta 5 | Corte `> US$ 5` medido em D0 |
| Carta | Par `productId` + `subTypeName` com `Rarity` preenchida, sem Code Card |
| `gold_turma` | Publica o cenário oficial `taxa_venda = 0.15`; a sensibilidade 0.0 fica no dashboard |
| `cesta_raras` | Desempate por `productId` e `subTypeName` crescentes |
| Prefixos | `silver/<tabela>/group_id=24448/` e `gold/<tabela>/group_id=24448/` no bucket `tcg` |
| ADR-008 e ADR-009 | Abertos em 2026-12-05, sem bloquear a Silver nem a Gold; **aprovados em 2026-12-08** (linhas abaixo) |
| Silver (aprovação de 2026-12-05) | Corte do TCGCSV em 20:00 UTC com faixa de transição 20:00–21:00 UTC marcada como incerta; tabela `datas_referencia`; em reexecuções e em conflitos de PTAX/CDI vence a coleta mais recente (chave da PTAX com a hora do boletim), com a divergência registrada em `lacunas` |
| ADR-008 (decisão de 2026-12-08) | Booster box acima de R$ 1.000 em D0 (R$ 2.101,78): o `selado` compra o selado elegível de maior valor que caiba no orçamento em D0 (desempate por `productId` e `subTypeName`), em unidades inteiras, sobra no caixa/CDI, marca `fallback_usado` |
| ADR-009 (decisão de 2026-12-08) | `propria`: cartas prioridade da PFL mapeadas em D0 por número e nome, sem Code Card e com `market_price` válido; cota igual (`1000/N` truncada no centavo); unidades inteiras; desempate de variações por `productId` e `subTypeName`; sem rebalanceamento; sobra no CDI; liquidação e taxa pelas regras da turma |
| Silver no padrão da turma (decisão de 2026-12-08) | Tabelas `produto`, `preco_diario` (partição `data=AAAA-MM-DD` = data de referência do build, P23), `cambio_diario` (só Fechamento), `cdi_diario`, `colecao` e `quarentena` sob `silver/<tabela>/group_id=24448/`, com os tipos da turma (ids int32, preços double, `data_hora_cotacao` timestamp). `lacunas` e `datas_referencia` seguem o mesmo layout como tabelas de auditoria. `colecao.responsavel = mirela_psr` |
| Publicação da Silver (decisão de 2026-12-08) | Chave nova: PUT com `If-None-Match: *`. Mesma chave com o mesmo SHA-256: nada é gravado. Conteúdo diferente: substituição com `If-Match` no ETag lido, só sob `silver/<tabela>/group_id=24448/`; se o `If-Match` falhar ou não for suportado, a publicação para sem sobrescrever. Nada é apagado. `raw/` continua imutável |

### 4.3 Lacunas e hipóteses da Etapa 3 encerradas
- **Fechadas por fato:** L3, L12 (TCGCSV), L15, L20, H22; H2 refutada em parte (F18).
- **Fechadas por decisão (§4.2):** L1, L2, L8, L9, L10, L12 (BCB), L13, L14, L16, L17, L18, L19, L22, L23; H11 (layout implementado), H12, H13, H15, H16, H17.
- **L21** (agendador remoto): dispensada, porque a decisão P24 usa o Agendador de Tarefas local (plano E10).

### 4.4 O que continua aberto
1. **ADR-009 (carteira `propria`): fechado em 2026-12-08** ([ADR-009](../docs/adr/ADR-009-carteira-propria.md), aprovado pela aluna). Em D0 = 04/12, as duas cartas mais valiosas da lista custam mais que a cota de R$ 166,66 e recebem 0 unidades; o caixa inicial é R$ 403,73.
2. **ADR-008 (fallback do `selado`): necessário pelos dados.** No build de 04/12 a booster box custava cerca de R$ 2.101,77 (US$ 369,16 × PTAX de venda 5,6934), acima de R$ 1.000. Pelo CA-15.3, sem o ADR-008 a carteira `selado` falha com mensagem explícita. **Fechado em 2026-12-08** ([ADR-008](../docs/adr/ADR-008-fallback-carteira-selado.md), aprovado pela aluna): fallback para a Elite Trainer Box (`654136`).
3. **Localização dos dados das outras coleções** (perguntas 3, 4 e 5): leitura somente leitura das áreas dos colegas no bucket `tcg` ou de `gold_turma/`, verificada na T-37, tolerante à ausência (RT-12 do plano). **Evidência de 2026-12-05** (listagem somente leitura do bucket): 10 coleções já publicam `silver/produto/group_id=X/produto.parquet`, `silver/preco_diario/group_id=X/data=AAAA-MM-DD/preco.parquet`, `silver/cambio_diario/…`, `silver/cdi_diario/…`, `silver/colecao/…` e `silver/quarentena/…`, e particionam `raw/` por `data=` (a PFL usa `dt=`).
5. **Alinhamento da `silver/` da PFL ao padrão observado na turma: adotado em 2026-12-08** (opção a da aluna; decisões no §4.2). O layout anterior (`silver/<tabela>/group_id=24448/build=<id>/`) nunca foi publicado e foi substituído. A Silver da PFL foi publicada no RustFS em 2026-12-08 (11 objetos, H19 = 1,19 s; registro em docs/prompts.md). `raw/` continua com `dt=`, sem renomear nada (imutável).
4. **Itens de medição ou de implementação, não bloqueantes:** H6 e H7 (critérios de avaliação), H14 (tolerância, plano E13), H18 (tentativas), H19 (medido: 0,62 s com 4 objetos brutos em 2026-12-05 e 1,19 s com 16 objetos e publicação em 2026-12-08; meta numérica ainda não fixada) e H20 (tempos medidos), H21 (meta de cobertura de testes) e H23 (gitleaks no Windows).
