# Plano de arquitetura: projeto PFL 24448

> Coleção: **ME02: Phantasmal Flames**. `groupId = 24448`. Sigla **PFL**.
> Etapa 4 do SDD. Fontes: [AGENTS.md](../AGENTS.md), [docs/00_persona.md](../docs/00_persona.md), [docs/01_objetivos_negocio.md](../docs/01_objetivos_negocio.md) e [specs/spec.md](spec.md).
> Este documento define **como** atender à spec: contexto, contêineres, escolhas técnicas, organização das camadas e riscos. Tarefas T-xx ficam para a Etapa 5. ADRs só são **previstos** aqui e serão escritos na Etapa 7, exceto os que a spec exige antes de implementar.
> Convenções do texto: **[F]** marca fato com origem, **[H]** marca `hipótese, validação pendente` e **[L]** marca `LACUNA`. As hipóteses da spec (H2 a H21) **continuam hipóteses** neste plano.

---

## 1. Nomes canônicos

Os mesmos nomes aparecem nos diagramas e no texto.

| Nome | Tipo C4 | Papel |
|---|---|---|
| **Colecionadora-investidora (P1)** | Pessoa | Consome o Dashboard PFL |
| **Engenheira de dados (P2)** | Pessoa | Opera a CLI PFL e o Agendador diário |
| **Colega analista da turma (P3)** | Pessoa | Consome `gold_turma/carteira/` |
| **Professor avaliador (P4)** | Pessoa | Avalia o repositório e a execução |
| **Sistema PFL 24448** | Sistema (nosso) | Pipeline, camadas, simulação e dashboard |
| **TCGCSV (TCGplayer)** | Sistema externo | Produtos e preços do `group_id=24448` |
| **BCB PTAX (OData)** | Sistema externo | Cotação USD/BRL |
| **BCB SGS (CDI, série 12)** | Sistema externo | CDI diário |
| **RustFS da turma** | Sistema externo (storage S3) | Guarda `raw/`, `silver/`, `gold/` e `gold_turma/` |
| **Silvers dos colegas** | Sistema externo (dados) | Camadas de outras coleções, só leitura |
| **Agendador diário** | Contêiner (infra local) | Dispara a coleta uma vez por dia |
| **CLI PFL** | Contêiner | Ponto de entrada único dos comandos |
| **Coletor diário** | Contêiner | Busca as 3 fontes e grava em `raw/` |
| **Construtor silver** | Contêiner | Bruto → Parquet validado com Pydantic, mais lacunas e rejeições |
| **Construtor gold** | Contêiner | Silver → esquema estrela, conversão PTAX e efeitos |
| **Simulador de carteiras** | Contêiner | As 5 carteiras × 2 cenários de taxa |
| **Publicador gold_turma** | Contêiner | Publica a saída de carteiras no contrato da turma |
| **Dashboard PFL** | Contêiner | 5 perguntas, BRL/USD, imagem e link |
| **DuckDB** | Contêiner (motor embarcado) | Lê e consulta `silver/` e `gold/` |

---

## 2. Diagramas C4

### 2.1 Contexto (C4 nível 1)

```mermaid
C4Context
    title Contexto - Sistema PFL 24448 (ME02 Phantasmal Flames)

    Person(p1, "Colecionadora-investidora (P1)", "Decide entre selados, raras, dolar e CDI")
    Person(p2, "Engenheira de dados (P2)", "Opera e mantem o pipeline")
    Person(p3, "Colega analista da turma (P3)", "Compara carteiras entre colecoes")
    Person(p4, "Professor avaliador (P4)", "Avalia reprodutibilidade e entrega")

    System(pfl, "Sistema PFL 24448", "Coleta diaria, camadas raw/silver/gold, simulacao de carteiras e dashboard")

    System_Ext(tcgcsv, "TCGCSV (TCGplayer)", "Produtos e precos do group_id=24448, em USD")
    System_Ext(ptax, "BCB PTAX (OData)", "Cotacao USD/BRL")
    System_Ext(sgs, "BCB SGS (CDI, serie 12)", "CDI diario")
    SystemDb_Ext(rustfs, "RustFS da turma", "Object storage S3 compartilhado")
    System_Ext(silvers, "Silvers dos colegas", "Camadas de outras colecoes, somente leitura")

    Rel(p1, pfl, "Consulta 5 perguntas e carteiras", "Dashboard")
    Rel(p2, pfl, "Executa coleta, reconstrucao e simulacao", "CLI")
    Rel(p4, pfl, "Clona, executa e avalia", "Git + README")
    Rel(pfl, tcgcsv, "Busca produtos e precos", "HTTPS")
    Rel(pfl, ptax, "Busca boletins PTAX", "HTTPS")
    Rel(pfl, sgs, "Busca CDI", "HTTPS")
    Rel(pfl, rustfs, "Grava e le raw, silver, gold e gold_turma", "S3 API")
    Rel(pfl, silvers, "Le para comparacao entre colecoes", "S3 API")
    Rel(silvers, rustfs, "Armazenadas em", "S3")
    Rel(p3, rustfs, "Le gold_turma/carteira/", "S3 API")
```

