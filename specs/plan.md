# Plano de arquitetura: projeto PFL 24448

> Coleção: **ME02: Phantasmal Flames**. `groupId = 24448`. Sigla **PFL**.
> Etapa 4 do SDD. Fontes: [AGENTS.md](../AGENTS.md), [docs/00_persona.md](../docs/00_persona.md), [docs/01_objetivos_negocio.md](../docs/01_objetivos_negocio.md) e [specs/spec.md](spec.md).
> Este documento define **como** atender à spec: contexto, contêineres, escolhas técnicas, organização das camadas e riscos. Tarefas T-xx ficam para a Etapa 5. ADRs só são **previstos** aqui e serão escritos na Etapa 7, exceto os que a spec exige antes de implementar.
> Convenções do texto: **[F]** marca fato com origem, **[D]** marca decisão consolidada na T-06 (spec.md §4.2), **[H]** marca `hipótese, validação pendente` e **[L]** marca `LACUNA`.
> **Revisão T-07 (2026-12-05):** o plano foi alinhado às decisões da spec §4.2. Continua aberto, por decisão, apenas o ADR-009; a §6.1 lista o que ainda depende de dado ou medição.
> **Revisão de 2026-12-08:** ADR-008 e ADR-009 aprovados; base da gold e das carteiras implementada em Python (`pfl.gold`, `pfl.carteiras`, `pfl.gold_io`, comando `build-gold`, só local). O DuckDB (E04) foi instalado em 2026-12-08 com autorização da aluna (duckdb 2.0.1) e lê os Parquet da gold.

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
    SystemDb_Ext(rustfs, "RustFS da turma", "S3, bucket tcg: raw, silver, gold, gold_turma")
    System_Ext(silvers, "Silvers dos colegas", "Somente leitura")

    Container_Boundary(b, "Sistema PFL 24448") {
        Container(sched, "Agendador diario", "Agendador de Tarefas do Windows", "Dispara pfl daily as 18:00 BRT")
        Container(cli, "CLI PFL", "Python", "Ponto de entrada unico dos comandos")
        Container(coletor, "Coletor diario", "Python + httpx + boto3", "Busca as 3 fontes e grava em raw/ sem sobrescrever")
        Container(silverb, "Construtor silver", "Python + Pydantic + pyarrow", "Bruto para Parquet validado, rejeicoes e lacunas")
        Container(goldb, "Construtor gold", "Python + DuckDB", "Esquema estrela, conversao PTAX e efeitos")
        Container(sim, "Simulador de carteiras", "Python + DuckDB", "5 carteiras x 2 cenarios de taxa")
        Container(pub, "Publicador gold_turma", "Python + boto3", "Publica carteiras no contrato da turma")
        Container(dash, "Dashboard PFL", "Streamlit + DuckDB", "5 perguntas, BRL/USD, imagem e link")
        ContainerDb(duck, "DuckDB", "Motor embarcado", "Consulta Parquet de silver e gold")
    }

    Rel(sched, cli, "daily --allow-remote-write")
    Rel(p2, cli, "Executa comandos")
    Rel(cli, coletor, "collect")
    Rel(cli, silverb, "rebuild-silver")
    Rel(cli, goldb, "build-gold")
    Rel(cli, sim, "simulate")
    Rel(cli, pub, "publish-turma")
    Rel(coletor, tcgcsv, "GET produtos e precos", "HTTPS")
    Rel(coletor, ptax, "GET boletins", "HTTPS")
    Rel(coletor, sgs, "GET CDI", "HTTPS")
    Rel(coletor, rustfs, "PUT se ausente em raw/", "S3")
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
| E06 | **Idempotência por chave determinística (fonte, data D) + PUT condicional** (`If-None-Match: *`), com fallback para `HEAD` antes do `PUT` | **Sobrescrever a chave do dia**: viola RF-04. **Chave com timestamp e dedup só na silver**: cria várias séries do mesmo dia em `raw/`, contra RF-04/CA-04.1. **Lock externo**: infraestrutura extra sem necessidade com um único executor | RF-04; RNF-01; RNF-03 | ADR-001. [F] H22 confirmada na T-17: modo `conditional` |
| E07 | **Bruto gravado byte a byte como recebido**, com metadados de coleta em S3 user-metadata e num manifesto por execução | **Envelopar a resposta num JSON próprio**: altera o bruto, contra "como recebida" (RF-01). **Metadados só em log local**: perdem-se e quebram a linhagem (RNF-11) | RF-01; RF-06 (linhagem); RNF-11 | ADR-002 |
| E08 | **httpx** com retentativas limitadas e backoff | **requests**: aceitável, mas sem timeouts por fase nem HTTP/2. **urllib**: verboso e sem retry. A quantidade de tentativas é [H] H18 | RF-01 a RF-03; RNF-03; RNF-13 | sem ADR (baixo impacto) |
| E09 | **Streamlit** para o dashboard | **Dash (Plotly)**: mais código para o mesmo resultado e menos tempo disponível. **Panel/Gradio**: menos exemplos para tabelas com imagem e link. **Notebook**: não é um dashboard de uso para P1 | RF-12 a RF-14; RNF-08 a RNF-10 | ADR-004 |
| E10 | **Agendador de Tarefas do Windows** chamando `uv run --frozen python -m pfl daily --allow-remote-write` todo dia às **18:00 BRT** [D] P24. O `daily` usa trava local, log em `.pfl/logs/` e auditoria em `.pfl/logs/daily_runs.jsonl`; o registro é gerado por `python -m pfl schedule-command` | **Airflow**: infraestrutura desproporcional ao prazo. **GitHub Actions**: exige a chave do RustFS em secrets de terceiros e acesso de rede ao RustFS a partir da nuvem; dispensado com a decisão P24 | RF-01 a RF-03 ("diário"); RNF-02; RNF-06 | ADR-005 |
| E11 | **CLI única** (`python -m pfl <comando>`) com subcomandos `collect`, `rebuild-silver`, `build-gold`, `simulate`, `publish-turma`, `dashboard`. Nomes propostos | **Scripts soltos**: sem ponto único, o que dificulta o "um comando" do RF-07. **Makefile**: pouco portável no Windows | RF-07; RNF-04; RNF-14 | sem ADR |
| E12 | **pydantic-settings** lendo variáveis de ambiente e `.env` local, que é ignorado pelo Git | **Arquivo de configuração versionado**: risco de credenciais no Git. **Ler só `os.environ`**: sem validação de tipos e sem mensagem de erro clara | RNF-06; RNF-07; R1 | sem ADR (imposto pela política) |
| E13 | **Decimal** em Python e `DECIMAL` no DuckDB para valores monetários da simulação e da decomposição | **float**: acumula erro de arredondamento e torna o CA-15.4 e o CA-10.2 frágeis. **Inteiros em centavos**: complicam multiplicações por câmbio e CDI. A precisão e a tolerância são [H] H14 | RF-10; RF-15; RF-17 | ADR-006. Tolerância proposta: 0,01 (R$ ou US$) na reconciliação dos efeitos e do caixa |
| E14 | **pytest + moto** (S3 simulado) e **fixtures** com respostas gravadas das fontes | **Testar direto no RustFS da turma**: risco de escrita no storage compartilhado. **LocalStack**: exige Docker e é mais pesado | RNF-01; RNF-03; RNF-12 | sem ADR |
| E15 | **ruff** (lint e formatação) | **black + flake8**: duas ferramentas para o que uma faz. **pylint**: lento e ruidoso | AGENTS.md §2.1 | sem ADR |
| E16 | **gitleaks** como varredura de segredos (manual e/ou pre-commit) | **detect-secrets**: exige manter um baseline. **trufflehog**: mais voltado a histórico remoto. Disponibilidade no Windows: [H] H23 | RNF-06 | sem ADR |
| E17 | **uv** com `pyproject.toml` e lockfile | **pip + requirements.txt**: sem lock reprodutível. **Poetry**: mais lento, e o uv já cobre o necessário | RNF-14 | sem ADR |
| E18 | **Silver e gold no RustFS**, no bucket `tcg`, sob `silver/<tabela>/group_id=24448/` e `gold/<tabela>/group_id=24448/` ([D] confirmado pela aluna em 2026-12-05), com cópia local opcional para desenvolvimento. A `silver/` segue o padrão comum da turma ([D] 2026-12-08, §4.3) | **Só local**: a turma e o professor não têm acesso e P3 fica sem dados. **Arquivo `.duckdb` versionado**: o `.gitignore` bloqueia `*.duckdb` e o arquivo traria dados ao Git | RF-06; RF-08; RF-18 | ADR-003. Bucket e padrão de `raw/` decididos na T-06 (L22) |
| E19 | **Registro de lacunas como tabela da silver**, derivada deterministicamente de `raw/` mais um calendário | **Planilha ou markdown manual**: não é reconstruível (RF-07) e é sujeito a esquecimento. **Banco à parte**: mais um componente | RF-19; RF-14; RNF-08 | sem ADR |
| E20 | **PTAX em dia sem boletim**: Fechamento do último dia útil anterior por `ASOF JOIN` no DuckDB (nunca uma data futura), com a data do boletim guardada | **Interpolar**: inventa um valor (AGENTS.md §4). **Deixar nulo sempre**: sem preço BRL nos fins de semana, embora o TCGplayer tenha preço | RF-09 | ADR-007. [D] P10 |
| E21 | **Regras das carteiras como parâmetros e ADRs**, não fixas no código: fallback do `selado` (ADR-008), composição da `cesta_raras` (decidida na P08, registrada no ADR-010) e estratégia `propria` (ADR-009) | **Fixar no código**: esconde decisões de negócio e dificulta mudar depois da mentoria | RF-15; RF-16; OBJ-03 | ADR-008 (fallback `selado`), ADR-009 (`propria`, obrigatório antes do código), ADR-010 (`cesta_raras`) |
| E22 | **Taxa de venda como parâmetro** (`SALE_FEE_RATE`, padrão 0,15) e cenário fixo com 0 | **Constante no código**: impede a sensibilidade pedida no CA-17.2. **Só um cenário**: viola RF-17 | RF-17 | sem ADR. Base de incidência [D] P09 |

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

