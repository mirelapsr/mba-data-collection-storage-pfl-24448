# 01 — Objetivos de negócio do projeto PFL 24448

> Coleção: **ME02: Phantasmal Flames**. `groupId = 24448`. Sigla **PFL**.
> Etapa 2 do SDD. Fontes: [AGENTS.md](../AGENTS.md) e [docs/00_persona.md](00_persona.md).
> Este documento traduz as necessidades das personas em objetivos de negócio com métricas verificáveis. **Não** traz requisitos técnicos (RF/RNF), arquitetura nem código. Esse conteúdo vem na spec (Etapa 3).
> Convenções do texto: **[F]** marca fato com origem citada, **[H]** marca `hipótese, validação pendente` e **[L]** marca `LACUNA`.

---

## 1. Objetivos de negócio

Cada objetivo indica as personas atendidas (P1 a P4, conforme [00_persona.md](00_persona.md)), uma métrica de sucesso verificável, como verificá-la e a origem.

### OBJ-01: Responder às 5 perguntas do projeto em BRL, com alternância para USD
Dar à colecionadora-investidora (P1) respostas baseadas em dados para as **5 perguntas do dashboard**, na moeda em que ela decide (BRL), sem perder a referência original em USD e com o produto identificável.

| Item | Conteúdo |
|---|---|
| Personas | P1 (principal) e P4 |
| Métrica de sucesso | 1) **5 de 5** perguntas respondidas no dashboard. 2) Cada resposta pode ser vista em **BRL (padrão)** e em **USD**. 3) Todo produto exibido mostra **imagem** e **link do TCGplayer** |
| Como verificar | Checklist manual no dashboard, com uma linha por pergunta: respondida em BRL, respondida em USD, imagem e link presentes |
| Origem | [F] AGENTS.md §1.4; P1 em 00_persona.md |
| Pendências | [L] L1: texto exato das 5 perguntas. Enquanto não for confirmado, a métrica 1 só pode ser verificada contra o enunciado oficial |

### OBJ-02: Comparar as 5 estratégias de carteira com a mesma base
Permitir que P1 decida entre colecionar (`selado`, `cesta_raras`, `propria`) e alternativas financeiras (`dolar`, `cdi`), partindo do **mesmo capital (R$ 1.000)** e da **mesma data (D0)**.

| Item | Conteúdo |
|---|---|
| Personas | P1 (principal), P3 e P4 |
| Métrica de sucesso | 1) **5 carteiras** simuladas, cada uma com valor inicial de **R$ 1.000,00 no D0**. 2) Cada carteira tem resultado em **2 cenários (com taxa de 15% e sem taxa)**, totalizando 10 resultados. 3) O saldo em caixa de cada carteira **rende CDI** |
| Como verificar | Conferir na saída da simulação: valor no D0 igual a R$ 1.000 nas 5 carteiras, presença dos 2 cenários e caixa remunerado pelo CDI do período, recalculado à mão em uma amostra de dias |
| Origem | [F] AGENTS.md §1.5; `SALE_FEE_RATE=0.15` em `.env.example` |
| Pendências | [L] L8: sobre o que a taxa de 15% incide. [L] Data do D0. [L] Critérios de composição de `selado` e `cesta_raras` e regras de rebalanceamento. Nenhuma fórmula é definida aqui |

### OBJ-03: Justificar a carteira `propria` antes de implementá-la
A estratégia própria da aluna é uma decisão de negócio. Ela precisa ser registrada **antes** de existir código, para evitar que seja ajustada depois de conhecidos os resultados.

| Item | Conteúdo |
|---|---|
| Personas | P1 e P4 |
| Métrica de sucesso | Existe um ADR da carteira `propria` cujo commit é **anterior** ao primeiro commit de código da simulação dessa carteira |
| Como verificar | Comparar no `git log` a data e a ordem do commit do ADR com a do commit de implementação |
| Origem | [F] AGENTS.md §1.5 ("propria com ADR prévio") |

### OBJ-04: Construir uma série histórica diária confiável da coleção PFL
Formar, a partir da coleta diária, um histórico de preços da PFL (24448), PTAX e CDI que não se perca, não se duplique e não seja adulterado.