### 2.2 Contêineres (C4 nível 2)

```mermaid
C4Container
    title Conteineres - Sistema PFL 24448

    Person(p1, "Colecionadora-investidora (P1)")
    Person(p2, "Engenheira de dados (P2)")
    Person(p3, "Colega analista da turma (P3)")

    System_Ext(tcgcsv, "TCGCSV (TCGplayer)", "HTTPS")
    System_Ext(ptax, "BCB PTAX (OData)", "HTTPS")
    System_Ext(sgs, "BCB SGS (CDI, serie 12)", "HTTPS")
    SystemDb_Ext(rustfs, "RustFS da turma", "S3: tcg/raw, silver, gold, gold_turma")
    System_Ext(silvers, "Silvers dos colegas", "Somente leitura")

    Container_Boundary(b, "Sistema PFL 24448") {
        Container(sched, "Agendador diario", "Agendador do SO", "Dispara a CLI uma vez por dia")
        Container(cli, "CLI PFL", "Python", "Ponto de entrada unico dos comandos")
        Container(coletor, "Coletor diario", "Python + httpx + boto3", "Busca as 3 fontes e grava em raw/ sem sobrescrever")
        Container(silverb, "Construtor silver", "Python + Pydantic + pyarrow", "Bruto para Parquet validado, rejeicoes e lacunas")
        Container(goldb, "Construtor gold", "Python + DuckDB", "Esquema estrela, conversao PTAX e efeitos")
        Container(sim, "Simulador de carteiras", "Python + DuckDB", "5 carteiras x 2 cenarios de taxa")
        Container(pub, "Publicador gold_turma", "Python + boto3", "Publica carteiras no contrato da turma")
        Container(dash, "Dashboard PFL", "Streamlit + DuckDB", "5 perguntas, BRL/USD, imagem e link")
        ContainerDb(duck, "DuckDB", "Motor embarcado", "Consulta Parquet de silver e gold")
    }

    Rel(sched, cli, "Executa coleta diaria")
    Rel(p2, cli, "Executa comandos")
    Rel(cli, coletor, "collect")
    Rel(cli, silverb, "rebuild-silver")
    Rel(cli, goldb, "build-gold")
    Rel(cli, sim, "simulate")
    Rel(cli, pub, "publish-turma")
    Rel(coletor, tcgcsv, "GET produtos e precos", "HTTPS")
    Rel(coletor, ptax, "GET boletins", "HTTPS")
    Rel(coletor, sgs, "GET CDI", "HTTPS")
    Rel(coletor, rustfs, "PUT se ausente em tcg/raw/", "S3")
    Rel(silverb, rustfs, "Le raw, grava silver", "S3")
    Rel(goldb, duck, "Transforma silver em gold")
    Rel(sim, duck, "Le gold, grava carteiras")
    Rel(duck, rustfs, "Le e grava Parquet", "S3 / httpfs")
    Rel(pub, rustfs, "Grava gold_turma/carteira/", "S3")
    Rel(dash, duck, "Consulta gold")
    Rel(dash, silvers, "Le para comparacao entre colecoes", "S3")
    Rel(p1, dash, "Usa", "HTTP local")
    Rel(p3, rustfs, "Le gold_turma/carteira/", "S3")
```

> Os diagramas usam a sintaxe C4 do Mermaid, que é experimental. Se não renderizarem no visualizador usado, o conteúdo da tabela §1 vale como referência.
> As tecnologias que aparecem nos contêineres são as escolhas da §3, ainda sujeitas a ADR.

---

## 3. Escolhas técnicas

Formato: escolha | alternativas descartadas e motivo | origem | ADR previsto.