O Agendador diário executa **apenas a coleta** (`pfl daily`), às 18:00 BRT. Silver, gold e simulação são reconstruídas sob demanda a partir de `raw/`, o que mantém a coleta independente das camadas seguintes.

### 4.2 `raw/`: coleta idempotente

Bucket `tcg` [D] L22. Layout implementado na T-11 [F]:

| Fonte | Prefixo | Restante da chave | Observação |
|---|---|---|---|
| TCGCSV | `raw/tcgplayer/group_id=24448/` | `dt=AAAA-MM-DD/products.json` e `dt=AAAA-MM-DD/prices.json` | JSON como recebido |
| PTAX | `raw/bcb_ptax/group_id=24448/` | `dt=AAAA-MM-DD/ptax.json` | Por coleção [D] L23; todos os boletins da janela |
| CDI | `raw/bcb_cdi/group_id=24448/` | `dt=AAAA-MM-DD/cdi.json` | Por coleção [D] L23 |

`dt` é a **data D da coleta** no fuso America/Sao_Paulo (UTC−3 fixo, `COLLECTION_UTC_OFFSET_HOURS=-3`) [D] L13. O pacote `tzdata` não está no ambiente Windows da aluna; por isso o deslocamento é fixo, equivalente ao fuso desde 2019 (spec F19).