| Item | Conteúdo |
|---|---|
| Personas | P2 (principal), P1 e P3 |
| Métrica de sucesso | 1) Uma **reexecução no mesmo dia não aumenta** a quantidade de registros da série daquele dia. 2) **Nenhum objeto em `raw/` é sobrescrito ou apagado**. 3) **Todo dia sem coleta ou sem dado** (TCGplayer, PTAX ou CDI) está listado como lacuna documentada. 4) Meta de cobertura (% de dias com coleta bem-sucedida): **[H]**, sem meta na fonte |
| Como verificar | 1) Rodar a coleta duas vezes no mesmo dia e comparar as contagens. 2) Comparar a listagem de `raw/` antes e depois. 3) Cruzar o calendário do período com o registro de lacunas |
| Origem | [F] AGENTS.md §1.1, §1.3 e §4; P2 em 00_persona.md |
| Pendências | [H] H2: um dia perdido no TCGplayer não é recuperável. [L] L4: tratamento de fins de semana e feriados sem PTAX/CDI |

### OBJ-05: Garantir reprodutibilidade das camadas analíticas
Qualquer pessoa autorizada, em particular o professor (P4), consegue refazer `silver/` e consultar `gold/` a partir do bruto, sem passos manuais escondidos.

| Item | Conteúdo |
|---|---|
| Personas | P2 e P4 |
| Métrica de sucesso | 1) `silver/` é reconstruída a partir de `raw/` com **um único comando**. 2) A reconstrução produz o mesmo conteúdo da `silver/` anterior para o mesmo bruto. 3) `gold/` (esquema estrela) é **legível com DuckDB**. 4) Registros inválidos na validação são **reportados**, nunca descartados em silêncio |
| Como verificar | Executar o comando de reconstrução num ambiente limpo e comparar contagens e conteúdo; abrir `gold/` no DuckDB; conferir o relatório de rejeições |
| Origem | [F] AGENTS.md §1.3 |
| Pendências | O critério de "mesmo conteúdo" (contagem, hash ou comparação linha a linha) fica para a spec |

### OBJ-06: Publicar dados comparáveis para a turma
Disponibilizar o resultado das carteiras da PFL em `gold_turma/carteira/`, para que colegas (P3) comparem coleções.

| Item | Conteúdo |
|---|---|
| Personas | P3 (principal) e P4 |
| Métrica de sucesso | A saída em `gold_turma/carteira/` **segue 100% do contrato combinado pela turma** (campos, unidades, D0 e cenários de taxa) |
| Como verificar | Validar a saída publicada contra o contrato |
| Origem | [F] AGENTS.md §1.3 |
| Pendências | [L] L2: contrato de `gold_turma/carteira/`. Sem ele, a métrica não pode ser verificada. [H] H4: uso pela turma |

### OBJ-07: Entregar com transparência, segurança e rastreabilidade
Garantir que o processo seja auditável e seguro: nenhum dado inventado, nenhuma credencial exposta e cada etapa registrada.

| Item | Conteúdo |
|---|---|
| Personas | P4 (principal) e P2 |
| Métrica de sucesso | 1) **Toda etapa** tem registro em `docs/prompts.md` (prompt literal, data, arquivos, gate). 2) **Zero** credenciais ou `.env` no histórico do Git. 3) **Todo** número sem fonte está marcado como LACUNA ou `hipótese, validação pendente` |
| Como verificar | 1) Comparar os commits com as entradas de `docs/prompts.md`. 2) Revisar o histórico com `git log --all -- .env` e buscar nomes de variáveis sensíveis nos arquivos versionados. 3) Revisar os documentos na etapa de cada gate |
| Origem | [F] AGENTS.md §3 e §4 |

### OBJ-08: Cumprir os marcos da disciplina
| Item | Conteúdo |
|---|---|
| Personas | P4 e P2 |
| Métrica de sucesso | 1) Na mentoria de **05/12/2026**, apresentar os gates aprovados, as lacunas e as dúvidas em aberto. 2) Repositório público entregue até **12/12/2026, 23h59**, com o formulário enviado |
| Como verificar | Data do último commit e do envio do formulário |
| Origem | [F] AGENTS.md §4; README.md |

### Rastreabilidade: objetivos × personas

| Objetivo | P1 | P2 | P3 | P4 |
|---|:-:|:-:|:-:|:-:|
| OBJ-01 Perguntas BRL/USD | ● | | | ○ |
| OBJ-02 5 carteiras | ● | | ○ | ○ |
| OBJ-03 ADR `propria` | ○ | | | ● |
| OBJ-04 Série diária confiável | ○ | ● | ○ | |
| OBJ-05 Reprodutibilidade | | ● | | ● |
| OBJ-06 Dados para a turma | | | ● | ○ |
| OBJ-07 Transparência e segurança | | ○ | | ● |
| OBJ-08 Marcos | | ○ | | ● |

