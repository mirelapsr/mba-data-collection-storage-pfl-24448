# Especificação de requisitos: projeto PFL 24448

> Coleção: **ME02: Phantasmal Flames**. `groupId = 24448`. Sigla **PFL**.
> Etapa 3 do SDD. Fontes: [AGENTS.md](../AGENTS.md), [docs/00_persona.md](../docs/00_persona.md) e [docs/01_objetivos_negocio.md](../docs/01_objetivos_negocio.md).
> Este documento define **o quê** o sistema deve fazer e com que qualidade. **Como** fazer (arquitetura, C4, bibliotecas, nomes de tabelas e módulos) fica para o `specs/plan.md` (Etapa 4).
> Convenções do texto: **[F]** marca fato com origem, **[H]** marca `hipótese, validação pendente` e **[L]** marca `LACUNA`.

---

## 0. Glossário

| Termo | Significado nesta spec |
|---|---|
| **D** | Data de referência de uma coleta (data civil da execução). Fuso horário: [L] L13 |
| **D0** | Data inicial da simulação das carteiras. Valor: [L] L9 |
| **DN** | Data final de avaliação da simulação (último dia com dados). Regra exata: [L] L14 |
| **Execução** | Uma rodada do coletor para uma fonte e uma data D |
| **Boletim PTAX** | Cotação USD/BRL publicada pelo Banco Central para um dia útil |
| **Lacuna** | Data, fonte ou produto sem dado válido, registrado como tal e nunca preenchido silenciosamente |
| **Code Card** | Produto da coleção do tipo "Code Card" (código digital). A regra para identificá-lo nos dados é [L] L15 |
| **Taxa de venda** | Percentual descontado na venda de itens da coleção. Parâmetro de 15% [F]. Sensibilidade com 0% [F] |

---

## 1. Requisitos funcionais (RF)

Formato: cada RF indica os objetivos atendidos (OBJ-xx), a origem e um ou mais critérios de aceite (CA) no formato **Dado / Quando / Então**, verificáveis por comando ou teste.

### 1.1 Coleta (camada `raw/`)

#### RF-01: Coletar produtos e preços da coleção 24448 no TCGplayer via TCGCSV
- **Objetivos:** OBJ-01, OBJ-02, OBJ-04
- **Origem:** [F] AGENTS.md §1.2; prompt da Etapa 3
- **Descrição:** uma vez por dia, obter os **produtos** (com nome, imagem e URL do TCGplayer) e os **preços** do `group_id = 24448` e gravar a resposta bruta, como recebida, em `tcg/raw/tcgplayer/group_id=24448/...`.
- **Pendências:** endpoints, categoria, campos e formato da resposta são [L] L3. Qual campo de preço é usado como referência (por exemplo market, low, mid) é [L] L16.

**CA-01.1**
- **Dado** um ambiente com credenciais válidas do RustFS e nenhuma coleta TCGplayer registrada para a data D,
- **Quando** o coletor TCGplayer é executado em D,
- **Então** existe pelo menos um objeto novo sob `tcg/raw/tcgplayer/group_id=24448/` associado à data D, com o conteúdo bruto da resposta, e com metadados de coleta (fonte, data D, timestamp da execução) consultáveis.

**CA-01.2**
- **Dado** que a fonte TCGCSV responde com erro ou fica indisponível em D,
- **Quando** o coletor é executado,
- **Então** nenhum objeto parcial ou vazio é gravado como coleta válida, a execução termina com status de falha observável (código de saída diferente de zero ou log de erro) e a falha fica registrada como lacuna candidata da data D (RF-19).

#### RF-02: Coletar a PTAX (USD/BRL) do Banco Central via API OData
- **Objetivos:** OBJ-01, OBJ-02, OBJ-04
- **Origem:** [F] AGENTS.md §1.2
- **Descrição:** obter o boletim PTAX do dólar e gravar a resposta bruta em `tcg/raw/bcb_ptax/...`.
- **Pendências:** recurso OData, parâmetros, tipo de cotação (compra ou venda) e qual boletim do dia usar (de fechamento ou intermediário) são [L] L3 e L17.

**CA-02.1**
- **Dado** um dia útil D sem coleta PTAX registrada,
- **Quando** o coletor PTAX é executado para D,
- **Então** existe um objeto novo sob `tcg/raw/bcb_ptax/` associado a D, com a resposta bruta e os metadados de coleta.

**CA-02.2**
- **Dado** um dia D sem boletim PTAX publicado (fim de semana ou feriado),
- **Quando** o coletor é executado para D,
- **Então** a ausência de boletim é registrada como um fato da fonte (não como erro do pipeline) e nenhum valor é inventado para D.