**Regras de gravação** (E06 e E07):
1. Baixar a resposta inteira e checar se ela pode ser lida (por exemplo, se o JSON é válido) **antes** de qualquer escrita.
2. Calcular a chave determinística (fonte, D).
3. `PUT` condicional "se ausente". Se o objeto já existe, a execução registra "já coletado" e **não grava**. Nunca há `DELETE` nem sobrescrita em `raw/`.
4. Gravar os metadados de coleta (fonte, D, timestamp UTC, hash do conteúdo, status HTTP) no user-metadata do objeto e no manifesto da execução.
5. Em caso de falha, nada é gravado. O código de saída é diferente de zero e a lacuna candidata aparece na próxima reconstrução da silver.

**PTAX e CDI:** as duas séries têm histórico consultável na fonte [F] docs/fontes.md. O coletor pede uma **janela de 7 dias**, que cobre a defasagem de publicação e os fins de semana. A silver remove duplicatas pela chave natural (data de referência). Se o mesmo dia de referência vier com valores diferentes em coletas distintas, isso é registrado como conflito e não é escolhido em silêncio.

**TCGCSV:** os **produtos** de um dia perdido não são recuperáveis; os **preços** têm arquivo diário desde 2024-02-08 [F] F18. O arquivo é uma extensão opcional ("ir além") [D] P25 e o pipeline principal usa só a série própria. Por isso a coleta diária precisa rodar todo dia.