● = persona principal; ○ = persona secundária.

---

## 2. Drivers de negócio e contexto

| # | Driver | Origem |
|---|---|---|
| D1 | **Decidir em BRL com preços em USD:** o mercado de referência (TCGplayer) cota em dólar e a decisora pensa em reais | [F] AGENTS.md §1.2 e §1.4; P1 |
| D2 | **Colecionar vs. investir:** saber se manter itens da PFL rende mais ou menos que dólar ou CDI, já descontada a taxa de venda | [F] AGENTS.md §1.5; P1 |
| D3 | **Histórico próprio:** a fonte mostra o preço do momento, então o valor do projeto depende de acumular a série diariamente | [F] pipeline diário (AGENTS.md §1.1); [H] H2 |
| D4 | **Storage compartilhado da turma:** o RustFS é um recurso comum, e erros (sobrescrita, duplicação, vazamento de chave) afetam outras pessoas | [F] AGENTS.md §1.3 e §3 |
| D5 | **Comparação entre coleções:** a turma ganha valor ao comparar carteiras de coleções diferentes com o mesmo padrão | [F] existência de `gold_turma/carteira/`; [H] H4 |
| D6 | **Avaliação acadêmica por processo:** o método SDD e a rastreabilidade fazem parte da entrega | [F] AGENTS.md §4 |

**Contexto e cronograma**
- Projeto final individual da disciplina Data Collection and Storage, do MBA em Engenharia de Dados do Mackenzie, com o Prof. Afonso. [F]
- Hoje é 04/12/2026. **Mentoria: 05/12/2026. Entrega final: 12/12/2026, 23h59.** [F] AGENTS.md §4; README.md
- Pelo prazo, a série histórica coletada pelo próprio pipeline terá **poucos dias** até a entrega. O tamanho exato depende da data da primeira coleta [L]. Isso limita conclusões de longo prazo sobre as carteiras. [H]

---

## 3. Restrições

| # | Restrição | Tipo | Origem |
|---|---|---|---|
| R1 | Nenhum segredo, credencial, chave ou `.env` no Git, em commits ou em prompts. Isso inclui a chave do RustFS da turma | Legal / segurança (política) | AGENTS.md §3 |
| R2 | `raw/` é append-only e idempotente: nunca sobrescrever, apagar ou duplicar a série do dia | Técnica | AGENTS.md §1.3 |
| R3 | Fontes fixadas: TCGplayer via TCGCSV (`group_id=24448`), PTAX via API OData e CDI via SGS série 12 | Técnica | AGENTS.md §1.2 |
| R4 | Stack definida pelo enunciado: Parquet + Pydantic (silver), esquema estrela + DuckDB (gold), dashboard em Python, RustFS da turma | Técnica | AGENTS.md §1.3 e §1.4 |
| R5 | Capital fixo de **R$ 1.000 por carteira no D0**, caixa rendendo CDI, cenários **com taxa de 15% e sem taxa** | Financeira (regra da simulação) | AGENTS.md §1.5 |
| R6 | Simulação **sem dinheiro real**: as carteiras são hipotéticas | Financeira | [H]: implícito no enunciado, validação pendente |
| R7 | Perguntas ou visões que comparam coleções **dependem dos dados de outros alunos** em `gold_turma/`, que estão fora do controle desta aluna | Técnica / dependência externa | AGENTS.md §1.3; [L] L2 |
| R8 | Uso das fontes públicas (TCGCSV, Banco Central) respeitando seus termos de uso e limites de requisição | Legal | [H]: termos e limites a confirmar [L] |
| R9 | Mentoria em 05/12/2026 e entrega em 12/12/2026, 23h59 | Prazo | AGENTS.md §4; README.md |
| R10 | O processo SDD é obrigatório: um bloco CREATE por etapa, gate aprovado antes de avançar e registro em `docs/prompts.md` | Prazo / processo | AGENTS.md §2.4 e §4 |
| R11 | Nenhum dado, métrica ou URL inventados. Lacunas ficam marcadas | Legal / integridade acadêmica | AGENTS.md §4 |

---

## 4. Fora do escopo