| # | Escolha | Alternativas descartadas e motivo | Origem | ADR previsto |
|---|---|---|---|---|
| E01 | **Python** como linguagem única (versão mínima a fixar; [H] 3.11+) | **R**: o dashboard precisa ser em Python, e duas linguagens complicam a entrega. **Node/TS**: Pydantic e DuckDB maduros só em Python | R4 (restrição técnica); RF-12 | sem ADR (imposto pela restrição) |
| E02 | **Pydantic v2** para validar a silver | **pandera**: fora da stack exigida. **Great Expectations**: pesado para o prazo e fora da stack | RF-06; R4 | sem ADR (imposto) |
| E03 | **Parquet via pyarrow** | **fastparquet**: menos compatível com DuckDB e Arrow. **CSV**: sem tipos e fora do requisito | RF-06; R4 | sem ADR (imposto: Parquet) |
| E04 | **DuckDB** para transformações gold e consultas do dashboard | **pandas**: memória e tipagem menos previsíveis, e duplicaria a stack já que o DuckDB é obrigatório. **Polars**: bom, mas acrescenta mais uma biblioteca sem ganho para o volume de uma coleção | RF-08; R4; RNF-05 | ADR-003 |
| E05 | **boto3** como cliente S3 do RustFS | **minio-py**: menos documentação de escrita condicional e de testes com moto. **s3fs/fsspec**: abstração de arquivo esconde a semântica de "PUT se ausente" | RF-04; RNF-01 | ADR-001 |
| E06 | **Idempotência por chave determinística (fonte, data D) + PUT condicional** (`If-None-Match: *`), com fallback para `HEAD` antes do `PUT` | **Sobrescrever a chave do dia**: viola RF-04. **Chave com timestamp e dedup só na silver**: cria várias séries do mesmo dia em `raw/`, contra RF-04/CA-04.1. **Lock externo**: infraestrutura extra sem necessidade com um único executor | RF-04; RNF-01; RNF-03 | ADR-001. [H] H22: o RustFS suporta `If-None-Match` |
| E07 | **Bruto gravado byte a byte como recebido**, com metadados de coleta em S3 user-metadata e num manifesto por execução | **Envelopar a resposta num JSON próprio**: altera o bruto, contra "como recebida" (RF-01). **Metadados só em log local**: perdem-se e quebram a linhagem (RNF-11) | RF-01; RF-06 (linhagem); RNF-11 | ADR-002 |
| E08 | **httpx** com retentativas limitadas e backoff | **requests**: aceitável, mas sem timeouts por fase nem HTTP/2. **urllib**: verboso e sem retry. A quantidade de tentativas é [H] H18 | RF-01 a RF-03; RNF-03; RNF-13 | sem ADR (baixo impacto) |
| E09 | **Streamlit** para o dashboard | **Dash (Plotly)**: mais código para o mesmo resultado e menos tempo disponível. **Panel/Gradio**: menos exemplos para tabelas com imagem e link. **Notebook**: não é um dashboard de uso para P1 | RF-12 a RF-14; RNF-08 a RNF-10 | ADR-004 |
| E10 | **Agendador do SO** (Agendador de Tarefas do Windows ou cron) chamando a CLI | **Airflow**: infraestrutura desproporcional ao prazo. **GitHub Actions**: exige a chave do RustFS em secrets de terceiros e acesso de rede ao RustFS a partir da nuvem [L] L21; pode ser reavaliado | RF-01 a RF-03 ("diário"); RNF-02; RNF-06 | ADR-005 |
| E11 | **CLI única** (`python -m pfl <comando>`) com subcomandos `collect`, `rebuild-silver`, `build-gold`, `simulate`, `publish-turma`, `dashboard`. Nomes propostos | **Scripts soltos**: sem ponto único, o que dificulta o "um comando" do RF-07. **Makefile**: pouco portável no Windows | RF-07; RNF-04; RNF-14 | sem ADR |
| E12 | **pydantic-settings** lendo variáveis de ambiente e `.env` local, que é ignorado pelo Git | **Arquivo de configuração versionado**: risco de credenciais no Git. **Ler só `os.environ`**: sem validação de tipos e sem mensagem de erro clara | RNF-06; RNF-07; R1 | sem ADR (imposto pela política) |
| E13 | **Decimal** em Python e `DECIMAL` no DuckDB para valores monetários da simulação e da decomposição | **float**: acumula erro de arredondamento e torna o CA-15.4 e o CA-10.2 frágeis. **Inteiros em centavos**: complicam multiplicações por câmbio e CDI. A precisão e a tolerância são [H] H14 | RF-10; RF-15; RF-17 | ADR-006 |
| E14 | **pytest + moto** (S3 simulado) e **fixtures** com respostas gravadas das fontes | **Testar direto no RustFS da turma**: risco de escrita no storage compartilhado. **LocalStack**: exige Docker e é mais pesado | RNF-01; RNF-03; RNF-12 | sem ADR |
| E15 | **ruff** (lint e formatação) | **black + flake8**: duas ferramentas para o que uma faz. **pylint**: lento e ruidoso | AGENTS.md §2.1 | sem ADR |
| E16 | **gitleaks** como varredura de segredos (manual e/ou pre-commit) | **detect-secrets**: exige manter um baseline. **trufflehog**: mais voltado a histórico remoto. Disponibilidade no Windows: [H] H23 | RNF-06 | sem ADR |
| E17 | **uv** com `pyproject.toml` e lockfile | **pip + requirements.txt**: sem lock reprodutível. **Poetry**: mais lento, e o uv já cobre o necessário | RNF-14 | sem ADR |
| E18 | **Silver e gold no RustFS** sob o prefixo da aluna, com cópia local opcional para desenvolvimento | **Só local**: a turma e o professor não têm acesso e P3 fica sem dados. **Arquivo `.duckdb` versionado**: o `.gitignore` bloqueia `*.duckdb` e o arquivo traria dados ao Git | RF-06; RF-08; RF-18 | ADR-003. Prefixo exato: [L] L22 |
| E19 | **Registro de lacunas como tabela da silver**, derivada deterministicamente de `raw/` mais um calendário | **Planilha ou markdown manual**: não é reconstruível (RF-07) e é sujeito a esquecimento. **Banco à parte**: mais um componente | RF-19; RF-14; RNF-08 | sem ADR |
| E20 | **PTAX em dia sem boletim**: último dia útil anterior com boletim, com a data do boletim guardada | **Interpolar**: inventa um valor (AGENTS.md §4). **Deixar nulo sempre**: sem preço BRL nos fins de semana, embora o TCGplayer tenha preço | RF-09 | ADR-007. Continua [H] H12 até a mentoria |
| E21 | **Regras das carteiras como parâmetros e ADRs**, não fixas no código: fallback do `selado`, composição da `cesta_raras` e estratégia `propria` | **Fixar no código**: esconde decisões de negócio e dificulta mudar depois da mentoria | RF-15; RF-16; OBJ-03 | ADR-008 (fallback `selado`), ADR-009 (`propria`, obrigatório antes do código), ADR-010 (`cesta_raras`) |
| E22 | **Taxa de venda como parâmetro** (`SALE_FEE_RATE`, padrão 0,15) e cenário fixo com 0 | **Constante no código**: impede a sensibilidade pedida no CA-17.2. **Só um cenário**: viola RF-17 | RF-17 | sem ADR. A base de incidência segue [H] H16 e H17 |