#### RF-03: Coletar o CDI do Banco Central via SGS série 12
- **Objetivos:** OBJ-02, OBJ-04
- **Origem:** [F] AGENTS.md §1.2
- **Descrição:** obter a série 12 do SGS (CDI) e gravar a resposta bruta em `tcg/raw/bcb_cdi/...`.
- **Pendências:** URL, formato, unidade da taxa (% ao dia ou % ao ano) e janela de datas pedida em cada consulta são [L] L3 e L18.

**CA-03.1**
- **Dado** que não existe coleta CDI registrada para a data D,
- **Quando** o coletor CDI é executado em D,
- **Então** existe um objeto novo sob `tcg/raw/bcb_cdi/` associado a D, com a resposta bruta e os metadados de coleta.

#### RF-04: Garantir gravação idempotente e append-only em `raw/`
- **Objetivos:** OBJ-04, OBJ-05
- **Origem:** [F] AGENTS.md §1.3; prompt da Etapa 3
- **Descrição:** para qualquer fonte, reexecutar a coleta na mesma data D nunca apaga nem sobrescreve objetos existentes em `raw/` e nunca gera uma segunda série para D.
- **Pendências:** a regra que define quando duas coletas da mesma data são "a mesma série" (por exemplo chave por fonte e data, ou hash de conteúdo) fica para o plano. O comportamento observável é este:

**CA-04.1**
- **Dado** que já existe uma coleta bruta gravada em `raw/` para a data D e a coleção 24448,
- **Quando** o coletor é reexecutado no mesmo dia D,
- **Então** os objetos existentes em `raw/` não são apagados nem sobrescritos (a listagem de chaves e o ETag/hash de cada objeto anterior são idênticos antes e depois) e a série de D não é duplicada (a contagem de registros de D na `silver/` é a mesma depois da reexecução e da reconstrução).

**CA-04.2**
- **Dado** que a coleta de D falhou (RF-01, CA-01.2),
- **Quando** o coletor é reexecutado em D e a fonte responde,
- **Então** a coleta de D é gravada uma única vez e a lacuna candidata de D é encerrada.

**CA-04.3**
- **Dado** o mesmo cenário de reexecução para PTAX (`tcg/raw/bcb_ptax/`) ou CDI (`tcg/raw/bcb_cdi/`),
- **Quando** o coletor é reexecutado,
- **Então** valem os mesmos resultados do CA-04.1, ou seja, nenhum boletim ou taxa diária aparece em duplicidade na `silver/`.

#### RF-05: Organizar as chaves de `raw/` por fonte e data
- **Objetivos:** OBJ-04, OBJ-05, OBJ-07
- **Origem:** [F] prefixos definidos no prompt da Etapa 3 e no README.md
- **Descrição:** todo objeto bruto fica sob um destes prefixos:
  - `tcg/raw/tcgplayer/group_id=24448/...`
  - `tcg/raw/bcb_ptax/...`
  - `tcg/raw/bcb_cdi/...`
- **Pendências:** o restante da chave (particionamento por data, nome do arquivo, extensão) é [H] H11. A hipótese é uma partição pela data de coleta, a ser definida no plano.

**CA-05.1**
- **Dado** uma execução completa das três fontes em D,
- **Quando** se listam os objetos gravados por essa execução,
- **Então** todos os objetos estão sob um dos três prefixos acima, e nenhum objeto é gravado fora de `tcg/raw/` pelos coletores.

### 1.2 Camada `silver/`

#### RF-06: Gerar `silver/` em Parquet validado com Pydantic
- **Objetivos:** OBJ-04, OBJ-05
- **Origem:** [F] AGENTS.md §1.3
- **Descrição:** transformar o bruto de cada fonte em tabelas Parquet tipadas. Cada registro é validado por um modelo Pydantic. Os registros inválidos vão para um relatório de rejeições com o motivo, e nunca são descartados em silêncio.
- **Pendências:** os campos de cada modelo dependem de L3.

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
- **Descrição:** todo valor em BRL é calculado como `preço_USD × PTAX`. Em datas sem boletim (fim de semana ou feriado), usa-se a PTAX do **último dia útil anterior com boletim publicado** [H] H12. A data do boletim efetivamente usado é guardada junto ao valor convertido.
- **Pendências:** tipo de cotação (compra ou venda) [L] L17.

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
- **Descrição:** para um produto entre as datas t0 e t1, com `P` o preço em USD e `C` a PTAX:
  - variação total em BRL: `P1·C1 − P0·C0`
  - efeito carta: `(P1 − P0) · C0`
  - efeito câmbio: `P0 · (C1 − C0)`
  - efeito cruzado: `(P1 − P0) · (C1 − C0)`

  A soma dos três efeitos é algebricamente igual à variação total. Essa forma da decomposição é [H] H13: precisa ser confirmada contra a definição do enunciado.