**Do projeto**
- Compra, venda ou recomendação real de investimentos. O projeto é uma análise e simulação acadêmica. [H]
- Coleções diferentes da ME02: Phantasmal Flames (24448). Elas só entram como dados de terceiros em `gold_turma/`. [F] AGENTS.md
- Fontes de preço além do TCGplayer/TCGCSV, como outros marketplaces ou leilões. [F] AGENTS.md §1.2
- Preenchimento ou estimativa de preços em dias sem coleta sem uma decisão documentada. [F] AGENTS.md §4
- Previsão de preços futuros. O escopo cobre histórico e simulação a partir do D0. [H]
- Qualquer alteração em dados de outros alunos no storage da turma. [F] AGENTS.md §1.3

**Desta etapa**
- Requisitos funcionais e não funcionais (RF/RNF), spec, plano, tasks, código, testes, dashboard, ATAM e ADR.
- Definição de fórmulas de rentabilidade, regra da taxa, data do D0 e composição das cestas. Isso vai para a spec e para o ADR.
- Alterações em `docs/00_persona.md`.

---

## 5. Fatos, Lacunas e Suposições

### Fatos (com origem)
| # | Fato | Origem |
|---|---|---|
| F1 | Coleção ME02: Phantasmal Flames, `groupId = 24448`, sigla PFL | AGENTS.md; README.md |
| F2 | O dashboard responde às 5 perguntas em BRL, com alternância para USD, imagem e link do TCGplayer | AGENTS.md §1.4 |
| F3 | 5 carteiras (`selado`, `cesta_raras`, `propria` com ADR prévio, `dolar`, `cdi`) com R$ 1.000 no D0 e caixa rendendo CDI | AGENTS.md §1.5 |
| F4 | Cenários com taxa de 15% e sem taxa | AGENTS.md §1.5; `.env.example` (`SALE_FEE_RATE=0.15`) |
| F5 | `raw/` append-only e idempotente; `silver/` reconstruível com um comando; `gold/` em esquema estrela com DuckDB; existe `gold_turma/carteira/` | AGENTS.md §1.3 |
| F6 | Nenhum segredo no Git | AGENTS.md §3 |
| F7 | Mentoria em 05/12/2026; entrega em 12/12/2026, 23h59 | AGENTS.md §4; README.md |
| F8 | Personas P1 a P4 e suas dores | docs/00_persona.md |

### Lacunas
| # | Lacuna | Afeta | Quem confirma |
|---|---|---|---|
| L1 | Texto exato das 5 perguntas | OBJ-01 | Enunciado da disciplina |
| L2 | Contrato de `gold_turma/carteira/` | OBJ-06, R7 | Professor ou turma |
| L3 | Endpoints e schemas do TCGCSV, da PTAX OData e da SGS 12 | OBJ-04 | Documentação das fontes |
| L4 | Tratamento de dias sem PTAX/CDI | OBJ-02, OBJ-04 | Decisão na spec |
| L8 | Sobre o que a taxa de 15% incide | OBJ-02 | Enunciado |
| L9 | Data do D0 | OBJ-02 | Enunciado ou spec |
| L10 | Critérios de composição de `selado` e `cesta_raras` e regras de rebalanceamento | OBJ-02 | Enunciado ou spec |
| L11 | Data da primeira coleta, que define o tamanho da série até a entrega | OBJ-04, D3 | Execução do pipeline |
| L12 | Termos de uso e limites de requisição das fontes | R8 | Documentação das fontes |

A numeração L1 a L8 segue a de 00_persona.md. L9 a L12 são novas desta etapa.

### Suposições (`hipótese, validação pendente`)
| # | Suposição | Como validar |
|---|---|---|
| H2 | O TCGCSV expõe só o preço corrente, então um dia perdido não é recuperável | Documentação do TCGCSV ou mentoria |
| H4 | A turma usa `gold_turma/carteira/` para comparar coleções | Professor ou turma |
| H7 | Não existe meta numérica de cobertura de dias coletados. A meta, se houver, será definida na spec | Enunciado ou mentoria |
| H8 | As carteiras são hipotéticas e não envolvem dinheiro real | Enunciado |
| H9 | Com o prazo até 12/12/2026, a série própria terá poucos dias, o que limita conclusões de longo prazo | Data da primeira coleta (L11) |
| H10 | Previsão de preços está fora do escopo | Enunciado ou mentoria |

A numeração H2 e H4 segue a de 00_persona.md. H7 a H10 são novas desta etapa.