---

## 4. Organização do pipeline e das camadas

### 4.1 Fluxo diário

```mermaid
flowchart LR
    A[Agendador diario] --> B[CLI PFL: collect --date D]
    B --> C1[TCGCSV: produtos e precos 24448]
    B --> C2[BCB PTAX: boletins]
    B --> C3[BCB SGS: CDI serie 12]
    C1 & C2 & C3 --> R[(raw/ no RustFS<br/>PUT se ausente)]
    R --> S[CLI PFL: rebuild-silver<br/>Pydantic, rejeicoes, lacunas]
    S --> G[CLI PFL: build-gold<br/>estrela, PTAX, efeitos]
    G --> M[CLI PFL: simulate<br/>5 carteiras x 2 cenarios]
    M --> P[CLI PFL: publish-turma<br/>bloqueado ate L2]
    G --> D[Dashboard PFL]
    M --> D
```

O Agendador diário executa apenas a coleta, ou a coleta seguida de silver, gold e simulação. A decisão sai na Etapa 5, e as duas opções atendem à spec.

### 4.2 `raw/`: coleta idempotente

| Fonte | Prefixo [F] | Restante da chave [H] H11 | Observação |
|---|---|---|---|
| TCGCSV | `tcg/raw/tcgplayer/group_id=24448/` | `dt=AAAA-MM-DD/products.<ext>` e `dt=AAAA-MM-DD/prices.<ext>` | `<ext>` depende do formato da resposta [L] L3 |
| PTAX | `tcg/raw/bcb_ptax/` | `dt=AAAA-MM-DD/ptax.<ext>` | Pode ser preciso incluir `group_id=24448/` para não colidir com outros alunos [L] L23 |
| CDI | `tcg/raw/bcb_cdi/` | `dt=AAAA-MM-DD/cdi.<ext>` | Mesma observação [L] L23 |

