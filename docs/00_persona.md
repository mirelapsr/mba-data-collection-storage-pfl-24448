# 00 — Personas do projeto PFL 24448

> Coleção: **ME02: Phantasmal Flames**. `groupId = 24448`. Sigla **PFL**.
> Etapa 1 do SDD. Este documento descreve **pessoas e necessidades**. Não traz arquitetura, schemas nem código.
> Convenções do texto: **[F]** marca fato com origem citada, **[H]** marca `hipótese, validação pendente` e **[L]** marca `LACUNA`.

---

## Visão geral

| # | Persona | Tipo | Uso principal |
|---|---|---|---|
| P1 | Colecionadora-investidora PFL | Negócio (decisora) | Dashboard (5 perguntas) e comparação das 5 carteiras |
| P2 | Engenheira de dados do pipeline PFL | Operação | Coleta diária, `raw/`, `silver/` e `gold/` no RustFS |
| P3 | Colega analista da turma | Consumo agregado | `gold_turma/carteira/` para comparar coleções |
| P4 | Professor avaliador | Governança e avaliação | Reprodutibilidade, histórico SDD e entrega |

---

## P1 — Colecionadora-investidora da coleção PFL

**Quem é / papel**
Pessoa que compra, guarda e eventualmente vende cartas avulsas e produtos selados da coleção ME02: Phantasmal Flames (24448). Ela trata a coleção também como reserva de valor. Pensa em **reais (BRL)**, mas os preços de referência do TCGplayer estão em **dólar (USD)**. [F: escopo do AGENTS.md §1.2 e §1.4]

**Decisão que toma com base nos dados**
- Comprar, manter ou vender produtos **selados** versus **cartas raras** da PFL.
- Decidir se vale mais manter R$ 1.000 em uma estratégia da coleção (`selado`, `cesta_raras`, `propria`) ou em alternativas financeiras (`dolar`, `cdi`), comparando as **5 carteiras simuladas a partir de R$ 1.000 no D0**. [F: AGENTS.md §1.5]
- Avaliar se a estratégia continua vantajosa **depois da taxa de 15%** ou só no cenário sem taxa. [F: AGENTS.md §1.5]
- Responder às **5 perguntas do projeto** no dashboard. O texto exato das perguntas é [L].

**Frequência de consulta**
Consulta periódica do dashboard, alinhada à atualização diária dos dados. Com que frequência ela de fato consulta (diária, semanal, antes de cada compra) é [H].

**O que a impede hoje / dor atual**
- Os preços estão em USD, sem conversão consistente para BRL na data de cada preço (PTAX). [F: escopo]
- Não há **histórico próprio** de preços da coleção, só a cotação do momento no site. Comparar ao longo do tempo depende de anotações manuais. [H]
- Não existe uma comparação justa entre "colecionar" e "deixar no CDI/dólar" com o mesmo capital e a mesma data inicial. [F: motivação das 5 carteiras, AGENTS.md §1.5]
- O impacto de uma taxa de venda (15%) sobre o retorno real não fica visível. [F: AGENTS.md §1.5]
- Identificar o produto exige ir ao site. Ela precisa de **imagem e link do TCGplayer** junto do número. [F: AGENTS.md §1.4]

**Consequência de dado errado, incompleto, atrasado ou ausente**
- **Errado** (PTAX trocada, preço de outro produto, conversão invertida): compra ou venda pelo preço errado e conclusão falsa sobre qual carteira rende mais.
- **Incompleto** (produto ou dia faltando sem aviso): retorno das carteiras distorcido, com a carteira favorecida ou penalizada artificialmente.
- **Atrasado**: decisão tomada sobre um preço defasado num mercado que pode oscilar. A magnitude dessa oscilação é [H].
- **Ausente sem marcação**: ela confunde "sem dado" com "preço estável" e a confiança no dashboard se perde.

---

## P2 — Engenheira de dados do pipeline PFL

**Quem é / papel**
A própria aluna, no papel operacional. Mantém a coleta diária (TCGCSV `group_id=24448`, PTAX OData, CDI SGS 12), a gravação em `raw/` no RustFS da turma e as camadas `silver/`, `gold/` e `gold_turma/carteira/`. [F: AGENTS.md §1.2 e §1.3]