**CA-10.1**
- **Dado** P0 = 10,00 USD, P1 = 12,00 USD, C0 = 5,00 e C1 = 5,50 (valores sintéticos, só para teste),
- **Quando** a decomposição é calculada,
- **Então** efeito carta = 10,00, efeito câmbio = 5,00, efeito cruzado = 1,00 e variação total = 16,00 BRL (66,00 − 50,00), com soma dos efeitos igual à variação total.

**CA-10.2**
- **Dado** qualquer produto e qualquer par de datas na `gold/`,
- **Quando** se compara a soma dos três efeitos com a variação total,
- **Então** a diferença absoluta é ≤ tolerância de arredondamento. A tolerância é [H] H14, a definir no plano.

#### RF-11: Aplicar filtros de preço mínimo (US$ 1 e US$ 5) e excluir Code Card
- **Objetivos:** OBJ-01, OBJ-02
- **Origem:** [F] prompt da Etapa 3
- **Descrição:** as análises e perguntas que exigirem isso aplicam o corte de preço mínimo de **US$ 1** e/ou **US$ 5** (comparação em USD) e excluem produtos do tipo **Code Card**.
- **Pendências:**
  - Quais perguntas usam qual filtro: [L] L1 e L19.
  - Se o corte usa o preço em D0, em DN ou em todas as datas: [L] L19.
  - Se o limite é inclusivo (≥) ou exclusivo (>): [L] L19.
  - Como identificar um Code Card nos dados: [L] L15.

**CA-11.1**
- **Dado** um conjunto sintético com produtos de preço USD 0,50, 1,00, 3,00, 5,00 e 8,00 e um Code Card de USD 2,00,
- **Quando** se aplicam o filtro de US$ 1 e a exclusão de Code Card,
- **Então** o Code Card não aparece no resultado e os produtos abaixo de US$ 1 também não. O comportamento exato no limite (1,00 e 5,00) segue a regra de L19 e tem teste próprio.

**CA-11.2**
- **Dado** o mesmo conjunto,
- **Quando** se aplica o filtro de US$ 5,
- **Então** só restam os produtos acima ou iguais ao limite, conforme a regra de L19, e o resultado é um subconjunto do resultado do filtro de US$ 1.

### 1.4 Dashboard

#### RF-12: Responder às 5 perguntas do projeto em BRL, com alternância para USD
- **Objetivos:** OBJ-01
- **Origem:** [F] AGENTS.md §1.4
- **Descrição:** o dashboard em Python tem uma visão por pergunta (5 no total), lendo a `gold/`. A moeda padrão é BRL, e um controle único alterna todas as visões para USD.
- **Pendências:** texto e escopo das 5 perguntas [L] L1; biblioteca do dashboard (decisão do plano).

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
| `selado` | Compra de **booster box em unidades inteiras** pelo preço convertido para BRL no D0. A sobra fica em caixa rendendo CDI. Se não houver booster box com preço válido no D0 ou se R$ 1.000 não comprarem nem uma unidade, aplica-se um **fallback documentado em ADR** | [F] prompt da Etapa 3. A identificação da booster box nos dados é [L] L20 |
| `cesta_raras` | Compra de uma cesta de cartas raras da PFL | [F] AGENTS.md §1.5. Critério de raridade, quantidade de cartas e pesos são [L] L10 |
| `propria` | Estratégia da aluna, **bloqueada até existir um ADR aprovado** (RF-16) | [F] AGENTS.md §1.5 |
| `dolar` | Conversão de R$ 1.000 em USD pela PTAX do D0 e reconversão para BRL pela PTAX de cada dia | [F] AGENTS.md §1.5. Se há custo de câmbio: [H] H15 (sem custo) |
| `cdi` | R$ 1.000 rendendo o CDI diário (série 12) de D0 a DN | [F] AGENTS.md §1.5. Convenção de acúmulo (dias úteis): [L] L18 |

**CA-15.1**
- **Dado** a `gold/` com dados no D0,
- **Quando** a simulação é executada,
- **Então** as 5 carteiras têm valor total igual a R$ 1.000,00 no D0 (valor dos ativos mais caixa), e cada uma tem uma série diária de valor de D0 até DN.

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