`dt` é a **data D da coleta** e o fuso horário é [L] L13.

**Regras de gravação** (E06 e E07):
1. Baixar a resposta inteira e checar se ela pode ser lida (por exemplo, se o JSON é válido) **antes** de qualquer escrita.
2. Calcular a chave determinística (fonte, D).
3. `PUT` condicional "se ausente". Se o objeto já existe, a execução registra "já coletado" e **não grava**. Nunca há `DELETE` nem sobrescrita em `tcg/raw/`.
4. Gravar os metadados de coleta (fonte, D, timestamp UTC, hash do conteúdo, status HTTP) no user-metadata do objeto e no manifesto da execução.
5. Em caso de falha, nada é gravado. O código de saída é diferente de zero e a lacuna candidata aparece na próxima reconstrução da silver.

**PTAX e CDI:** as duas séries têm histórico consultável na fonte [H]. Por isso o coletor pode pedir uma **janela** de datas, por exemplo do D0 até D. A silver remove duplicatas pela chave natural (data de referência). Se o mesmo dia de referência vier com valores diferentes em coletas distintas, isso é registrado como conflito e não é escolhido em silêncio. O tamanho da janela fica para a Etapa 5.

**TCGCSV:** como o histórico pode não ser recuperável [H] H2, **a coleta precisa começar o quanto antes**. Cada dia sem coleta tende a ser uma lacuna permanente.

### 4.3 `silver/`: Parquet validado e reconstruível

- **Tabelas** (nomes propostos):
  - `produtos`: identificação, nome, tipo, URL da imagem e URL do TCGplayer, data D e referência ao bruto;
  - `precos`: produto, data D, preço USD por campo de preço [L] L16 e referência ao bruto;
  - `ptax`: data de referência, cotação [L] L17 e referência ao bruto;
  - `cdi`: data de referência, taxa [L] L18 e referência ao bruto;
  - `rejeicoes`: registro original, motivo e origem;
  - `lacunas`: fonte, data, tipo e detalhe.
- Os **modelos Pydantic** ficam um por tabela. Os campos definitivos dependem de L3 e são fechados **depois de inspecionar respostas reais** das fontes, nunca antes.
- **Reconstrução** (`rebuild-silver`): lê **só** `tcg/raw/`, sem rede às fontes. Grava num diretório temporário e só troca a silver anterior quando tudo termina bem, para não deixar uma silver pela metade. É determinística (RNF-05): mesma ordem, sem timestamps de execução nos dados e metadados de execução separados.
- **Linhagem**: todo registro guarda a chave do objeto bruto de origem (RNF-11).

### 4.4 `gold/`: esquema estrela lido com DuckDB

| Tabela (proposta) | Tipo | Conteúdo principal |
|---|---|---|
| `dim_produto` | Dimensão | Produto, tipo (booster box, carta, Code Card…) [L] L15 e L20, raridade [L], imagem, URL |
| `dim_data` | Dimensão | Data, dia útil, existência de boletim PTAX e de CDI |
| `fato_preco_diario` | Fato | Produto × data: preço USD, PTAX usada, data do boletim, flag "PTAX anterior", preço BRL |
| `fato_mercado_diario` | Fato | Data: PTAX e CDI do dia (ou nulo se a fonte não publicou) |
| `fato_efeitos` | Fato | Produto × (t0, t1): efeitos carta, câmbio e cruzado, conforme H13 |
| `dim_carteira` | Dimensão | `selado`, `cesta_raras`, `propria`, `dolar`, `cdi`, com a referência ao ADR da regra |
| `fato_carteira_diaria` | Fato | Carteira × cenário de taxa × data: valor dos ativos, caixa, total e flag de fallback |

- O formato é Parquet no RustFS, lido pelo DuckDB com `httpfs`, ou de uma cópia local.
- Os filtros de US$ 1 e US$ 5 e a exclusão de Code Card (RF-11) são aplicados **nas consultas das perguntas**, não na gravação da gold. Assim a gold continua completa e o filtro de cada pergunta segue L19.