**Data de referência do TCGCSV [D] P23:** a coleta das 18:00 BRT (21:00 UTC) acontece depois da atualização diária do TCGCSV (~20:00 UTC), e o build coletado é o do próprio dia. Uma coleta antes das 20:00 UTC pode trazer o build do dia anterior; o `daily` avisa no log quando isso acontece. A `silver/` grava a data de referência do build separada de D. A coleta de 05/12 às 00:54 BRT recebe a data de referência 2026-12-04 [F]. A regra de derivação (metadado `collected-at-utc` comparado ao horário de atualização) é implementada e testada na T-20.

### 4.3 `silver/`: Parquet validado e reconstruível

- **Tabelas internas do construtor** (a T-20 trabalha com elas; desde 2026-12-08 são projetadas no padrão da turma antes de gravar, ver **Layout**):
  - `produtos`: identificação, nome, tipo, URL da imagem e URL do TCGplayer, data D e referência ao bruto;
  - `precos`: produto, `subTypeName`, data D, data de referência, todos os campos de preço USD confirmados (`market_price` é a referência [D] L16; nulos ficam NULL) e referência ao bruto;
  - `ptax`: data de referência, tipo de boletim, cotações de compra e de venda e referência ao bruto (a gold filtra o Fechamento [D] L17);
  - `cdi`: data de referência, taxa em % ao dia [D] L18 e referência ao bruto;
  - `rejeicoes`: registro original, motivo e origem;
  - `lacunas`: fonte, data, tipo e detalhe;
  - `datas_referencia` (criada na T-20): auditoria de cada objeto TCGCSV, com a data da coleta, o instante UTC, a data de negócio do build, a regra usada, se é incerta e se o objeto foi selecionado.
- **Regras da T-20/T-21:**
  - Data de referência do TCGCSV [D] P23, aprovada pela aluna em 2026-12-05: corte de publicação diária em 20:00 UTC; coleta antes do corte = build do dia UTC anterior; a partir dele = build do próprio dia; a faixa de transição das 20:00 às 21:00 UTC fica marcada como incerta. Sem o metadado `collected-at-utc`, usa D e marca incerta. `raw/` nunca é alterado.
  - Duas coletas com a mesma data de referência: vence a mais recente [D] (aprovado em 2026-12-05); a outra fica em `datas_referencia` com `selecionado = false` e o motivo.
  - PTAX: chave natural (data, tipo de boletim, data e hora), porque há 3 boletins Intermediários por dia. CDI: chave (data). Janelas sobrepostas com valores iguais não geram duplicata; valores diferentes geram `conflito` em `lacunas`, e vence a coleta mais recente.