#### RF-16: Bloquear a carteira `propria` até existir um ADR prévio
- **Objetivos:** OBJ-03
- **Origem:** [F] AGENTS.md §1.5; OBJ-03
- **Descrição:** a carteira `propria` só é simulada se existir um ADR aprovado que descreva a estratégia. Sem ADR, ela aparece como "pendente de ADR" e não produz resultado.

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
- **Descrição:** a taxa de venda é um **parâmetro configurável** (padrão 0,15). Toda simulação produz dois cenários: **com taxa** (parâmetro) e **sem taxa** (0). A taxa incide sobre o **valor bruto da venda dos itens da coleção** na liquidação [H] H16.
- **Pendências:**
  - Se as carteiras `dolar` e `cdi` também pagam a taxa: [H] H17 (não pagam, porque a taxa é de venda de itens).
  - Se a taxa também incide em compras: [L] L8.

**CA-17.1**
- **Dado** uma carteira `selado` com valor bruto de venda dos itens de R$ V em DN,
- **Quando** a liquidação é simulada com taxa de 0,15,
- **Então** o valor líquido dos itens é `V × (1 − 0,15)` e, no cenário sem taxa, é `V`.

**CA-17.2**
- **Dado** a variável de configuração da taxa definida com outro valor (por exemplo 0,10),
- **Quando** a simulação é executada,
- **Então** o cenário "com taxa" usa 0,10, e o cenário "sem taxa" continua usando 0.

#### RF-18: Publicar o resultado das carteiras em `gold_turma/carteira/`
- **Objetivos:** OBJ-06
- **Origem:** [F] AGENTS.md §1.3
- **Descrição:** publicar o resultado das 5 carteiras, nos 2 cenários, em `gold_turma/carteira/`, no formato do contrato da turma.
- **Pendências:** contrato [L] L2. Sem o contrato, este RF fica **bloqueado para implementação**.

**CA-18.1**
- **Dado** o contrato de `gold_turma/carteira/` confirmado e a simulação executada,
- **Quando** o resultado é publicado,
- **Então** o arquivo publicado passa na validação contra o contrato (colunas, tipos, unidades, D0 e cenários), e a publicação não altera nem apaga dados de outros alunos.

### 1.6 Lacunas

#### RF-19: Registrar as lacunas reais da série sem inventar dados
- **Objetivos:** OBJ-04, OBJ-07
- **Origem:** [F] AGENTS.md §4
- **Descrição:** manter um registro consultável de lacunas por fonte e data, com o tipo de cada uma:
  - falha de coleta;
  - fonte sem publicação (por exemplo PTAX em feriado);
  - produto sem preço;
  - registro rejeitado na validação.

  Nenhuma lacuna é preenchida (interpolação, forward-fill) sem uma decisão documentada. O uso da PTAX do dia anterior no RF-09 é uma regra explícita e fica marcado.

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
| RNF-02 | Confiabilidade / cobertura | Coleta diária efetiva das 3 fontes | % de dias com coleta bem-sucedida no período: [H] H7, sem meta na fonte | Dias com coleta válida ÷ dias do período, a partir do registro de lacunas | OBJ-04 | [H] |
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
| RNF-13 | Uso responsável das fontes | Respeitar as fontes públicas | User-Agent identificado (`TCGCSV_USER_AGENT`) e no máximo 1 coleta agendada por fonte por dia. Limites de requisição: [L] L12 | Revisão de configuração e logs de execução | OBJ-04 | [F] `.env.example`; [L] |
| RNF-14 | Reprodutibilidade | O projeto roda a partir do repositório | Uma pessoa nova consegue rodar coleta, reconstrução, testes e dashboard seguindo só o README e o `.env.example` | Execução guiada pelo README num clone limpo | OBJ-05, OBJ-08 | [F] OBJ-05; [H] H6 |
| RNF-15 | Prazos | Marcos da disciplina | Mentoria em **05/12/2026** com spec, lacunas e dúvidas; entrega final até **12/12/2026, 23h59**, com o repositório público e o formulário enviado | Data dos commits e do envio do formulário | OBJ-08 | [F] AGENTS.md §4; README.md |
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

## 4. Fatos, Lacunas e Hipóteses