### 4.5 Simulação de carteiras

- Lê só a gold e grava `fato_carteira_diaria`.
- O D0 e o DN são parâmetros, sem valor padrão inventado [L] L9 e L14. Sem esses parâmetros, a execução falha com mensagem clara.
- **Ordem do cálculo:**
  1. Alocar R$ 1.000 no D0, com a regra de cada carteira.
  2. Mandar a sobra para o caixa.
  3. Avançar dia a dia, atualizando os ativos pelo preço BRL e o caixa pelo CDI (convenção [L] L18).
  4. Em DN, liquidar nos 2 cenários (taxa do parâmetro e 0).
- A `propria` verifica se o ADR-009 existe (por exemplo, o arquivo `docs/adr/ADR-009*.md` presente). Sem ele, gera o status "bloqueada: ADR ausente" (RF-16).
- O `selado` sem booster box válida, ou com preço acima de R$ 1.000, exige o ADR-008. Sem ele, a execução falha (CA-15.3).

### 4.6 `gold_turma/carteira/`
- O Publicador grava **apenas** sob a área da aluna dentro de `gold_turma/carteira/` [L] L2 e L22, e nunca altera nem apaga objetos de outros.
- Valida a saída contra o contrato da turma antes de publicar. **Fica bloqueado até o contrato existir** (RF-18).

### 4.7 Dashboard PFL
- É um app Streamlit que consulta a gold via DuckDB, somente leitura.
- Um controle global de moeda (BRL padrão, USD) vale para todas as visões. O valor em USD é lido direto da gold, sem conversão de volta.
- Tem uma página ou seção por pergunta (5), com o texto em [L] L1.
- Mostra imagem e link por produto, com o aviso "imagem indisponível" quando faltar a URL.
- O cabeçalho mostra o período, a data da última coleta, o número de lacunas e se foi usada a PTAX de um dia anterior.
- As visões que comparam coleções leem os **Silvers dos colegas** ou `gold_turma/` em modo somente leitura. Se esses dados estiverem ausentes, a visão mostra um aviso e não quebra o app.

### 4.8 Estrutura de diretórios prevista

Será criada nas etapas seguintes. Nada é criado agora.

```
src/pfl/            # pacote: config, storage, coletores, silver, gold, carteiras, publicador, cli
src/pfl/dashboard/  # app Streamlit
tests/              # pytest + moto + fixtures de respostas das fontes
docs/adr/           # ADR-001 ... ADR-010
```

### 4.9 Segredos
- As credenciais do RustFS (`RUSTFS_*`) vêm só do ambiente e do `.env` local, que é ignorado pelo Git (E12).
- Os logs nunca imprimem valores de variáveis sensíveis.
- O gitleaks roda antes de cada commit de código (E16).
- O plano não contém nenhum valor de credencial, endpoint ou bucket.

---

## 5. Riscos técnicos iniciais