**Decisão que toma com base nos dados**
- Se a coleta do dia está **completa e válida** ou precisa ser reexecutada. Uma reexecução nunca pode duplicar a série do dia. [F: AGENTS.md §1.3]
- Quando **reconstruir** `silver/` a partir de `raw/` (comando único) depois de corrigir uma validação. [F: AGENTS.md §1.3]
- Como **registrar lacunas reais**, por exemplo dia sem coleta, dia sem PTAX/CDI ou produto sem preço, sem preenchê-las silenciosamente. [F: AGENTS.md §4]
- Se a saída de `gold_turma/carteira/` está pronta para ser publicada à turma.

**Frequência de atuação**
**Diária** para acompanhar a coleta [F: "pipeline diário", AGENTS.md §1.1]. Atuação sob demanda para reprocessamento e correções. Horário de execução e tempo máximo de reação a falhas são [L].

**O que a impede hoje / dor atual**
- São três fontes heterogêneas, cada uma com formato, calendário e disponibilidade próprios. Endpoints e schemas ainda são [L].
- A PTAX e o CDI não são publicados em todos os dias em que há preço do TCGplayer (fins de semana e feriados). [H] O tratamento desses dias ainda não foi decidido. [L]
- Existe o risco de **sobrescrever ou duplicar** dados brutos num storage compartilhado da turma. [F: restrição do AGENTS.md §1.3]
- As credenciais do RustFS são compartilhadas e precisam ficar fora do Git. [F: AGENTS.md §3]
- O prazo é curto: mentoria em 05/12/2026 e entrega em 12/12/2026, o que limita a profundidade da série histórica disponível. [F: AGENTS.md §4]

**Consequência de dado errado, incompleto, atrasado ou ausente**
- **Errado ou duplicado em `raw/`**: a fonte da verdade fica contaminada. Como `raw/` é append-only, o erro não pode ser simplesmente apagado e exige tratamento documentado.
- **Incompleto**: a série fica com buracos que se propagam para silver, gold, dashboard e carteiras.
- **Atrasado ou ausente**: um dia perdido de coleta do TCGplayer **não pode ser recuperado depois**, porque a fonte mostra só o preço corrente. [H]
- **Vazamento de credencial**: risco para o storage de toda a turma, com necessidade de rotacionar a chave.

---

## P3 — Colega analista da turma

**Quem é / papel**
Outro aluno ou aluna da turma, responsável por uma coleção diferente, que consome a saída padronizada em `gold_turma/carteira/` para comparar o desempenho das carteiras **entre coleções**. Usa a PFL (24448) como um dos pontos de comparação. [F: existência de `gold_turma/carteira/`, AGENTS.md §1.3] Os detalhes de como a turma vai usar essa saída são [H].

**Decisão que toma com base nos dados**
- Ranquear e comparar coleções e estratégias (`selado`, `cesta_raras`, `propria`, `dolar`, `cdi`) com a mesma base de R$ 1.000. [H]
- Decidir se os dados da PFL podem ser comparados diretamente com os da própria coleção, considerando mesmo D0, mesma regra de taxa e mesmas unidades.

**Frequência de consulta**
[L]: depende de como a turma e o professor organizarem o uso de `gold_turma/`.

**O que a impede hoje / dor atual**
- O contrato de `gold_turma/carteira/` (colunas, unidades, granularidade, D0) ainda é [L].
- Sem um padrão comum, cada aluno publica num formato e a comparação exige ajustes manuais. [H]

**Consequência de dado errado, incompleto, atrasado ou ausente**
- **Fora do contrato** (moeda, D0 ou regra de taxa diferentes): comparação entre coleções injusta ou impossível.
- **Incompleto ou ausente**: a PFL fica fora da análise comparativa da turma.
- **Errado**: o erro se propaga para conclusões de outras pessoas, não só da dona do repositório.

---

## P4 — Professor avaliador

**Quem é / papel**
O Professor Afonso, responsável pela disciplina. Avalia o projeto individual: se o pipeline funciona, se as regras de `raw/` e `silver/` foram cumpridas, se o dashboard e as carteiras existem e se o processo SDD é rastreável (`docs/prompts.md`). [F: contexto da disciplina e AGENTS.md §4] Os critérios formais de avaliação são [L].