- **Layout [D] padrão da turma (decisão de 2026-12-08, substitui o layout `build=<id>`, que nunca foi publicado):**
  - `silver/produto/group_id=24448/produto.parquet`: `product_id` int32, `group_id` int32, `nome`, `tipo_produto` (`carta` com raridade, `selado` sem), `raridade`, `numero`, `image_url`, `url`; uma linha por produto, com os atributos da data de referência mais recente;
  - `silver/preco_diario/group_id=24448/data=AAAA-MM-DD/preco.parquet`: `data` (data de referência do build, P23), `product_id`, `group_id`, `acabamento` (`subTypeName`), `market_price`, `low_price`, `mid_price`, `high_price` (double; NULL continua NULL), `moeda` = `USD`, `fonte` = `tcgplayer`, `chave_raw`;
  - `silver/cambio_diario/group_id=24448/cambio.parquet`: `data`, `cotacao_compra`, `cotacao_venda`, `data_hora_cotacao` (timestamp), `boletim` (só Fechamento, L17), `chave_raw`;
  - `silver/cdi_diario/group_id=24448/cdi.parquet`: `data`, `taxa_dia` (% ao dia, L18), `chave_raw`;
  - `silver/colecao/group_id=24448/colecao.parquet`: `group_id`, `nome`, `sigla`, `data_lancamento`, `responsavel` (`mirela_psr`);
  - `silver/quarentena/group_id=24448/quarentena.parquet`: `tabela`, `motivo`, `chave_raw`, `conteudo` (registro original), vindos das rejeições;
  - auditoria da PFL no mesmo layout: `silver/lacunas/group_id=24448/lacunas.parquet` e `silver/datas_referencia/group_id=24448/datas_referencia.parquet`.
  - O `build_id` (hash das chaves e dos SHA-256 de `raw/` mais `SILVER_RULES_VERSION`, hoje `2`) identifica o build local em `.pfl/silver/build=<id>/`, com um manifesto **só local** (`_manifest.json`). O mesmo `raw/` gera os mesmos bytes.
  - **Publicação [D]:** chave nova com `If-None-Match: *`; mesmo SHA-256, nada gravado; conteúdo diferente, substituição com `If-Match` no ETag lido. Falha do `If-Match` (412 ou sem suporte) para sem sobrescrever. O publicador recusa qualquer chave fora de `silver/<tabela>/group_id=24448/` e nunca apaga.
- Os **modelos Pydantic** ficam um por tabela, com os campos confirmados em docs/fontes.md e nas fixtures reais da T-12.
- **Reconstrução** (`rebuild-silver`): lê **só** `raw/`, sem rede às fontes. Grava num diretório temporário local (`.pfl/silver/`, ignorado pelo Git) e só troca a silver anterior (`CURRENT`) quando tudo termina bem, para não deixar uma silver pela metade. A publicação no RustFS usa PUT condicional (`If-None-Match` para criar, `If-Match` para substituir) e nunca apaga nem toca `raw/`. É determinística (RNF-05): mesma ordem, sem timestamps de execução nos dados e metadados de execução separados.
- **Linhagem**: todo registro guarda a chave do objeto bruto de origem (RNF-11).

### 4.4 `gold/`: esquema estrela lido com DuckDB