### 4.1 Fatos novos desta etapa (com origem)
| # | Fato | Origem |
|---|---|---|
| F9 | Prefixos de `raw/`: `tcg/raw/tcgplayer/group_id=24448/`, `tcg/raw/bcb_ptax/`, `tcg/raw/bcb_cdi/` | Prompt da Etapa 3; README.md |
| F10 | É obrigatório decompor a valorização em efeito carta, efeito câmbio e efeito cruzado | Prompt da Etapa 3 |
| F11 | Filtros de preço mínimo de US$ 1 e US$ 5 e exclusão de Code Card onde aplicável | Prompt da Etapa 3 |
| F12 | A carteira `selado` compra booster box em unidades inteiras, ou usa um fallback documentado em ADR | Prompt da Etapa 3 |
| F13 | A taxa de 15% é uma **taxa de venda** e há uma sensibilidade sem taxa | Prompt da Etapa 3. Isso fecha parcialmente a L8 |
| F14 | É preciso uma regra para dias sem boletim PTAX (fins de semana e feriados) | Prompt da Etapa 3 |

Os fatos F1 a F8 estão em [docs/01_objetivos_negocio.md](../docs/01_objetivos_negocio.md) §5.

### 4.2 Lacunas
| # | Lacuna | Afeta | Quem confirma |
|---|---|---|---|
| L1 | Texto das 5 perguntas | RF-11, RF-12 | Enunciado |
| L2 | Contrato de `gold_turma/carteira/` | RF-18 (bloqueado) | Professor ou turma |
| L3 | Endpoints, campos e formatos do TCGCSV, da PTAX OData e da SGS 12 | RF-01 a RF-03, RF-06 | Documentação das fontes |
| L8 | Restante da regra da taxa: se incide também na compra (a parte de venda foi confirmada, F13) | RF-17 | Enunciado |
| L9 | Data do D0 | RF-15 | Enunciado ou mentoria |
| L10 | Critério da `cesta_raras` (raridade, quantidade, pesos) e rebalanceamento | RF-15 | Enunciado ou ADR |
| L12 | Termos de uso e limites de requisição das fontes | RNF-13 | Documentação das fontes |
| L13 | Fuso horário que define a data D da coleta | RF-01 a RF-05 | Plano |
| L14 | Definição de DN (último dia com dados ou data fixa) | RF-15, RF-17 | Enunciado ou plano |
| L15 | Como identificar um Code Card nos dados | RF-11 | Dados do TCGCSV |
| L16 | Campo de preço do TCGplayer usado como referência (market, low, mid etc.) | RF-01, RF-09, RF-15 | Enunciado ou mentoria |
| L17 | Tipo de cotação PTAX (compra ou venda) e boletim usado | RF-02, RF-09 | Enunciado |
| L18 | Unidade e convenção de acúmulo do CDI (série 12) | RF-03, RF-15 | Documentação do SGS |
| L19 | Onde cada filtro de US$ 1 ou US$ 5 se aplica, em qual data e se o limite é inclusivo | RF-11 | Enunciado |
| L20 | Como identificar a booster box nos dados da coleção 24448 | RF-15 | Dados do TCGCSV |

L11 (data da primeira coleta) continua aberta em 01_objetivos_negocio.md e não afeta diretamente nenhum requisito.

### 4.3 Hipóteses (`hipótese, validação pendente`)
| # | Hipótese | Afeta | Como validar |
|---|---|---|---|
| H2 | Um dia perdido no TCGCSV não é recuperável | RF-04, RNF-02 | Documentação do TCGCSV ou mentoria |
| H6 | O professor valoriza a execução a partir do README e do `.env.example` | RNF-14 | Mentoria |
| H7 | Não existe meta de cobertura de dias coletados | RNF-02 | Enunciado ou mentoria |
| H11 | Partição de `raw/` pela data de coleta, abaixo dos prefixos de F9 | RF-05 | Decisão do plano |
| H12 | Em dia sem boletim, usar a PTAX do último dia útil anterior | RF-09 | Enunciado ou mentoria |
| H13 | Decomposição: carta `(P1−P0)·C0`, câmbio `P0·(C1−C0)`, cruzado `(P1−P0)·(C1−C0)` | RF-10 | Enunciado ou mentoria |
| H14 | Tolerância de arredondamento na reconciliação dos efeitos | RF-10 | Plano |
| H15 | A carteira `dolar` não tem custo de câmbio | RF-15 | Enunciado |
| H16 | A taxa de venda incide sobre o valor bruto da venda dos itens na liquidação em DN | RF-17 | Enunciado ou mentoria |
| H17 | As carteiras `dolar` e `cdi` não pagam a taxa de venda | RF-17 | Enunciado ou mentoria |
| H18 | Número de tentativas e intervalo entre elas em caso de falha | RNF-03 | Plano |
| H19 | Tempo máximo de reconstrução da `silver/` | RNF-04 | Medição real |
| H20 | Tempo de carregamento do dashboard | RNF-10 | Medição real |
| H21 | Meta de cobertura de testes | RNF-12 | Plano |