| # | Risco | Prob. | Impacto | Mitigação | Ligação |
|---|---|---|---|---|---|
| RT-01 | O TCGCSV não guarda histórico, e cada dia sem coleta é perdido para sempre [H] H2 | Média [H] | Alto | Começar a coleta diária **o quanto antes**, mesmo antes da silver e da gold estarem prontas; registrar as lacunas | RF-01, RF-19, RNF-02 |
| RT-02 | O RustFS não suporta PUT condicional (`If-None-Match`) [H] H22 | Média | Alto | Fallback `HEAD` + `PUT` (seguro com executor único); teste de integração com o RustFS real num prefixo de teste autorizado | RF-04, RNF-01 |
| RT-03 | Colisão de chaves com outros alunos em `tcg/raw/bcb_ptax/` e `tcg/raw/bcb_cdi/`, prefixos possivelmente compartilhados [L] L23 | Média | Alto (sobrescrita ou leitura de dado alheio) | Confirmar a convenção na mentoria; PUT "se ausente" evita sobrescrever; incluir `group_id=24448` na chave, se for o caso | RF-04, RF-05 |
| RT-04 | Série muito curta até 12/12/2026, deixando as carteiras com poucos dias [H] H9 | Alta | Médio | Coletar já; usar o histórico de PTAX e CDI; deixar o período explícito no dashboard; não extrapolar | OBJ-02, RNF-08 |
| RT-05 | Lacunas de regra (L16, L9/L14, L10, L19, L20) atrasam a gold e a simulação | Alta | Alto | Regras parametrizadas e ADRs (E21); construir primeiro coleta e silver, que não dependem delas | RF-09 a RF-17 |
| RT-06 | Vazamento da chave do RustFS (commit, log, print no dashboard) | Baixa | Muito alto | E12, E16, revisão do `git status` antes de cada commit, nada de print de configuração; rotacionar se acontecer | RNF-06, RNF-07 |
| RT-07 | O agendador local não roda (máquina desligada ou fora da rede) | Média | Alto (lacuna permanente, ver RT-01) | Coleta manual de recuperação no mesmo dia (idempotente); alerta simples por log; avaliar agendador remoto [L] L21 | RNF-02 |
| RT-08 | Coleta da PTAX antes da publicação do boletim do dia | Média | Baixo | Janela de datas na coleta de PTAX e CDI (§4.2); a silver resolve pela data de referência | RF-02, RF-09 |
| RT-09 | Limites de requisição ou mudança de formato das fontes [L] L12 | Baixa | Médio | User-Agent identificado, uma coleta por dia, validação Pydantic que acusa a mudança de formato em `rejeicoes` | RNF-13, RF-06 |
| RT-10 | Imagens do TCGplayer não carregam no dashboard (hotlink ou CORS) | Média | Baixo | Aviso "imagem indisponível" e link sempre presente | RF-13 |
| RT-11 | Erro de arredondamento quebra a reconciliação dos efeitos e do CDI | Média | Médio | Decimal (E13) e tolerância documentada [H] H14 | RF-10, RF-15 |
| RT-12 | Silvers dos colegas ausentes ou fora do padrão | Alta | Baixo (só as visões entre coleções) | Leitura tolerante com aviso, sem dependência para as visões da própria coleção | R7, RF-12 |

---

## 6. Pontos abertos e dependências

### 6.1 Lacunas e hipóteses que este plano **não** resolve
- **Da spec, ainda abertas:** L1, L2, L3, L8, L9, L10, L12 a L20; H2, H6, H7 e H11 a H21. A pauta da mentoria está em `docs/prompts.md` (Etapa 3).
- **Novas desta etapa:**

| # | Item | Tipo | Afeta |
|---|---|---|---|
| L21 | Se o RustFS é acessível de fora da rede local, o que viabilizaria um agendador remoto | LACUNA | E10, RT-07 |
| L22 | Prefixo da aluna para `silver/`, `gold/` e `gold_turma/carteira/` no RustFS | LACUNA | E18, §4.6 |
| L23 | Se `tcg/raw/bcb_ptax/` e `tcg/raw/bcb_cdi/` são compartilhados pela turma ou ficam por coleção | LACUNA | §4.2, RT-03 |
| H22 | O RustFS suporta PUT condicional (`If-None-Match: *`) | Hipótese | E06, RT-02 |
| H23 | O gitleaks está disponível e funciona no ambiente Windows da aluna | Hipótese | E16 |

### 6.2 Dependências de ambiente
- Credenciais e permissão de escrita no RustFS da turma, configuradas no `.env` local. O agente nunca as lê.
- Python e uv instalados, mais acesso de rede às 3 fontes.
- Uma máquina ligada no horário da coleta diária (E10).
- Os ADRs exigidos antes de implementar: **ADR-009** (`propria`) e **ADR-008** (fallback do `selado`, se for necessário).

### 6.3 Marcos
| Data | Marco | O que este plano precisa ter até lá |
|---|---|---|
| **05/12/2026** | Mentoria | Levar a pauta de lacunas, mais L21 a L23 e H22. Com as respostas, atualizar a spec e o plano numa revisão própria |
| Logo após a aprovação das tasks | Início da coleta real | RT-01 e RT-04: cada dia sem coleta reduz a série |
| **12/12/2026, 23h59** | Entrega final | Repositório público, README com os comandos, gates aprovados e lacunas documentadas |

### 6.4 Prioridade sugerida para a Etapa 5
Proposta para orientar as tasks. Ainda não são tarefas.
1. Configuração, storage e o **Coletor diário**, com testes de idempotência (é o maior risco temporal).
2. **Construtor silver** e o registro de lacunas.
3. **Construtor gold**.
4. **Simulador de carteiras**, dependente das respostas da mentoria e dos ADRs.
5. **Dashboard PFL**.
6. **Publicador gold_turma**, dependente de L2.