| Tabela (proposta) | Tipo | Conteúdo principal |
|---|---|---|
| `dim_produto` | Dimensão | Produto, tipo (carta, selado, Code Card), raridade (`Rarity`), número, imagem e URL [F] docs/fontes.md |
| `dim_data` | Dimensão | Data, dia útil, existência de boletim PTAX e de CDI |
| `fato_preco_diario` | Fato | Produto × acabamento × data de referência: `market_price` USD, PTAX de venda (Fechamento) usada, data do boletim, flag "PTAX anterior", preço BRL |
| `fato_mercado_diario` | Fato | Data: PTAX de compra e de venda (Fechamento) e CDI do dia (ou nulo se a fonte não publicou) |
| `fato_efeitos` | Fato | Produto × acabamento × (D0, DN): `r_usd`, `r_cambio`, cruzado e `r_brl` [D] P11 |
| `dim_carteira` | Dimensão | `selado`, `cesta_raras`, `propria`, `dolar`, `cdi`, com a referência ao ADR da regra |
| `fato_carteira_diaria` | Fato | Carteira × cenário de taxa (0,15 e 0,0) × data: valor dos ativos, caixa, total, `retorno_acumulado`, flags de fallback e de preço carry-forward |

- O formato é Parquet no RustFS, lido pelo DuckDB com `httpfs`, ou de uma cópia local.
- **Base implementada em 2026-12-08:** `build-gold` grava localmente em `.pfl/gold/<tabela>/group_id=24448/<tabela>.parquet` (atômico, determinístico) as tabelas acima, mais `fato_alocacao` (composição de cada carteira em D0, para auditoria) e `carteira_turma` (prévia local do contrato RF-18). O cálculo usa Decimal em Python (E13), e a PTAX de dia sem boletim é buscada pelo último Fechamento anterior, com a mesma semântica do `ASOF JOIN` (E20). Os valores monetários são gravados como DECIMAL(20,6) e as taxas como DECIMAL(20,10). A publicação em `gold/` e `gold_turma/` no RustFS terá gate próprio.
- Os filtros de US$ 1 e US$ 5 e a exclusão de Code Card (RF-11) são aplicados **nas consultas das perguntas**, não na gravação da gold: corte estrito em D0, `> US$ 1` na Pergunta 1 e `> US$ 5` na Pergunta 5 [D] P12.

### 4.5 Simulação de carteiras

- Lê só a gold e grava `fato_carteira_diaria`.
- **D0 e DN [D] L9, L14:** por padrão, D0 é a menor data de referência com preços TCGCSV válidos na silver e DN é a última data com dados disponíveis. `--d0` e `--dn` podem fixar outras datas para testes e auditoria.
- **Ordem do cálculo:**
  1. Alocar R$ 1.000 no D0, com a regra de cada carteira, comprando pela PTAX de **venda** e sem taxa [D] P09.
  2. Mandar a sobra para o caixa, que rende 100% do CDI.
  3. Avançar dia a dia: ativos avaliados por `unidades × market_price × (1 − taxa_venda) × PTAX_compra`; item sem preço no dia usa o último preço observado, com flag de carry-forward [D] P06; caixa acumulado por `∏(1 + taxa_dia/100)` só nos dias úteis [D] L18.
  4. Gerar os 2 cenários (`taxa_venda` 0,15 e 0,0). `dolar` e `cdi` são isentas da taxa.
- **`cesta_raras` [D] P08:** 10 cartas (pares `productId` + `subTypeName`, excluídos selados e Code Cards) de maior `market_price` em D0; desempate por `productId` e `subTypeName` crescentes, para a escolha ser determinística (RNF-05). R$ 100,00 por carta, unidades inteiras, sobra no caixa, sem rebalanceamento. Regra formalizada no [ADR-010](../docs/adr/ADR-010-carteira-cesta-raras.md) em 2026-12-12; em D0 = 04/12, o caixa inicial é R$ 456,109498.
- A `propria` verifica se existe `docs/adr/ADR-009-*.md` com a linha `**Status:** Aprovado`. Sem ele, gera o status "bloqueada: ADR ausente" (RF-16). Com ele, aplica o ADR-009: cartas prioridade, cota igual truncada no centavo, unidades inteiras, sem rebalanceamento.
- O `selado` sem booster box válida, ou com preço acima de R$ 1.000, exige o ADR-008 aprovado (mesma verificação). Sem ele, a execução falha com "fallback requer ADR-008" (CA-15.3), o que aconteceu com os dados reais antes do ADR. Com ele, compra o selado elegível de maior valor que caiba em R$ 1.000 em D0.
- **Caixa e CDI:** a taxa publicada para o dia d remunera de d ao dia seguinte; o caixa em D é `caixa_D0 × ∏(1 + taxa/100)` das taxas de [D0, D). Dia útil sem taxa publicada marca `cdi_pendente`.
- **`dolar`:** a compra é em centavos de dólar (`floor(1000 / PTAX_venda)` no centavo) e o resto vai para o caixa.