**Decisão que toma com base nos dados**
- Se o projeto cumpre os requisitos: idempotência em `raw/`, reconstrução de `silver/` com um comando, esquema estrela lido com DuckDB, as 5 perguntas, as 5 carteiras e os cenários com e sem taxa. [F: AGENTS.md §1]
- Se as lacunas foram documentadas com honestidade em vez de preenchidas com dados inventados. [F: AGENTS.md §4]

**Frequência de atuação**
Pontual: mentoria em **05/12/2026** e avaliação após a entrega final em **12/12/2026, 23h59**. [F: AGENTS.md §4 e README]

**O que a impede hoje / dor atual**
- Projeto sem histórico rastreável não permite verificar como foi construído. [H]
- Projeto que não roda a partir do repositório (sem instruções e sem `.env.example`) não pode ser reproduzido. [H]

**Consequência de dado errado, incompleto, atrasado ou ausente**
- Entrega fora do prazo ou sem histórico prejudica a avaliação. O impacto exato na nota é [L].
- Dados inventados ou lacunas escondidas comprometem a credibilidade do projeto inteiro.

---

## Fatos, Lacunas e Suposições

### Fatos (com origem)
| # | Fato | Origem |
|---|---|---|
| F1 | Coleção ME02: Phantasmal Flames, `groupId = 24448`, sigla PFL | Prompts das Etapas 0 e 1; README.md |
| F2 | Fontes: TCGplayer/TCGCSV (`group_id=24448`), PTAX via API OData e CDI via SGS série 12 | AGENTS.md §1.2 |
| F3 | Pipeline diário, `raw/` append-only e idempotente no RustFS da turma | AGENTS.md §1.1 e §1.3 |
| F4 | `silver/` em Parquet validado com Pydantic e reconstruível de `raw/` com um comando; `gold/` em esquema estrela com DuckDB; existe `gold_turma/carteira/` | AGENTS.md §1.3 |
| F5 | Dashboard em BRL com alternância para USD, imagem e link do TCGplayer, respondendo às 5 perguntas | AGENTS.md §1.4 |
| F6 | 5 carteiras (`selado`, `cesta_raras`, `propria` com ADR prévio, `dolar`, `cdi`) com R$ 1.000 no D0, caixa rendendo CDI, cenários com taxa de 15% e sem taxa | AGENTS.md §1.5; `SALE_FEE_RATE=0.15` em `.env.example` |
| F7 | Mentoria em 05/12/2026 e entrega final em 12/12/2026, 23h59 | AGENTS.md §4; README.md |
| F8 | Credenciais do RustFS são compartilhadas pela turma e não podem ser versionadas | AGENTS.md §3 |

### Lacunas
| # | Lacuna | Quem confirma |
|---|---|---|
| L1 | Texto exato das 5 perguntas do projeto | Enunciado da disciplina |
| L2 | Contrato de `gold_turma/carteira/` (colunas, unidades, D0, granularidade) | Professor ou turma |
| L3 | Endpoints e schemas do TCGCSV, da PTAX OData e da SGS 12 | Documentação das fontes |
| L4 | Tratamento de dias sem PTAX/CDI (fins de semana e feriados) | Decisão na spec, com registro |
| L5 | Horário da coleta diária e tempo máximo de reação a falhas | Spec/plano |
| L6 | Frequência de consulta de P3 | Turma ou professor |
| L7 | Critérios formais de avaliação | Professor |
| L8 | Sobre o que a taxa de 15% incide | Enunciado |

### Suposições (`hipótese, validação pendente`)
| # | Suposição |
|---|---|
| H1 | P1 consulta o dashboard periodicamente, por exemplo antes de cada compra ou venda. A frequência real não foi confirmada |
| H2 | O TCGplayer/TCGCSV expõe só o preço corrente, então um dia sem coleta não pode ser recuperado depois |
| H3 | A PTAX e o CDI não são publicados em fins de semana e feriados, ao contrário dos preços do TCGplayer |
| H4 | Colegas da turma consomem `gold_turma/carteira/` para comparar coleções |
| H5 | Sem histórico próprio, a colecionadora depende hoje de consultas manuais e pontuais ao site |
| H6 | O professor valoriza a reprodutibilidade, com o projeto rodando a partir do repositório e do `.env.example` |