### 4.6 `gold_turma/carteira/`
- O Publicador grava **apenas** `gold_turma/carteira/group_id=24448/carteira.parquet` no bucket `tcg` [D] L2, e nunca altera nem apaga objetos de outros.
- Valida a saída contra o contrato da spec RF-18 antes de publicar (6 colunas e tipos, `retorno_acumulado = valor_brl / 1000 − 1`, cenário oficial `taxa_venda = 0.15`).

### 4.7 Dashboard PFL
- É um app Streamlit que consulta a gold via DuckDB, somente leitura.
- Um controle global de moeda (BRL padrão, USD) vale para todas as visões. O valor em USD é lido direto da gold, sem conversão de volta.
- Tem uma página ou seção por pergunta (5), com o texto literal e as métricas da spec RF-12 [D] L1, e o controle de sensibilidade da taxa (0,15 ou 0,0).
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
| RT-01 | Dia sem coleta: os **produtos** desse dia são perdidos; os preços têm arquivo opcional [F] F18 | Média | Alto | Coleta diária agendada às 18:00 desde 05/12 (T-18); registrar as lacunas; arquivo de preços só como extensão opcional (P25) | RF-01, RF-19, RNF-02 |
| RT-02 | O RustFS não suporta PUT condicional (`If-None-Match`). **Mitigado:** suporte confirmado na T-17 | Baixa | Alto | Fallback `HEAD` + `PUT` (seguro com executor único); teste de integração com o RustFS real num prefixo de teste autorizado | RF-04, RNF-01 |
| RT-03 | Colisão de chaves com outros alunos em PTAX e CDI. **Mitigado:** prefixos com `group_id=24448` [D] L23 e PUT "se ausente" | Baixa | Alto (sobrescrita ou leitura de dado alheio) | Prefixos por coleção; PUT "se ausente" | RF-04, RF-05 |
| RT-04 | Série muito curta até 12/12/2026, deixando as carteiras com poucos dias [H] H9 | Alta | Médio | Coleta diária desde 05/12; usar o histórico de PTAX e CDI; deixar o período explícito no dashboard; não extrapolar; arquivo de preços do TCGCSV só como extensão opcional [D] P25 | OBJ-02, RNF-08 |
| RT-05 | Lacunas de regra (L16, L9/L14, L10, L19, L20) atrasam a gold e a simulação | Alta | Alto | Regras parametrizadas e ADRs (E21); construir primeiro coleta e silver, que não dependem delas | RF-09 a RF-17 |
| RT-06 | Vazamento da chave do RustFS (commit, log, print no dashboard) | Baixa | Muito alto | E12, E16, revisão do `git status` antes de cada commit, nada de print de configuração; rotacionar se acontecer | RNF-06, RNF-07 |
| RT-07 | O agendador local não roda (máquina desligada ou fora da rede) | Média | Alto (lacuna permanente de produtos, ver RT-01) | `StartWhenAvailable` na tarefa; `pfl daily` manual de recuperação no mesmo dia (idempotente); auditoria em `.pfl/logs/daily_runs.jsonl` | RNF-02 |
| RT-08 | Coleta da PTAX antes da publicação do boletim do dia | Média | Baixo | Janela de datas na coleta de PTAX e CDI (§4.2); a silver resolve pela data de referência | RF-02, RF-09 |
| RT-09 | Limites de requisição ou mudança de formato das fontes (TCGCSV documentado; BCB sem limite publicado [D] L12) | Baixa | Médio | User-Agent identificado, uma coleta por dia, validação Pydantic que acusa a mudança de formato em `rejeicoes` | RNF-13, RF-06 |
| RT-10 | Imagens do TCGplayer não carregam no dashboard (hotlink ou CORS) | Média | Baixo | Aviso "imagem indisponível" e link sempre presente | RF-13 |
| RT-11 | Erro de arredondamento quebra a reconciliação dos efeitos e do CDI | Média | Médio | Decimal (E13) e tolerância de 0,01 | RF-10, RF-15 |
| RT-13 | Booster box acima de R$ 1.000 deixa o `selado` sem compra | Alta (observado em 04/12) | Médio | **Mitigado em 2026-12-08:** ADR-008 aprovado (fallback para a Elite Trainer Box em D0 = 04/12); sem ele, a carteira falha com mensagem explícita | RF-15 (CA-15.3) |
| RT-12 | Silvers dos colegas ausentes ou fora do padrão | Alta | Baixo (só as visões entre coleções) | Leitura tolerante com aviso, sem dependência para as visões da própria coleção | R7, RF-12 |

---

## 6. Pontos abertos e dependências

### 6.1 Situação depois da T-07
- **Encerradas na T-06/T-07** (spec §4.2 e §4.3): L1 a L3, L8 a L10, L12 a L23; H2 (em parte), H11 a H13, H15 a H17 e H22. L21 foi dispensada pela decisão P24 (agendador local).
- **Fechados em 2026-12-08:** ADR-009 (carteira `propria`) e ADR-008 (fallback do `selado`, RT-13), em docs/adr/.
- **DuckDB (E04):** instalado em 2026-12-08 com autorização da aluna (duckdb 2.0.1).
- **Gates da gold (T-23 a T-28, T-30, T-31):** aprovados em 2026-12-12. A simulação roda dentro de `build-gold` (não há subcomando `simulate` separado).
- **Verificação na T-37:** onde ler os dados das outras coleções (perguntas 3 a 5), tolerante à ausência (RT-12).
- **Medições e escolhas de implementação, não bloqueantes:** H6, H7, H14 (tolerância proposta 0,01), H18 a H21 e H23.

### 6.2 Dependências de ambiente
- Credenciais e permissão de escrita no RustFS da turma, configuradas no `.env` local. O agente nunca as lê.
- Python e uv instalados, mais acesso de rede às 3 fontes.
- A tarefa `PFL-24448-coleta-diaria` registrada no Agendador de Tarefas e a máquina ligada às 18:00 (E10).
- Os ADRs exigidos antes de implementar: **ADR-009** (`propria`) e **ADR-008** (fallback do `selado`), ambos aprovados em 2026-12-08. O commit do ADR-009 precisa vir antes do commit da implementação da `propria` (CA-16.2).

### 6.3 Marcos
| Data | Marco | Situação |
|---|---|---|
| **05/12/2026** | Mentoria | Decisões consolidadas na T-06 e aplicadas na T-07; primeira coleta real feita |
| 05/12/2026, 18:00 | Primeira execução agendada | Depende do registro da tarefa pela aluna (T-18) |
| **12/12/2026, 23h59** | Entrega final | Repositório público, README com os comandos, gates aprovados e lacunas documentadas |

### 6.4 Prioridade para o restante da Etapa 6
1. Registrar o agendador (T-18) e manter a coleta diária.
2. **Construtor silver** e o registro de lacunas (T-19 a T-22), já sem pendências de regra.
3. **Construtor gold** (T-23 a T-26).
4. **Simulador de carteiras** (T-27 a T-33), com ADR-008 e ADR-009.
5. **Dashboard PFL** (T-34 a T-37).
6. **Publicador gold_turma** (T-38).
