# Histórico de prompts (SDD)

Registro cronológico dos prompts usados na construção do projeto PFL 24448, conforme o §4 do [AGENTS.md](../AGENTS.md). Cada etapa traz o prompt literal, a data, os arquivos gerados e o resultado do gate, para que todo o caminho possa ser refeito.

---

## Etapa 0: Governança (AGENTS.md)

**Data:** 2026-12-04

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Você cria apenas os arquivos solicitados nesta etapa (Etapa 0: AGENTS.md e, se fizer sentido no VS Code/Claude, CLAUDE.md referenciando AGENTS.md), sem escrever código de aplicação, sem criar arquivos das etapas futuras e sem executar comandos destrutivos.

[R] Pedido
Crie o arquivo AGENTS.md na raiz do repositório para governar a construção do projeto final individual da coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). O documento deve definir de forma clara e objetiva:
1. Escopo do projeto: pipeline diário de coleta (TCGplayer/TCGCSV para group_id=24448, PTAX do Banco Central via API OData e CDI do Banco Central via SGS série 12), gravação bruta idempotente no RustFS da turma (sem sobrescrever/apagar raw/ e sem duplicar séries no mesmo dia), camadas silver (Parquet validado com Pydantic, reconstruível do bruto com um único comando), gold (esquema estrela lido com DuckDB) e gold_turma/carteira/, dashboard em Python respondendo às 5 perguntas em BRL com alternância para USD (mostrando imagem e link do TCGplayer) e simulação das 5 carteiras partindo de R$ 1.000 no D0 (selado, cesta_raras, propria com ADR prévio, dolar e cdi, com caixa rendendo CDI e análise com taxa de 15% e sem taxa).
2. Comandos permitidos e gates por etapa: comandos de inspeção/leitura, formatação/lint, testes com pytest e execução de etapas/gates aprovados; exigência de que cada etapa passe no seu gate antes de avançar.
3. Política de segredos: proibição absoluta de versionar .env, chaves, senhas ou credenciais (incluindo a chave do RustFS da turma) no Git ou em commits/prompts; uso de .env.example e variáveis de ambiente/secrets locais.
4. Regras SDD e histórico: um bloco CREATE por etapa, revisão do aluno antes de avançar, sem inventar dados ou métricas (marcar lacunas ou "hipótese, validação pendente" quando faltar confirmação), registro em docs/prompts.md com o prompt recebido (literal), data e arquivos gerados, além da documentação de lacunas reais da série e preparação para a mentoria em 05/12/2026 e entrega final até 12/12/2026 às 23h59.
5. Convenção de commits: padrão de mensagens de commit citando tarefa/requisito quando aplicável (ex.: tipo(T-xx): descrição [RF-yy]) e um commit por etapa/tarefa revisada.

[E] Exemplos
- Regra de registro em docs/prompts.md: ao fim de cada etapa, acrescentar o prompt literal, a data e os arquivos gerados para permitir refazer o caminho da construção.
- Exemplo de formato de commit: feat(T-01): implementa gravador idempotente em raw [RF-02].

[A] Ajustes
- Não invente URLs de API, schemas exatos ainda não confirmados ou valores ausentes; deixe claro o que depende de confirmação na documentação/ambiente do projeto.
- Não leia nem exiba conteúdo do arquivo .env.
- Crie apenas AGENTS.md (e, se aplicável, CLAUDE.md importando @AGENTS.md); não crie ainda persona, objetivos, spec, plan, tasks ou src/.

[T] Tipo de saída
Crie os arquivos solicitados no workspace e, na resposta em português, resuma o que foi criado e forneça o registro pronto para acrescentar em docs/prompts.md (prompt literal, data e arquivos gerados).

[E] Extras
Ao final da resposta, indique claramente o gate de validação desta Etapa 0 para eu revisar antes de darmos o próximo passo.
```

**Prompts de revisão da mesma etapa (literais):**

```text
verifique se o .env e ignore aparecem agora
```

```text
remover do AGENTS.md a menção de que o .gitignore estava vazio, atualizar/criar o docs/prompts.md com o registro da Etapa 0 e fazer o commit da etapa (ex.: docs(T-00): cria AGENTS.md e CLAUDE.md de governanca).
```

**Arquivos gerados ou alterados:**
- `AGENTS.md`: criado. Depois, a menção ao `.gitignore` vazio foi trocada por uma regra de verificação com `git check-ignore`.
- `CLAUDE.md`: criado. Importa `@AGENTS.md`.
- `docs/prompts.md`: criado com este registro.
- `.gitignore`, `.env.example`, `README.md`: preenchidos pela aluna e incluídos no commit da etapa.

**Verificações:**
- O `git check-ignore -v .env` resolve pela regra `.gitignore:2:.env`, ou seja, o `.env` está ignorado.
- O `.env.example` continua versionado e tem as credenciais do RustFS vazias.
- O `.env` não existe no diretório e não foi lido.

**Lacunas registradas** (todas "a confirmar"):
- Endpoints e schemas do TCGCSV, da PTAX (OData) e da SGS 12.
- Texto das 5 perguntas.
- Sobre o que a taxa de 15% incide.
- Contrato de `gold_turma/carteira/`.
- Layout das chaves em `raw/`.
- Biblioteca do dashboard.

**Gate:** aprovado pela aluna em 2026-12-04.

**Commit:** `docs(T-00): cria AGENTS.md e CLAUDE.md de governanca`

---

## Etapa 1: Personas (docs/00_persona.md)

**Data:** 2026-12-04

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um analista de requisitos de dados atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Nesta etapa você descreve apenas pessoas e suas necessidades de negócio/operação em relação ao projeto da coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Você não escreve código, não cria arquivos das etapas seguintes (objetivos, spec, plan, tasks, src, tests, dashboard, ATAM, ADR) e não executa comandos destrutivos.

[R] Pedido
Crie o arquivo docs/00_persona.md descrevendo as personas do projeto individual da coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Para cada persona, apresente de forma clara e objetiva:
- Quem é / papel no contexto do projeto e da coleção PFL (24448);
- Decisão que toma com base nos dados (e nas 5 perguntas / 5 carteiras de R$ 1.000 do projeto);
- Frequência de consulta ou atuação;
- O que a impede hoje de decidir ou operar com dados / dor atual;
- Consequência de dado errado, incompleto, atrasado ou ausente.

Inclua a persona do colecionador/investidor (que toma decisões sobre cartas e produtos selados da coleção 24448 e compara estratégias de carteira com base em dados) e, se fizer sentido para o pipeline e uso das camadas/turma, também personas operacionais/de consumo (como quem mantém o pipeline/lakehouse e quem consome/compara dados agregados da turma), mantendo o foco na coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL).

[E] Exemplos
- Formato claro por persona com os campos pedidos (papel, decisão, frequência, impedimento/dor atual, consequência de dado ruim/ausente).
- Seção final separando explicitamente Fatos, Lacunas e Suposições, indicando com origem o que veio do contexto/regras e marcando como "hipótese, validação pendente" qualquer número, frequência ou prazo sem fonte explícita.

[A] Ajustes
- Leia AGENTS.md antes de atuar e siga todas as regras dele e de segurança (nunca ler ou exibir .env).
- Não invente números, volumes, frequências exatas, SLAs ou métricas; quando não houver origem explícita, escreva "hipótese, validação pendente" ou marque como LACUNA.
- Não proponha arquitetura detalhada, esquemas de banco/lakehouse nem código nesta etapa.
- Crie apenas docs/00_persona.md nesta etapa (e forneça o bloco de registro pronto para eu acrescentar em docs/prompts.md e fazer o commit da etapa após revisão).

[T] Tipo de saída
Crie docs/00_persona.md e, na resposta em português, resuma o conteúdo criado, aponte eventuais lacunas/suposições identificadas, forneça o registro pronto para docs/prompts.md e liste o gate de validação da Etapa 1 para minha revisão antes de avançarmos.

[E] Extras
Pare ao final desta resposta e aguarde a minha revisão/aprovação do gate antes de passar para a Etapa 2 (docs/01_objetivos_negocio.md).
```

**Prompt de revisão da mesma etapa (literal):**

```text
Acrescente o registro da etapa em docs/prompts.md e faça o commit da Etapa 1 (ex.: docs(T-01): cria persona do projeto em docs/00_persona.md).
```

**Arquivos gerados ou alterados:**
- `docs/00_persona.md`: criado.
- `docs/prompts.md`: registro da Etapa 1 acrescentado.

**Conteúdo:** 4 personas:
- P1: colecionadora-investidora PFL.
- P2: engenheira de dados do pipeline.
- P3: colega analista da turma.
- P4: professor avaliador.

Inclui a seção Fatos (8), Lacunas (8) e Suposições (6).

**Principais lacunas:**
- L1: texto das 5 perguntas.
- L2: contrato de `gold_turma/carteira/`.
- L3: endpoints e schemas.
- L4: tratamento de dias sem PTAX/CDI.
- L8: sobre o que a taxa de 15% incide.

**Gate:** aprovado pela aluna em 2026-12-04.

**Commit:** `docs(T-01): cria persona do projeto em docs/00_persona.md`

---

## Etapa 2: Objetivos de negócio (docs/01_objetivos_negocio.md)

**Data:** 2026-12-04

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um product owner técnico de uma equipe de dados atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Nesta etapa você traduz as necessidades da persona em docs/01_objetivos_negocio.md. Você não escreve requisitos técnicos detalhados (RF/RNF), não cria spec/plan/tasks/código/testes/dashboard/ATAM/ADR e não executa comandos destrutivos.

[R] Pedido
Crie o arquivo docs/01_objetivos_negocio.md a partir de AGENTS.md e docs/00_persona.md para o projeto individual da coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Inclua de forma clara e estruturada:
1. Objetivos de negócio ligados às cinco perguntas do dashboard e às cinco carteiras de R$ 1.000 (selado, cesta_raras, propria com ADR prévio, dolar e cdi, com caixa rendendo CDI e análise com taxa de 15% e sem taxa), cada um com métrica de sucesso verificável e origem.
2. Drivers de negócio e contexto do projeto (incluindo mentoria em 05/12/2026 e entrega final em 12/12/2026 às 23h59).
3. Restrições (classificadas por tipo — técnica, financeira, legal, prazo — e com origem), incluindo a política de segredos (sem segredos/credenciais no Git) e a dependência de dados da turma para perguntas/visões que exigem comparação entre coleções.
4. O que fica fora do escopo do projeto/etapa.

[E] Exemplos
- Cada objetivo com métrica verificável; se não houver meta numérica fechada na fonte, escreva explicitamente "hipótese, validação pendente" e indique como medir/validar.
- Cada restrição com tipo (técnica, financeira, legal, prazo) e origem.
- Seção separando explicitamente Fatos, Lacunas e Suposições ao final.

[A] Ajustes
- Leia AGENTS.md e docs/00_persona.md antes de atuar; preserve docs/00_persona.md sem alterá-lo.
- Não invente números, SLAs, prazos ou fórmulas não confirmados; quando faltar dado/confirmação, marque como LACUNA ou "hipótese, validação pendente".
- Nunca leia ou exiba valores de .env.
- Crie apenas docs/01_objetivos_negocio.md nesta etapa (não crie arquivos das próximas etapas nem faça commit sem autorização).

[T] Tipo de saída
Crie docs/01_objetivos_negocio.md e, na resposta em português, resuma o conteúdo criado, aponte lacunas/suposições, forneça o registro pronto para acrescentar em docs/prompts.md e liste o gate de validação da Etapa 2 para minha revisão.

[E] Extras
Pare ao final desta resposta e aguarde a minha revisão e aprovação do gate antes de avançar para a Etapa 3 (specs/spec.md).
```

**Prompt de revisão da mesma etapa (literal):**

```text
aprovado, acrescente o registro da etapa em docs/prompts.md e faça o commit (docs(T-02): cria objetivos de negocio em docs/01_objetivos_negocio.md
```

**Arquivos gerados ou alterados:**
- `docs/01_objetivos_negocio.md`: criado.
- `docs/prompts.md`: registro da Etapa 2 acrescentado.

**Conteúdo:**
- 8 objetivos (OBJ-01 a OBJ-08), cada um com métrica, forma de verificação e origem.
- Matriz de objetivos × personas.
- 6 drivers de negócio.
- 11 restrições, com tipo e origem.
- Fora do escopo.
- Fatos (8), Lacunas (9) e Suposições (6).

**Principais lacunas:**
- L1: texto das 5 perguntas.
- L2: contrato de `gold_turma/carteira/`.
- L8: sobre o que a taxa de 15% incide.
- L9: data do D0.
- L10: composição das cestas e rebalanceamento.
- L11: data da primeira coleta.
- L12: termos de uso e limites das fontes.

**Gate:** aprovado pela aluna em 2026-12-04.

**Commit:** `docs(T-02): cria objetivos de negocio em docs/01_objetivos_negocio.md`

---

## Etapa 3: Especificação (specs/spec.md)

**Data:** 2026-12-04

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um analista de requisitos de sistemas de dados atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Nesta etapa você escreve apenas a especificação de requisitos em specs/spec.md a partir de AGENTS.md, docs/00_persona.md e docs/01_objetivos_negocio.md. Você não cria planos de arquitetura/diagramas C4 (Etapa 4), não cria tarefas T-xx (Etapa 5), não escreve código de aplicação/testes/dashboard (Etapa 6), não cria ATAM/ADR/rastreabilidade (Etapa 7) e não executa comandos destrutivos.

[R] Pedido
Crie o arquivo specs/spec.md para o projeto individual da coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Inclua de forma clara e estruturada:
1. Requisitos funcionais (RF-xx), cada um vinculado a pelo menos um objetivo de negócio (OBJ-xx) e com critério de aceite verificável no formato Dado / Quando / Então (com estado inicial, ação e resultado observável que um comando ou teste possa conferir), cobrindo:
   - Coleta diária da coleção 24448 via TCGplayer/TCGCSV, PTAX do Banco Central (API OData) e CDI do Banco Central (SGS série 12), com repetição segura e idempotência (sem sobrescrever/apagar raw/ e sem duplicar séries em reexecuções no mesmo dia);
   - Organização das camadas em raw/ (tcg/raw/tcgplayer/group_id=24448/..., tcg/raw/bcb_ptax/..., tcg/raw/bcb_cdi/...), silver/ (Parquet validado com Pydantic, reconstruível a partir do bruto com um único comando), gold/ (esquema estrela lido com DuckDB) e gold_turma/carteira/;
   - Conversão USD -> BRL pela PTAX (com regra para fins de semana e feriados sem boletim), separação da valorização em efeitos (carta, câmbio e cruzado), filtros de preço mínimo em dólar (US$ 1 e US$ 5) e exclusão de Code Card onde aplicável;
   - Dashboard respondendo às 5 perguntas em BRL com alternância para USD, exibindo imagem e link do produto no TCGplayer;
   - Simulação das 5 carteiras partindo de R$ 1.000 no D0 (selado com booster box em unidades inteiras ou fallback documentado em ADR, cesta_raras, propria com ADR prévio, dolar e cdi), considerando compra/venda, taxa de venda (parâmetro de 15% e sensibilidade sem taxa) e sobra em caixa rendendo CDI;
   - Registro de lacunas reais da série sem inventar dados e bloqueio/documentação prévia via ADR para a carteira propria.
2. Requisitos não funcionais (RNF-xx), cada um vinculado a OBJ-xx e com meta/critério mensurável ou explicitamente marcado como "hipótese, validação pendente" quando não houver número fechado na fonte, além da forma de medir, cobrindo confiabilidade/idempotência, reprocessamento/reconstrução, segurança/segredos (zero credenciais/segredos no Git), usabilidade/clareza de lacunas e prazos (mentoria em 05/12/2026 e entrega final em 12/12/2026 às 23h59).
3. Matriz de rastreabilidade RF/RNF × OBJ-xx (e personas atendidas).

[E] Exemplos
- Critério de aceite em Dado / Quando / Então observável:
  Dado que já existe uma coleta bruta gravada em raw/ para a data D e a coleção 24448
  Quando o coletor é reexecutado no mesmo dia D
  Então os objetos existentes em raw/ não são apagados nem sobrescritos e a série não é duplicada.
- RNF com número ou marcação explícita: quando não houver número fechado na fonte, declarar "hipótese, validação pendente" e como medir.

[A] Ajustes
- Leia AGENTS.md, docs/00_persona.md e docs/01_objetivos_negocio.md antes de atuar; não altere docs/00_persona.md nem docs/01_objetivos_negocio.md.
- Não invente URLs de API, schemas exatos ainda não confirmados, fórmulas não fechadas ou metas numéricas inexistentes; marque explicitamente como LACUNA ou "hipótese, validação pendente".
- Nunca leia ou exiba valores de .env.
- Crie apenas specs/spec.md nesta etapa (não crie plan.md, tasks.md, src/, tests/, dashboard/, ATAM, ADR nem faça commit sem autorização).

[T] Tipo de saída
Crie specs/spec.md e, na resposta em português, resuma o conteúdo criado, aponte lacunas/hipóteses críticas, forneça o registro pronto para acrescentar em docs/prompts.md e liste o gate de validação da Etapa 3 para minha revisão.

[E] Extras
Pare ao final desta resposta e aguarde a minha revisão e aprovação do gate antes de avançar para a Etapa 4 (specs/plan.md).
```

**Prompt de revisão da mesma etapa (literal):**

```text
acrescente o registro da etapa em docs/prompts.md e faça o commit (docs(T-03): cria especificacao de requisitos em specs/spec.md), levando as lacunas abertas para esclarecer na mentoria de amanhã (05/12/2026
```

**Arquivos gerados ou alterados:**
- `specs/spec.md`: criado.
- `docs/prompts.md`: registro da Etapa 3 e pauta da mentoria acrescentados.

**Conteúdo:**
- Glossário.
- 19 RF (RF-01 a RF-19) com critérios Dado / Quando / Então.
- 16 RNF (RNF-01 a RNF-16) com meta, forma de medir e origem.
- Matrizes RF/RNF × OBJ × personas e cobertura dos objetivos.
- Fatos (F9 a F14), Lacunas (15) e Hipóteses (14).

**Gate:** aprovado pela aluna em 2026-12-04. As lacunas abertas foram levadas para a mentoria (pauta abaixo).

**Commit:** `docs(T-03): cria especificacao de requisitos em specs/spec.md`

### Pauta para a mentoria de 05/12/2026: lacunas e hipóteses abertas

A ordem segue o impacto na Etapa 4 (plano) e na implementação. As respostas devem ser registradas depois da mentoria, atualizando a spec numa revisão própria.

**Bloqueiam cálculo ou simulação**
1. **L16:** qual campo de preço do TCGplayer é a referência (market, low, mid etc.)? Afeta RF-01, RF-09 e RF-15.
2. **L9 e L14:** qual é a data do D0? DN é o último dia com dados ou uma data fixa? Afeta RF-15 e RF-17.
3. **L1:** qual é o texto exato das 5 perguntas do dashboard? Afeta RF-12.
4. **L19:** em quais perguntas entram os filtros de US$ 1 e US$ 5? Em qual data o corte é aplicado? O limite é inclusivo? Afeta RF-11.
5. **L10:** qual é o critério da `cesta_raras` (raridade, quantidade, pesos)? Há rebalanceamento? Afeta RF-15.
6. **L20 e L15:** como identificar a booster box e o Code Card nos dados da coleção 24448? Afeta RF-11 e RF-15.
7. **L2:** qual é o contrato de `gold_turma/carteira/` (colunas, unidades, D0, cenários)? Afeta RF-18, que está bloqueado.

**Regras a confirmar**
8. **H12:** em dia sem boletim, usar a PTAX do último dia útil anterior? **L17:** usar a cotação de compra ou de venda, e qual boletim?
9. **H13:** a decomposição é carta `(P1−P0)·C0`, câmbio `P0·(C1−C0)` e cruzado `(P1−P0)·(C1−C0)`?
10. **H16 e H17, L8:** a taxa de 15% incide sobre o valor bruto da venda em DN? As carteiras `dolar` e `cdi` estão isentas? Há taxa também na compra?
11. **H15:** a carteira `dolar` tem custo de câmbio?
12. **L18:** qual é a unidade e a convenção de acúmulo do CDI (série 12)?

**Operação e avaliação**
13. **H2:** o TCGCSV guarda histórico, ou um dia perdido não pode ser recuperado?
14. **L12:** quais são os limites de requisição e os termos de uso das fontes?
15. **L13:** em qual fuso horário fica a data D da coleta?
16. **H7 e L7:** existe meta de cobertura de dias coletados? Quais são os critérios formais de avaliação?

---

## Etapa 4: Plano de arquitetura (specs/plan.md)

**Data:** 2026-12-04

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um arquiteto de software de dados atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Nesta etapa você escreve apenas o plano de arquitetura em specs/plan.md a partir de AGENTS.md, docs/00_persona.md, docs/01_objetivos_negocio.md e specs/spec.md. Você não cria tarefas T-xx (Etapa 5), não escreve código de aplicação/testes/dashboard (Etapa 6), não cria ATAM/ADR/rastreabilidade (Etapa 7) e não executa comandos destrutivos.

[R] Pedido
Crie o arquivo specs/plan.md para o projeto individual da coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Inclua de forma clara e estruturada:
1. Diagramas C4 de contexto e de contêineres em blocos ```mermaid, tratando explicitamente o RustFS da turma e as silvers dos colegas como sistemas externos, e mantendo os nomes dos componentes/atores consistentes entre os diagramas e o texto.
2. Tabela de escolhas técnicas contendo: escolha, alternativas consideradas (ao menos duas alternativas descartadas e o motivo), requisito ou restrição de origem (RF-xx, RNF-xx, OBJ-xx ou restrição; marcar "sem requisito correspondente" se não houver), e ADR previsto (ex.: ADR-xxx).
3. Organização arquitetural do pipeline e das camadas (coleta diária idempotente, raw/ sob tcg/raw/tcgplayer/group_id=24448/..., tcg/raw/bcb_ptax/..., tcg/raw/bcb_cdi/..., silver/ em Parquet validado com Pydantic reconstruível com um único comando, gold/ em esquema estrela lido com DuckDB, gold_turma/carteira/ e dashboard em Python).
4. Riscos técnicos iniciais, pontos abertos / lacunas ainda pendentes e dependências de ambiente/mentoria (05/12/2026) e entrega final (12/12/2026 às 23h59).

[E] Exemplos
- Diagrama em ```mermaid com o RustFS da turma e as silvers dos colegas modelados como sistemas externos.
- Linha de decisão técnica: escolha | alternativas descartadas + motivo | RF/RNF/restrição | ADR previsto.

[A] Ajustes
- Leia AGENTS.md, docs/00_persona.md, docs/01_objetivos_negocio.md e specs/spec.md antes de atuar; não altere esses arquivos.
- Não invente URLs de API, schemas exatos ainda não confirmados, fórmulas ou valores ausentes; marque como LACUNA ou "hipótese, validação pendente" e não promova hipóteses da spec a fatos.
- Nunca leia ou exiba valores de .env, nem coloque segredos no plano.
- Crie apenas specs/plan.md nesta etapa (não crie tasks.md, src/, tests/, dashboard/, ATAM, ADR nem faça commit sem autorização).

[T] Tipo de saída
Crie specs/plan.md e, na resposta em português, resuma o plano criado, aponte riscos/lacunas pendentes, forneça o registro pronto para acrescentar em docs/prompts.md e liste o gate de validação da Etapa 4 para minha revisão.

[E] Extras
Pare ao final desta resposta e aguarde a minha revisão e aprovação do gate antes de avançar para a Etapa 5 (specs/tasks.md).
```

**Prompt de revisão da mesma etapa (literal):**

```text
acrescentar o registro em docs/prompts.md e fazer o commit docs(T-04): cria plano de arquitetura em specs/plan.md
```

**Arquivos gerados ou alterados:**
- `specs/plan.md`: criado.
- `docs/prompts.md`: registro da Etapa 4 acrescentado.

**Conteúdo:**
- Nomes canônicos.
- C4 de contexto e de contêineres em Mermaid, com o RustFS da turma e os Silvers dos colegas como sistemas externos.
- 22 escolhas técnicas (E01 a E22) com alternativas, origem e ADR previsto (ADR-001 a ADR-010).
- Organização de raw, silver, gold, carteiras, gold_turma e dashboard.
- 12 riscos (RT-01 a RT-12).
- Lacunas novas: L21 a L23, H22 e H23.
- Dependências e marcos.

**Principais riscos e lacunas:**
- RT-01: um dia sem coleta no TCGCSV pode ser irrecuperável.
- RT-03 e L23: colisão de chaves nos prefixos de PTAX/CDI, se forem compartilhados.
- RT-04: série curta até a entrega.
- H22: suporte do RustFS ao PUT condicional.
- L22: prefixo da aluna no RustFS.

**Itens acrescentados à pauta da mentoria de 05/12/2026:** L21, L22, L23 e H22.

**Gate:** aprovado pela aluna em 2026-12-04.

**Commit:** `docs(T-04): cria plano de arquitetura em specs/plan.md`

---

## Etapa 5: Plano de tarefas (specs/tasks.md)

**Data:** 2026-12-04

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um tech lead de engenharia de dados atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Nesta etapa você cria apenas o plano de tarefas em specs/tasks.md a partir de AGENTS.md, docs/00_persona.md, docs/01_objetivos_negocio.md, specs/spec.md e specs/plan.md. Você não escreve código de aplicação/testes/dashboard (Etapa 6), não cria ATAM/ADR/rastreabilidade (Etapa 7) e não executa comandos destrutivos.

[R] Pedido
Crie o arquivo specs/tasks.md para o projeto individual da coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Organize tarefas pequenas e incrementais (T-xx), em ordem de execução, de modo que cada tarefa inclua:
1. Identificador e título claro da tarefa (T-xx).
2. Objetivo/entregável pequeno e auto-contido da tarefa.
3. Requisitos de origem (RF-xx / RNF-xx / restrição) e ADR(s) relacionados, quando aplicável (incluindo o bloqueio de implementar a carteira propria sem ADR prévio e a publicação em gold_turma/carteira/ sujeita ao contrato da turma).
4. Teste ou critério de verificação objetivo que comprova a conclusão da tarefa (ex.: teste unitário/integração com pytest ou comando verificável).
5. Dependências de tarefas anteriores e status inicial.

Priorize no início as tarefas que viabilizam a coleta diária idempotente (TCGplayer/TCGCSV para group_id=24448, PTAX e CDI), a proteção de raw/, a reconstrução da silver/ (Parquet + Pydantic) com um único comando e a camada gold/ em esquema estrela com DuckDB, seguidas pelas carteiras de R$ 1.000, o dashboard e os testes/auditorias antes da mentoria (05/12/2026) e da entrega final (12/12/2026 às 23h59).

[E] Exemplos
- Tarefa pequena com vínculo e verificação:
  T-01: Implementar gravador idempotente em raw/ | Atende: RF-01, RF-02, RNF-01 | ADR-001, ADR-002 | Verificação: teste com pytest simulando reexecução no mesmo dia sem sobrescrever/apagar objetos existentes nem duplicar registros.

[A] Ajustes
- Leia AGENTS.md, docs/00_persona.md, docs/01_objetivos_negocio.md, specs/spec.md e specs/plan.md antes de atuar; não altere esses arquivos.
- Não invente URLs de API, schemas exatos ainda não confirmados, fórmulas ou valores ausentes; explicite onde uma tarefa depende de lacuna/mentoria (ex.: L1, L2, L16, L21–L23).
- Nunca leia ou exiba valores de .env, nem coloque segredos em specs/tasks.md.
- Crie apenas specs/tasks.md nesta etapa (não crie src/, tests/, dashboard/, ATAM, ADR nem faça commit sem autorização).

[T] Tipo de saída
Crie specs/tasks.md e, na resposta em português, resuma as tarefas criadas, destaque as tarefas bloqueadas ou dependentes de lacunas/ADRs, forneça o registro pronto para acrescentar em docs/prompts.md e liste o gate de validação da Etapa 5 para minha revisão.

[E] Extras
Pare ao final desta resposta e aguarde a minha revisão e aprovação do gate antes de avançar para a Etapa 6 (implementação incremental em src/, tests/ e dashboard/).
```

**Prompt de revisão da mesma etapa (literal):**

```text
aprova a numeração a partir de T-06, o cronograma/ordem sugerida, a inclusão do registro em docs/prompts.md e o commit docs(T-05): cria plano de tarefas em specs/tasks.md.
```

**Arquivos gerados ou alterados:**
- `specs/tasks.md`: criado. Na aprovação, a T-05 foi marcada como concluída.
- `docs/prompts.md`: registro da Etapa 5 acrescentado.

**Conteúdo:**
- Regras de execução.
- Visão geral com T-00 a T-05 (etapas SDD) e T-06 a T-42 (implementação), em 7 blocos:
  - A: mentoria e fundação;
  - B: `raw/` e coleta;
  - C: silver;
  - D: gold;
  - E: carteiras;
  - F: dashboard;
  - G: entrega.
- Detalhamento de cada tarefa: entregável, requisitos, ADR, verificação, dependências e status.
- Tabela de bloqueios por lacuna.
- Cronograma sugerido até 12/12/2026.

**Decisões aprovadas:**
- A implementação começa em T-06.
- O cronograma e a ordem sugeridos ficam valendo.

**Tarefas bloqueadas:**
- T-07: depende da mentoria.
- T-17 e T-18: dependem de L22, L23 e da autorização de escrita no RustFS.
- T-30: depende de L10 e do ADR-010.
- T-33: depende do ADR-009.
- T-36 e T-37: dependem de L1.
- T-38: depende de L2.

**Gate:** aprovado pela aluna em 2026-12-04.

**Commit:** `docs(T-05): cria plano de tarefas em specs/tasks.md`

---

## Etapa 6, T-08: Esqueleto do projeto (uv, pacote, ruff, pytest)

**Data:** 2026-12-04

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação incremental, uma tarefa por vez). Não execute tarefas bloqueadas ou futuras fora do escopo desta tarefa e não faça comandos destrutivos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, specs/spec.md, specs/plan.md, specs/tasks.md e docs/prompts.md, e execute a próxima tarefa liberada na sequência de specs/tasks.md (priorizando a fundação de configuração segura com SecretStr / esqueleto do projeto ou o gravador idempotente em raw/ que recusa sobrescrita e não duplica séries no mesmo dia).
Inclua:
1. A implementação pequena e auto-contida da tarefa escolhida em src/ e/ou estrutura prevista, respeitando as regras de segredos (sem ler ou exibir conteúdo de .env, usando variáveis de ambiente / SecretStr / .env.example).
2. Testes unitários/de integração com pytest (quando aplicável ao critério de verificação da tarefa) e atualização do status da tarefa em specs/tasks.md.
3. O bloco de registro pronto para acrescentar em docs/prompts.md após a minha revisão.

[E] Exemplos
- Gravador idempotente: se já existe objeto para a chave/data D, não sobrescreve nem apaga e não duplica registros em reexecuções no mesmo dia; testado com pytest.
- Configuração: lê variáveis de ambiente com validação/SecretStr, sem abrir ou imprimir .env nem expor credenciais.

[A] Ajustes
- Siga todas as regras de AGENTS.md (não vazar segredos, não inventar endpoints/schemas/fórmulas ainda pendentes, manter lacunas/hipóteses explícitas).
- Não altere documentos de etapas anteriores sem necessidade nem execute tarefas bloqueadas (como T-07 antes da mentoria, T-17/T-18 sem autorização/parâmetros confirmados do RustFS, T-33 sem ADR-009 ou T-38 sem contrato da turma).
- Não faça commit nem git push sem a minha aprovação explícita após revisar o resultado.

[T] Tipo de saída
Execute a tarefa selecionada e, na resposta em português, resuma os arquivos criados/alterados, mostre o resultado da verificação/testes, forneça o registro pronto para docs/prompts.md e indique o gate de aprovação antes do commit.

[E] Extras
Pare ao final desta resposta e aguarde a minha revisão e aprovação antes de commitar ou avançar para a próxima tarefa.
```

**Prompt de revisão da mesma tarefa (literal):**

```text
aprovar que o commit da T-08 (chore(T-08): cria esqueleto do projeto com uv, ruff e pytest [RNF-14]) inclua apenas os arquivos da T-08 (pyproject.toml, uv.lock, src/pfl/__init__.py, tests/test_smoke.py, README.md, docs/prompts.md e somente as linhas da T-08 em specs/tasks.md),
```

**Tarefa escolhida:** T-08, a próxima liberada. A T-09 depende da T-08, e a T-10 depende da T-09.

**Autorização (AGENTS.md §2.2):** em 2026-12-04, a aluna autorizou o `uv sync`, que instala apenas as ferramentas de desenvolvimento (pytest e ruff) em `.venv/` local.

**Arquivos gerados ou alterados:**
- `pyproject.toml`, `uv.lock`, `src/pfl/__init__.py`, `tests/test_smoke.py`: criados.
- `README.md`: seção "Instalação" acrescentada.
- `specs/tasks.md`: status da T-08 (somente as linhas da T-08).
- `docs/prompts.md`: este registro.

**Hipóteses mantidas:** a versão mínima do Python (3.11+) continua como [H], conforme a E01 do plano.

**Verificação:**
- `uv run pytest`: 1 teste passou.
- `uv run ruff check .`: saída 0.
- `uv run ruff format --check .`: saída 0.
- `git check-ignore -v .env`: resolve para `.gitignore:2`.

**Gate:** aprovado pela aluna em 2026-12-04.

**Commit:** `chore(T-08): cria esqueleto do projeto com uv, ruff e pytest [RNF-14]`

---

## Etapa 6, T-09: Configuração segura com pydantic-settings

**Data:** 2026-12-04

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação incremental, uma tarefa por vez), executando exclusivamente a tarefa T-09 definida em specs/tasks.md para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute tarefas futuras além da T-09, não escreva código de coletores/camadas/dashboard fora do escopo da T-09 e não faça comandos destrutivos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, specs/spec.md, specs/plan.md, specs/tasks.md e docs/prompts.md, e execute a tarefa T-09 conforme o entregável e o critério de verificação descritos em specs/tasks.md (dependendo da T-08 concluída).
Considerando a autorização explícita da aluna para instalar `pydantic-settings` nesta tarefa:
1. Instale `pydantic-settings` (via `uv add pydantic-settings` / `uv sync`) e implemente o módulo de configuração em `src/pfl/` utilizando `pydantic-settings` e `SecretStr` para as credenciais/segredos (como chaves/segredos do RustFS) e parâmetros de configuração alinhados ao `.env.example`, sem abrir, ler ou imprimir o arquivo `.env` nem expor segredos em logs, exceções ou representações (`str`/`repr`).
2. Crie testes unitários com `pytest` verificando a validação de configuração e a proteção/ocultação de segredos com `SecretStr` (usando variáveis de ambiente de teste, sem ler o `.env` real).
3. Atualize o status da T-09 em `specs/tasks.md` (sem alterar as linhas da T-06 nem tocar em `docs/02_mentoria_2026-12-05.md`) e forneça o bloco de registro pronto para acrescentar em `docs/prompts.md` após a revisão.

[E] Exemplos
- Segredos em `SecretStr` não aparecem em `str(cfg)` nem `repr(cfg)`, e só são acessados explicitamente quando necessário.
- Testes com `pytest` usando `monkeypatch.setenv` / ambiente simulado, sem ler ou exibir `.env`.

[A] Ajustes
- Siga todas as regras de `AGENTS.md` (nunca ler ou exibir `.env`, zero segredos em código, testes, docs, prompts ou commits; manter lacunas e hipóteses explicitamente identificadas).
- Não altere arquivos/linhas da T-06 nem execute tarefas bloqueadas ou futuras (T-10+).
- Não faça `git commit` nem `git push` sem a minha aprovação explícita após revisar o resultado da T-09.

[T] Tipo de saída
Execute a T-09 e, na resposta em português, resuma os arquivos criados/alterados, mostre o resultado da verificação/testes (`pytest` e `ruff`), forneça o registro pronto para `docs/prompts.md` e indique o gate de aprovação da T-09 antes do commit.

[E] Extras
Pare ao final desta resposta e aguarde a minha revisão e aprovação antes de commitar ou avançar para a T-10.
```

**Prompt de revisão da mesma tarefa (literal):**

```text
Aprovar o gate da T-09 no Claude (confirmando as duas validações acima, a inclusão do registro em docs/prompts.md, a marcação da T-09 como ✅ e o commit isolado feat(T-09): cria configuracao segura com pydantic-settings e SecretStr [RNF-06]
```

**Autorização (AGENTS.md §2.2):** em 2026-12-04, a aluna autorizou no prompt a instalação do `pydantic-settings` (2.16.4, que trouxe o pydantic 2.14.4).

**Arquivos gerados ou alterados:**
- `src/pfl/config.py` e `tests/test_config.py`: criados.
- `pyproject.toml` e `uv.lock`: dependência acrescentada.
- `specs/tasks.md`: status da T-09 (somente as linhas da T-09).
- `docs/prompts.md`: este registro.

**Decisões de implementação:**
- `load_settings()` converte os erros de validação em `ConfigError`, com o nome da variável e o problema, sem o valor recebido e sem o erro original encadeado.
- `Settings()` sozinho não lê arquivo; o `.env` local só é lido por `load_settings()` (E12).
- `TCG_GROUP_ID` precisa ser 24448 e `TCG_SET_CODE` precisa ser PFL (validação confirmada pela aluna no gate).
- `SALE_FEE_RATE` é um `Decimal` entre 0 (inclusive) e 1 (E22; limite confirmado pela aluna no gate). A base de incidência continua [H] H16 e H17.

**Verificação:**
- `uv run pytest`: 20 testes passaram (critérios 1, 2 e 3 da T-09).
- `uv run ruff check .` e `uv run ruff format --check .`: saída 0.

**Gate:** aprovado pela aluna em 2026-12-04.

**Commit:** `feat(T-09): cria configuracao segura com pydantic-settings e SecretStr [RNF-06]`

---

## Etapa 6, T-10: Gravador idempotente em `raw/`

**Data:** 2026-12-05

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação incremental, uma tarefa por vez), executando exclusivamente a tarefa T-10 definida em specs/tasks.md para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute tarefas futuras além da T-10, não escreva código de coletores/camadas/dashboard fora do escopo da T-10 e não faça comandos destrutivos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, specs/spec.md, specs/plan.md, specs/tasks.md e docs/prompts.md, e execute a tarefa T-10 conforme o entregável e o critério de verificação descritos em specs/tasks.md (dependendo da T-08 e T-09 concluídas).
Inclua:
1. Implementação do gravador idempotente para `raw/` em `src/pfl/` (conforme o plano e ADRs previstos para escrita idempotente/imutabilidade do bruto: grava apenas se o objeto ainda não existir na chave/data D, sem sobrescrever ou apagar objetos existentes em `raw/` e sem duplicar séries em reexecuções no mesmo dia, com suporte a teste local/simulado sem exigir escrita real no RustFS da turma ainda bloqueada para T-17/T-18).
2. Testes unitários/de integração com `pytest` cobrindo o critério de verificação da T-10 (primeira gravação bem-sucedida e reexecução no mesmo dia recusando sobrescrita/exclusão e sem duplicar dados).
3. Atualização do status da T-10 em `specs/tasks.md` (sem alterar as linhas da T-06 nem tocar em `docs/02_mentoria_2026-12-05.md`) e o bloco de registro pronto para acrescentar em `docs/prompts.md` após a revisão.

[E] Exemplos
- Reexecutar a gravação para a mesma chave/data D não apaga nem sobrescreve o objeto existente e não duplica registros.
- Testes com `pytest` usando armazenamento temporário/simulado (`tmp_path` ou fake/in-memory) sem tocar ou ler `.env` nem escrever no bucket remoto da turma.

[A] Ajustes
- Siga todas as regras de `AGENTS.md` (nunca ler ou exibir `.env`, zero segredos em código, testes, docs, prompts ou commits; manter lacunas e hipóteses explicitamente identificadas).
- Não altere arquivos/linhas da T-06 nem execute tarefas bloqueadas ou futuras (como T-11+, T-17/T-18).
- Não faça `git commit` nem `git push` sem a minha aprovação explícita após revisar o resultado da T-10.

[T] Tipo de saída
Execute a T-10 e, na resposta em português, resuma os arquivos criados/alterados, mostre o resultado da verificação/testes (`pytest` e `ruff`), forneça o registro pronto para `docs/prompts.md` e indique o gate de aprovação da T-10 antes do commit.

[E] Extras
Pare ao final desta resposta e aguarde a minha revisão e aprovação antes de commitar ou avançar para a T-11.
```

**Prompt de revisão da mesma tarefa (literal):**

```text
Aprovar o gate da T-10 no Claude: confirme que aprova os três pontos acima, a inclusão do registro em docs/prompts.md, a marcação da T-10 como ✅ e o commit feat(T-10): implementa gravador idempotente em raw [RF-04]
```

**Autorização (AGENTS.md §2.2):** em 2026-12-05, a aluna autorizou `uv add boto3` (1.44.19) e `uv add --dev moto` (5.2.6, com o extra `s3`). Nenhum acesso ao RustFS da turma.

**Arquivos gerados ou alterados:**
- `src/pfl/raw_writer.py` e `tests/test_raw_writer.py`: criados.
- `pyproject.toml` e `uv.lock`: dependências acrescentadas.
- `specs/tasks.md`: status da T-10 (somente as linhas da T-10).
- `docs/prompts.md`: este registro.

**Decisões de implementação (E06, §4.2 do plano), aprovadas pela aluna no gate:**
- Gravação com HEAD antes, depois PUT condicional `If-None-Match: *`. Um 412 vira "já existe" sem sobrescrever.
- Caminho alternativo: se o PUT condicional vier como não suportado (501/NotImplemented, [H] H22), grava com PUT simples, já protegido pelo HEAD.
- Chaves fora de `tcg/raw/` ou malformadas são recusadas antes de qualquer chamada. O prefixo é um parâmetro, porque "tcg" ser bucket ou parte da chave depende de L22 e L23.
- Conteúdo vazio ou em stream é recusado. O SHA-256 vai no user-metadata, e uma divergência numa reexecução mantém o original e é sinalizada (`same_content=False`), não resolvida em silêncio.
- Nenhuma chamada a `delete_object`, `delete_objects` ou `copy_object`.

**Verificação:**
- `uv run pytest`: 45 testes passaram (25 da T-10, cobrindo os critérios 1 a 4).
- `uv run ruff check .` e `uv run ruff format --check .`: saída 0.

**Gate:** aprovado pela aluna em 2026-12-05.

**Commit:** `feat(T-10): implementa gravador idempotente em raw [RF-04]`

---

## Etapa 6, bloco T-11, T-13 a T-16 e preparação da T-17: coleta em `raw/`

**Data:** 2026-12-05

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, specs/spec.md, specs/plan.md, specs/tasks.md e docs/prompts.md (a T-10 já foi commitada em a8f0e5b), e execute em um bloco coeso com foco no objetivo de deixar a coleção group_id=24448 (PFL) pronta e gravada no RustFS com segurança e idempotência:
1. Implemente a estrutura de chaves/metadados (T-11) e os coletores (produtos/preços da coleção 24448, PTAX e CDI) de forma parametrizada para as pendências ainda sujeitas à confirmação da mentoria de 05/12/2026 (L13, L16, L17, L18, L22, L23 e H22), com testes unitários em pytest usando apenas dados fictícios/simulados/fixtures.
2. Prepare a integração com o RustFS via variáveis de ambiente / configuração segura (sem ler ou imprimir o arquivo .env). Se os parâmetros reais de bucket/prefixo e a escrita no RustFS remoto já estiverem confirmados e autorizados na mentoria de 05/12/2026, execute a verificação do prefixo group_id=24448 e a primeira coleta real idempotente em raw/ sem sobrescrever ou apagar objetos existentes; caso ainda dependam de confirmação de L22/L23/H22 ou de autorização explícita de escrita remota, deixe o fluxo testado localmente e pronto para rodar assim que confirmado, sem executar escrita remota não autorizada.
3. NÃO altere arquivos/linhas da T-06 (docs/02_mentoria_2026-12-05.md e linha de status da T-06 em specs/tasks.md) e NÃO faça git commit ou git push sem a minha revisão.

[E] Exemplos
- Chaves particionadas de forma parametrizada para group_id=24448 / PFL e data, validadas com pytest sem rede.
- Reexecução idempotente que não sobrescreve, não apaga e não duplica registros no raw/.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env; nunca coloque segredos ou credenciais em código, testes, docs, prompts ou commits.
- Não invente URLs, endpoints, schemas ou regras ainda não confirmadas; mantenha lacunas e hipóteses explicitamente identificadas.
- Pare ao final da execução e aguarde minha revisão antes de commitar ou fazer push.

[T] Tipo de saída
Responda em português com:
1. Resumo dos arquivos criados/alterados e status da gravação/preparação no RustFS para group_id=24448.
2. Resultado de `uv run pytest`, `uv run ruff check .` e `uv run ruff format --check .`.
3. Bloco de registro pronto para acrescentar em `docs/prompts.md`.
4. Checklist de validação antes do meu commit.

[E] Extras
Pare ao final desta resposta e aguarde minha revisão antes de commitar ou avançar.
```

**Prompt de aprovação do bloco (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Com base na minha revisão, aprovo o resultado do bloco local (T-11, T-13 a T-16 e preparação da T-17) e execute o fechamento e commit deste bloco:
1. Confirmo e aprovo os pontos da revisão:
   - Agrupamento das tarefas entrelaçadas deste bloco local num único commit, mantendo a T-17 apenas preparada (bloqueada até confirmação/autorização) e T-13 a T-15 pendentes de revalidação com fixtures reais após a T-12.
   - Parâmetros provisórios marcados como hipótese/pendentes até a mentoria de hoje (05/12/2026): COLLECTION_UTC_OFFSET_HOURS=-3 [H], RAW_PREFIX=tcg/raw/, BCB_PREFIX_INCLUDE_GROUP_ID=false, H22 via storage-check e URLs sem padrão até a T-12.
   - Trava --allow-remote-write para qualquer acesso remoto e manifestos fora de raw/ (em .pfl/manifests/).
   - Manutenção de docs/02_mentoria_2026-12-05.md e da linha de status da T-06 em specs/tasks.md fora deste commit e inalterados.
2. Acrescente o registro completo deste bloco em docs/prompts.md (incluindo este prompt de aprovação literal e a data de aprovação 2026-12-05) e atualize em specs/tasks.md apenas os status das tarefas deste bloco (sem tocar nas linhas da T-06).
3. Rode novamente uv run pytest, uv run ruff check . e uv run ruff format --check . para confirmar que tudo passa antes do commit.
4. Faça o git commit (sem git push) incluindo apenas os arquivos deste bloco (e preparando o stage linha a linha em specs/tasks.md para deixar de fora as alterações da T-06), verificando que nenhum .env ou segredo entrou no stage.

[E] Exemplos
- git status após o commit mostra apenas as pendências intencionais da T-06 (docs/02_mentoria_2026-12-05.md e a linha de status da T-06 em specs/tasks.md), sem .env nem segredos.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env; nunca coloque segredos ou credenciais em código, testes, docs, prompts ou commits.
- Não execute git push nem escreva no RustFS remoto da turma.
- Pare ao final e aguarde meu próximo comando antes de avançar para T-12 ou escrita remota.

[T] Tipo de saída
Responda em português com: (a) hash e mensagem do commit realizado, (b) resultado das verificações rodadas antes do commit, (c) conferência de que nenhum segredo/.env entrou no stage e que a T-06 ficou intocada, e (d) estado atual do git status.

[E] Extras
Pare ao final desta resposta e não inicie a próxima etapa sem o meu comando.
```

**Situação das pendências no momento da execução:** a ata da mentoria (`docs/02_mentoria_2026-12-05.md`) estava com os 22 itens em ⏳. L22, L23 e H22 não estavam confirmadas e não havia autorização de escrita remota. **Nenhuma escrita no RustFS e nenhuma chamada às fontes foram feitas.**

**Arquivos gerados ou alterados:**
- Criados: `src/pfl/raw_layout.py` (T-11), `src/pfl/collectors.py` e `src/pfl/http.py` (T-13 a T-15), `src/pfl/cli.py` e `src/pfl/__main__.py` (T-16), `src/pfl/storage.py` (preparação da T-17), `tests/conftest.py`, `tests/test_raw_layout.py`, `tests/test_collectors.py`, `tests/test_cli.py` e `tests/test_storage.py`.
- Alterados:
  - `src/pfl/config.py`: parâmetros opcionais novos;
  - `src/pfl/raw_writer.py`: método `exists`;
  - `.env.example`: só nomes, com valores vazios ou fictícios;
  - `.gitignore`: `.pfl/`;
  - `README.md`: seção de execução;
  - `specs/tasks.md`: somente os status das T-11 e T-13 a T-17;
  - `docs/prompts.md`: este registro.

**Decisões e parametrizações (aprovadas pela aluna):**
- Endereços das fontes: `*_URL_TEMPLATE` sem valor padrão (L3). Só são preenchidos depois da T-12, com a origem citada. Placeholders de data nos formatos ISO, BR e US, sem assumir qual fonte usa qual.
- L13: `COLLECTION_UTC_OFFSET_HOURS=-3` [H]. L22: `RAW_PREFIX=tcg/raw/`. L23: `BCB_PREFIX_INCLUDE_GROUP_ID=false`. H22: medido pelo `storage-check`. L16, L17 e L18 não afetam a coleta (o bruto não é interpretado).
- O coletor não chama a fonte se a chave de D já existe e só grava JSON válido, baixado inteiro (formato JSON = [H], L3).
- O manifesto de cada execução fica fora de `raw/` (`.pfl/manifests/`), para que a listagem de `raw/` não mude numa reexecução (CA-04.1).
- A trava `--allow-remote-write` é obrigatória para qualquer acesso remoto.
- Sem novas tentativas de rede automáticas ([H] H18).
- Desvio aprovado: as T-13 a T-15 foram testadas com fixtures fictícias, porque a T-12 depende de autorização de rede. Ficam ⚠️ até a revalidação com fixtures reais.
- Agrupamento aprovado: T-11 e T-13 a T-16 num único commit, por estarem entrelaçadas. A T-17 fica só preparada (⛔).

**Status em `specs/tasks.md`:** T-11 e T-16 ✅; T-13, T-14 e T-15 ⚠️ (revalidar na T-12); T-17 ⛔ com o comando pronto.

**Verificação:**
- `uv run pytest`: 97 testes passaram, 52 deles novos.
- `uv run ruff check .` e `uv run ruff format --check .`: saída 0.

**Gate:** aprovado pela aluna em 2026-12-05.

**Commit:** `feat(T-16): implementa layout de raw, coletores e CLI collect [RF-01] [RF-04] [RF-05]`

---

## Etapa 6, T-12: Inspeção das fontes e revalidação das T-13 a T-15

**Data:** 2026-12-05

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, specs/spec.md, specs/plan.md, specs/tasks.md e docs/prompts.md (considerando o commit 3728ffd concluído), e execute a T-12 com acesso de rede autorizado às fontes oficiais da disciplina/projeto para confirmar endpoints, schemas/campos e regras reais, além de revalidar/ajustar o que for necessário nas T-13 a T-15 com base nas respostas/fixtures reais obtidas.
Inclua:
1. Confirmação documentada (sem inventar URLs nem vazar segredos) das fontes reais da coleção 24448 (PFL), PTAX e CDI, e atualização/revalidação dos coletores (T-13 a T-15) e testes com pytest (usando fixtures/respostas reais sem dados sensíveis ou segredos).
2. Atualização do status da T-12 e da revalidação das T-13 a T-15 em specs/tasks.md (sem alterar as linhas da T-06 nem tocar em docs/02_mentoria_2026-12-05.md).
3. NÃO execute ainda escrita remota no RustFS da turma sem a minha autorização explícita de escrita remota, NÃO altere arquivos/linhas da T-06 e NÃO faça git commit ou git push.

[E] Exemplos
- URLs e contratos das fontes confirmados a partir das fontes oficiais e testados com pytest sem expor credenciais.
- Coletores (T-13 a T-15) revalidados contra a estrutura real das respostas da coleção 24448, PTAX e CDI.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env; nunca coloque segredos ou credenciais em código, testes, docs, prompts ou commits.
- Não escreva no RustFS remoto da turma sem autorização explícita; mantenha lacunas e hipóteses explicitamente identificadas.
- Pare ao final da execução e aguarde minha revisão antes de commitar ou fazer push.

[T] Tipo de saída
Responda em português com:
1. Resumo das descobertas da T-12 e ajustes/revalidações nas T-13 a T-15.
2. Resultado de `uv run pytest`, `uv run ruff check .` e `uv run ruff format --check .`.
3. Bloco de registro pronto para acrescentar em `docs/prompts.md`.
4. Checklist de validação antes do meu commit.

[E] Extras
Pare ao final desta resposta e aguarde minha revisão antes de commitar ou avançar.
```

**Prompt de aprovação (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Com base na minha revisão, aprovo o resultado da T-12 (e revalidação das T-13 a T-15 com fixtures reais) e execute o fechamento e commit deste bloco:
1. Confirmo e aprovo os pontos da revisão:
   - Documentação completa das fontes e origens em docs/fontes.md.
   - Uso de CotacaoMoedaPeriodo no bruto (deixando L17 para a silver) e URLs confirmadas como padrão em src/pfl/sources.py (com fallback quando a variável estiver vazia).
   - Recortes do TCGCSV (5 de 159 produtos) documentados como recorte nas fixtures e H2 registrada como refutada em parte (com arquivo diário de preços desde 2024-02-08 reservado para decisão futura / dependência / ADR).
   - Manutenção de docs/02_mentoria_2026-12-05.md e das 2 linhas de status da T-06 em specs/tasks.md fora deste commit e inalterados.
2. Acrescente o registro completo da T-12 em docs/prompts.md (incluindo este prompt de aprovação literal e a data de aprovação 2026-12-05) e atualize em specs/tasks.md apenas as linhas das T-12 a T-15 (sem tocar nas linhas da T-06).
3. Rode novamente uv run pytest, uv run ruff check . e uv run ruff format --check . para confirmar que tudo passa antes do commit.
4. Faça o git commit (sem git push) incluindo apenas os arquivos deste bloco (e preparando o stage linha a linha em specs/tasks.md para deixar de fora as alterações da T-06), verificando que nenhum .env ou segredo entrou no stage.

[E] Exemplos
- git status após o commit mostra apenas as pendências intencionais da T-06 (docs/02_mentoria_2026-12-05.md e a linha de status da T-06 em specs/tasks.md), sem .env nem segredos.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env; nunca coloque segredos ou credenciais em código, testes, docs, prompts ou commits.
- Não execute git push nem escreva no RustFS remoto da turma.
- Pare ao final e aguarde meu próximo comando antes de avançar para o RustFS remoto ou mentoria.

[T] Tipo de saída
Responda em português com: (a) hash e mensagem do commit realizado, (b) resultado das verificações rodadas antes do commit, (c) conferência de que nenhum segredo/.env entrou no stage e que a T-06 ficou intocada, e (d) estado atual do git status.

[E] Extras
Pare ao final desta resposta e não inicie a próxima etapa sem o meu comando.
```

**Autorização (AGENTS.md §2.2):** em 2026-12-05, a aluna autorizou no prompt o acesso de rede às fontes. Foram cerca de 15 requisições, com User-Agent identificado e intervalo entre elas. **Nenhuma escrita no RustFS.** Uma página bloqueada (metadados SGS, 403) não foi contornada.

**Arquivos gerados ou alterados:**
- Criados: `docs/fontes.md`, `src/pfl/sources.py`, `tests/fixtures/real/` (7 respostas reais pequenas) e `tests/test_real_fixtures.py`.
- Alterados:
  - `src/pfl/config.py`: URLs confirmadas como padrão, e valor vazio usa o padrão;
  - `src/pfl/collectors.py`: `validate_envelope` e mensagem para o 404 do SGS;
  - `src/pfl/cli.py`: intervalo de 0,25 s entre requisições;
  - `tests/conftest.py`, `tests/test_cli.py` e `tests/test_collectors.py`: uso das fixtures reais;
  - `.env.example` e `README.md`;
  - `specs/tasks.md`: somente as linhas das T-12 a T-15;
  - `docs/prompts.md`: este registro.

**Descobertas (detalhes e origens em `docs/fontes.md`):**
- **TCGCSV:** `https://tcgcsv.com/tcgplayer/3/24448/products` e `/prices` (tcgcsv.com/docs). O grupo 24448 = "ME02: Phantasmal Flames"/PFL, categoria 3. Em 2026-12-04: 159 produtos e 242 preços; 1 produto sem preço; 1 `marketPrice` nulo.
- **PTAX:** `CotacaoMoedaPeriodo` (USD), datas `MM-DD-AAAA` (catálogo dadosabertos.bcb.gov.br, `$metadata` e documentação do serviço). O boletim de Fechamento é idêntico ao `CotacaoDolarPeriodo`. Fim de semana = 200 com `value` vazio.
- **CDI:** SGS 12 em `api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados`, pelo padrão do catálogo. Valor como texto. Janela sem dia útil = 404 "Value(s) not found".
- **Lacunas fechadas:** L3, L15 (`Rarity == "Code Card"`), L20 (`productId 654137`) e L12 do TCGCSV. H2 refutada em parte (arquivo diário de preços desde 2024-02-08). Continuam abertas: L16, L17, L18 e L12 do BCB.

**Decisões aprovadas pela aluna:**
- `CotacaoMoedaPeriodo` no bruto, com todos os boletins; a escolha do boletim (L17) fica para a silver.
- URLs confirmadas como padrão em `src/pfl/sources.py`, com fallback quando a variável estiver vazia.
- Fixtures do TCGCSV como recortes documentados (5 de 159 produtos).
- H2 refutada em parte. O uso do arquivo diário de preços fica reservado para uma decisão futura, que exige dependência nova e ADR.

**Revalidação das T-13 a T-15:**
- Testes com as fixtures reais.
- Validação do envelope real antes de gravar.
- Prova ponta a ponta com as fontes reais e o S3 simulado (moto): 4 objetos gravados na 1ª execução, saída 3 e nenhuma chamada na 2ª.

**Status em `specs/tasks.md`:** T-12, T-13, T-14 e T-15 ✅.

**Verificação:**
- `uv run pytest`: 113 testes passaram.
- `uv run ruff check .` e `uv run ruff format --check .`: saída 0.

**Gate:** aprovado pela aluna em 2026-12-05.

**Commit:** `feat(T-12): confirma fontes reais e revalida coletores com fixtures reais [RF-01] [RF-02] [RF-03]`

---

## Etapa 6, T-17 e T-18: storage-check e primeira coleta real no RustFS

**Data:** 2026-12-05

**Prompt recebido (literal):** os dois prompts abaixo, nesta ordem.

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, specs/spec.md, specs/plan.md, specs/tasks.md, docs/fontes.md e docs/prompts.md (considerando o commit 134de5d concluído), e execute a verificação e a primeira coleta real no RustFS para group_id=24448 (PFL) com base nos parâmetros confirmados por mim e na minha autorização explícita de escrita remota:
- Parâmetros confirmados:
  - L22 (prefixo): [COLOQUE AQUI O VALOR CONFIRMADO, EX.: manter padrão (tcg/raw/) ou o prefixo indicado]
  - L23 (PTAX/CDI com group_id): [COLOQUE AQUI true ou false CONFORME CONFIRMADO]
  - L13 (fuso da data D): [COLOQUE AQUI O OFFSET/FUSO CONFIRMADO, EX.: -3]
  - Prefixo de teste para storage-check (fora de raw/): [COLOQUE AQUI O PREFIXO/ EX.: tmp/pfl-24448-check/]
1. Rode primeiro o plano sem rede e sem gravar (`uv run python -m pfl collect --date <D>`) para conferência das chaves.
2. Execute `uv run python -m pfl storage-check --test-prefix <prefixo/> --allow-remote-write` para verificar o suporte a PUT condicional (H22) sem apagar nada.
3. Execute a primeira coleta real idempotente (`uv run python -m pfl collect --allow-remote-write`) e uma reexecução em seguida para confirmar idempotência (saída 3 sem alterar listagem nem ETags).
4. Atualize os status aplicáveis em specs/tasks.md (sem alterar as linhas da T-06 nem tocar em docs/02_mentoria_2026-12-05.md) e forneça o registro completo para docs/prompts.md.
5. NÃO faça git commit ou git push sem a minha revisão.

[E] Exemplos
- storage-check gravando apenas no prefixo de teste fora de raw/, sem exclusão.
- Primeira coleta gravando objetos de group_id=24448 (PFL) e reexecução saindo com código 3 sem duplicar ou alterar ETags.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env ou credenciais/segredos em código, logs, testes, docs, prompts ou respostas.
- Não altere arquivos/linhas da T-06 e não faça git commit ou git push sem aprovação explícita.
- Pare ao final e aguarde minha revisão antes de commitar ou fazer push.

[T] Tipo de saída
Responda em português com: (a) saída/resumo do plano, storage-check, 1ª coleta e reexecução sem expor segredos, (b) resultado de pytest e ruff, (c) registro para docs/prompts.md, e (d) checklist antes do commit.

[E] Extras
Pare ao final desta resposta e aguarde minha revisão antes de commitar ou avançar.
```

```text
.env criado, pode rodar.

Atenção a um ajuste importante confirmado na documentação da disciplina: como o bucket da turma já se chama `tcg`, alterei o parâmetro L22 para `RAW_PREFIX=raw/` no `.env` para evitar duplicação (`s3://tcg/tcg/raw/...`).

Assim, as chaves esperadas no passo 1 passam a ser:
- `raw/tcgplayer/group_id=24448/dt=D/{products,prices}.json`
- `raw/bcb_ptax/group_id=24448/dt=D/ptax.json`
- `raw/bcb_cdi/group_id=24448/dt=D/cdi.json`

Os demais parâmetros (`BCB_PREFIX_INCLUDE_GROUP_ID=true`, `COLLECTION_UTC_OFFSET_HOURS=-3` e prefixo de teste `tmp/pfl-24448-check/`) permanecem exatamente como combinados.
```

**Prompt de aprovação (literal):**

```text
Aprovo o gate, pod ecommitar
```

**Parâmetros informados pela aluna** (respostas às perguntas do agente e à mensagem acima):
- L22: bucket `tcg` e `RAW_PREFIX=raw/` (confirmado na documentação da disciplina, segundo a aluna);
- L23: `BCB_PREFIX_INCLUDE_GROUP_ID=true`;
- L13: `COLLECTION_UTC_OFFSET_HOURS=-3`;
- prefixo de teste: `tmp/pfl-24448-check/`.

**Autorização (AGENTS.md §2.2):** escrita remota autorizada pela aluna no prompt. O `.env` foi criado pela aluna e não foi lido nem exibido pelo agente.

**Execução:**
1. **Plano sem rede:** as 4 chaves de D=2026-12-05 conferiram com as esperadas.
2. **`storage-check`:**
   - 1ª rodada: PUT condicional suportado, mas metadados "ilegíveis". O RustFS devolve os nomes de user-metadata com outra caixa (`Check`).
   - Correção: leitura de metadados sem diferenciar maiúsculas (`raw_writer.metadata_value`, usado também pelo gravador para `sha256`), com 2 testes novos.
   - 2ª rodada: tudo "sim", modo `conditional`.
   - **H22 confirmada.** Ficaram 2 objetos de teste no prefixo de teste, sem DELETE.
3. **Primeira coleta real:** 4 objetos criados (0 antes), com os metadados completos:
   - `raw/tcgplayer/group_id=24448/dt=2026-12-05/products.json`: 159 produtos;
   - `raw/tcgplayer/group_id=24448/dt=2026-12-05/prices.json`: 242 preços;
   - `raw/bcb_ptax/group_id=24448/dt=2026-12-05/ptax.json`: 25 boletins;
   - `raw/bcb_cdi/group_id=24448/dt=2026-12-05/cdi.json`: 4 dias.
4. **Reexecução:** saída 3; listagem, ETags, tamanhos e datas idênticos (4 → 4).

**Lacuna registrada:** a coleta rodou às 00:54 de Brasília. O `dt=2026-12-05` do TCGCSV contém o build de 2026-12-04 20:04 UTC. O build de 05/12 não poderá ser gravado em `dt=2026-12-05`, já que nada é sobrescrito. Os preços desse dia podem ser recuperados pelo arquivo diário do TCGCSV (H2); os produtos, não. A decisão fica para a T-07 (opções: aceitar e documentar, recuperar pelo arquivo com ADR, ou passar a data D do TCGCSV para a data do build).

**Arquivos alterados:**
- `src/pfl/raw_writer.py` e `src/pfl/storage.py`: metadados sem diferenciar maiúsculas;
- `tests/test_raw_writer.py` e `tests/test_cli.py`: 2 testes;
- `specs/tasks.md`: somente as linhas das T-17 e T-18;
- `docs/prompts.md`: este registro.

**Status:**
- T-17: ✅;
- T-18: ⚠️ parcial, com a primeira coleta feita e a tarefa no Agendador do Windows pendente (exige confirmação da aluna).

**Verificação:**
- `uv run pytest`: 115 testes passaram.
- `uv run ruff check .` e `uv run ruff format --check .`: saída 0.

**Gate:** aprovado pela aluna em 2026-12-05.

**Commit:** `data(T-17): verifica RustFS e registra primeira coleta real da PFL [RF-04] [RNF-01]`

---

## Etapa 6, T-06, T-07 e T-18: decisões consolidadas, revisão da spec e do plano, e agendador diário

**Data:** 2026-12-05

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, docs/fontes.md, specs/spec.md, specs/plan.md, specs/tasks.md e docs/prompts.md (considerando o commit 134de5d concluído), e execute em um bloco coeso a exclusão do arquivo docs/02_mentoria_2026-12-05.md (que não se fez necessário após a consolidação direta das diretrizes da disciplina e das evidências verificadas) junto com o fechamento de T-06, T-07 e T-18:

1. **Exclusão de docs/02_mentoria_2026-12-05.md e fechamento de T-06:**
   - Remova o arquivo não rastreado docs/02_mentoria_2026-12-05.md e registre em docs/prompts.md que as decisões da T-06 foram consolidadas diretamente a partir da documentação oficial da disciplina e das evidências técnicas já verificadas (sem necessidade de manter o arquivo de ata).
   - Atualize a linha de status da T-06 em specs/tasks.md de forma coerente com a conclusão/dispensa da ata e registre todas as decisões consolidadas:
     - **P01, P02, P17 (L22, L23, L13):** bucket tcg, RAW_PREFIX=raw/, BCB_PREFIX_INCLUDE_GROUP_ID=true (raw/bcb_ptax/group_id=24448/ e raw/bcb_cdi/group_id=24448/), fuso estrito America/Sao_Paulo (UTC-3).
     - **P03 (H22):** PUT condicional (If-None-Match: *) suportado no RustFS (confirmado via storage-check).
     - **P04 (L1):** textos literais e métricas das 5 perguntas do dashboard:
       1) "Quais cartas da minha coleção mais valorizaram e quais mais desvalorizaram desde o início da coleta?" (variação % em BRL entre D0 e DN por carta/acabamento, decomposta em carta, câmbio e cruzado; filtro market_price > US$ 1 em D0).
       2) "Na minha coleção, o produto selado guardou valor melhor que as cartas avulsas?" (índice base 100 em D0 comparando média dos produtos selados vs. soma dos preços das cartas de raridade Double Rare em diante).
       3) "Qual coleção da turma valorizou mais no período?" (valor total da coleção em BRL — soma de market_price_brl de 1 exemplar de cada carta — em índice base 100 por coleção + PTAX em base 100 no mesmo gráfico).
       4) "Onde está concentrado o valor de cada coleção?" (participação % de cada raridade no valor total em DN + quantidade de cartas necessárias para somar 80% do valor total).
       5) "Quais cartas da turma deram mais retorno para o risco assumido?" (retorno acumulado vs. volatilidade/desvio-padrão dos retornos diários para cartas com preço > US$ 5).
     - **P05 (L2):** contrato tcg/gold_turma/carteira/group_id=24448/carteira.parquet com colunas data (DATE), group_id (INTEGER), carteira (VARCHAR: selado, cesta_raras, propria, dolar, cdi), valor_brl (DOUBLE), retorno_acumulado (DOUBLE: (valor_brl / 1000.0) - 1), taxa_venda (DOUBLE: cenário oficial 0.15, permitindo sensibilidade 0.0 no dashboard).
     - **P06 (L16):** referência market_price; na Silver e nas médias do dashboard, nulos permanecem NULL (nunca zero) e são ignorados; na avaliação diária das carteiras, usa-se o último preço conhecido/observado (carry-forward) sinalizando no painel sem inventar valor na Silver.
     - **P07 (L9, L14):** D0 = primeiro dia de coleta ativa registrado na série histórica no data lake; DN = último dia com dados coletados disponíveis no momento da consulta ao dashboard.
     - **P08 (L10):** cesta_raras = R$ 100,00 em D0 para cada uma das 10 cartas de maior market_price em D0, comprando apenas unidades inteiras; sobra de caixa de cada R$ 100,00 rende 100% do CDI; sem rebalanceamento dinâmico.
     - **P09:** taxa de venda de 15% (taxa_venda = 0.15) incide apenas sobre a venda bruta na liquidação diária de cartas avulsas e selados (unidades * market_price * (1 - taxa_venda) * PTAX_compra); na compra em D0 usa-se PTAX de Venda sem taxa de marketplace; dolar e cdi são isentos.
     - **P10 e P15 (L17):** PTAX boletim de Fechamento; conversão de preços no fato/dashboard usa PTAX de Venda; carteiras usam PTAX de Venda na compra em D0 e PTAX de Compra na liquidação diária; fins de semana/feriados usam fechamento do dia útil anterior via ASOF JOIN (nunca futuro).
     - **L18:** SGS série 12 retorna % ao dia (ex.: 0.050788 = 0,050788% ao dia); acúmulo por juros compostos diários (1 + taxa_dia / 100) apenas em dias úteis (sábados, domingos e feriados sem rendimento).
     - **P11 e P12:** decomposição r_brl = r_usd + r_cambio + (r_usd * r_cambio), com r_usd = (Preco_USD_DN / Preco_USD_D0) - 1 e r_cambio = (PTAX_DN / PTAX_D0) - 1; filtro > US$ 1 em D0 na Pergunta 1 e > US$ 5 na Pergunta 5.
     - **L12 BCB:** sem limite rígido publicado; uma chamada diária com janela de 7 dias atende sem risco de bloqueio.
     - **P23:** imutabilidade total do raw/; a captura de 05/12 às 00:54 (build de 04/12 em dt=2026-12-05) permanece intacta e a adequação da data de negócio é tratada na transformação para Silver/Gold.
     - **P24:** coleta diária agendada para 18:00 BRT (21:00 UTC), após a atualização do TCGCSV (~20:00 UTC) e o fechamento da PTAX (~13:00 BRT).
     - **P25:** arquivo diário histórico de preços do TCGCSV (desde 08/02/2024) classificado como extensão opcional de "ir além", mantendo o pipeline principal apoiado na série própria auditável.
     - **Carteira propria:** definição livre pela aluna, desde que justificada e registrada formalmente em ADR (ADR-009) antes do primeiro cálculo automatizado.

2. **T-07 — Atualizar specs/spec.md e specs/plan.md:**
   - Atualize specs/spec.md e specs/plan.md incorporando todas as definições acima, substituindo pendências/hipóteses já fechadas e mantendo explicitamente aberto apenas o ADR-009 (escolha da carteira propria).

3. **T-18 — Fechar o agendador diário (18:00 BRT):**
   - Implemente/configure de forma segura e auditável a automação de agendamento diário para 18:00 (America/Sao_Paulo) (script/wrapper idempotente com log local em .pfl/ e comando/instrução de registro no Agendador de Tarefas do Windows / ambiente da aluna), com testes unitários em pytest sem rede e sem escrita remota.
   - Atualize os status de T-06, T-07 e T-18 em specs/tasks.md e prepare o bloco de registro para docs/prompts.md.
   - NÃO faça git commit nem git push sem a minha revisão.

[E] Exemplos
- docs/02_mentoria_2026-12-05.md removido com segurança, sem afetar outros arquivos.
- specs/spec.md e specs/plan.md atualizados e alinhados sem pendências que bloqueiem a Silver (T-19 a T-22).
- Wrapper/configuração do agendador diário às 18:00 BRT testado localmente sem segredos.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env ou credenciais/segredos em código, logs, testes, docs, prompts ou respostas.
- Não execute comandos destrutivos nem sobrescreva/apague objetos no RustFS.
- Pare ao final da execução e aguarde minha revisão antes de commitar ou fazer push.

[T] Tipo de saída
Responda em português com:
1. Resumo da exclusão de docs/02_mentoria_2026-12-05.md, atualizações em specs/spec.md e specs/plan.md (T-07) e automação de agendamento (T-18).
2. Resultado de uv run pytest, uv run ruff check . e uv run ruff format --check .
3. Bloco de registro pronto para acrescentar em docs/prompts.md.
4. Checklist de validação antes do meu commit.

[E] Extras
Pare ao final desta resposta e aguarde minha revisão antes de commitar ou avançar.
```

**T-06: decisões consolidadas, sem ata separada.** As decisões da T-06 foram consolidadas diretamente a partir das diretrizes da disciplina e das evidências técnicas já verificadas (docs/fontes.md e os gates T-12 e T-17). O rascunho de pauta e ata `docs/02_mentoria_2026-12-05.md`, nunca versionado, foi removido por pedido da aluna. As decisões estão no prompt acima e em `specs/spec.md` §4.2.

**Arquivos gerados ou alterados:**
- `docs/02_mentoria_2026-12-05.md`: removido (não rastreado).
- `specs/spec.md` (T-07): glossário; RF-01 a RF-19 com as decisões; CA-10.1, CA-11.1, CA-11.2, CA-15.1, CA-17.1 e CA-18.1 revisados; CA-15.5 novo (`cesta_raras`); RNF-02, RNF-13 e RNF-15; §4 reescrita (fatos F15 a F19, decisões, itens encerrados e o que continua aberto).
- `specs/plan.md` (T-07): E06, E10, E13, E18, E20 a E22; §4.1 a §4.7; riscos RT-01 a RT-04, RT-07, RT-09, RT-11 e RT-13 novo; §6 reescrita.
- `specs/tasks.md`: status de T-06, T-07, T-11, T-18 e T-24 a T-38; §3 (bloqueios) e §4 (cronograma).
- `docs/fontes.md`: L12 (BCB), L16, L17, L18 e §4 apontando para as decisões.
- `src/pfl/scheduler.py` (novo): `run_daily` (trava, log e auditoria em `.pfl/`) e o comando de registro no Agendador.
- `src/pfl/cli.py`: subcomandos `daily` e `schedule-command`.
- `src/pfl/config.py` e `.env.example`: padrões `RAW_PREFIX=raw/`, `BCB_PREFIX_INCLUDE_GROUP_ID=true` e UTC−3.
- `tests/test_scheduler.py` (novo, 15 testes) e `tests/test_cli.py` (expectativas com o layout novo).
- `README.md`: prefixos e seção da coleta diária agendada.

**Decisões de implementação e pontos levantados para a revisão:**
- Fuso: deslocamento fixo UTC−3, equivalente a America/Sao_Paulo desde 2019 (Decreto nº 9.772/2019), porque o `tzdata` não está instalado no Windows e instalar dependência exige confirmação.
- **ADR-008 necessário:** no build de 04/12 a booster box (`654137`) custava US$ 369,16 × PTAX de venda 5,6934 ≈ R$ 2.101,77, acima de R$ 1.000. Pelo CA-15.3, a carteira `selado` precisa do fallback do ADR-008.
- D0 pela data de referência: com P07 e P23 juntos, o D0 atual é 2026-12-04 (build contido em `dt=2026-12-05`).
- Interpretações registradas: o corte da Pergunta 5 é medido em D0; "carta" = `productId` + `subTypeName` com `Rarity`, exceto Code Card; `gold_turma` publica só o cenário oficial 0.15; desempate da `cesta_raras` por `productId` e `subTypeName`; silver e gold em `silver/<tabela>/group_id=24448/` e `gold/<tabela>/group_id=24448/`.
- O registro da tarefa no Agendador de Tarefas não foi executado: altera o ambiente e fica com a aluna.

**Verificação:**
- `uv run pytest`: 130 testes passaram, 15 deles novos.
- `uv run ruff check .` e `uv run ruff format --check .`: saída 0.
- `uv run python -m pfl schedule-command`: imprimiu o registro às 18:00, sem aviso de fuso (máquina em UTC−3) e sem executar nada.

**Prompt de aprovação do bloco (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, docs/fontes.md, specs/spec.md, specs/plan.md, specs/tasks.md e docs/prompts.md, e execute em dois passos integrados:

**Passo 1 — Aprovação e commit do bloco T-06, T-07 e T-18:**
1. Aprovo as escolhas feitas na execução anterior com as seguintes observações:
   - Manter ADR-008 (booster box 654137 acima de R$ 1.000 no selado) e ADR-009 (carteira propria) abertos, registrando explicitamente que não bloqueiam a camada Silver.
   - Confirmar D0 = 2026-12-04 pela data de negócio, recorte de US$ 5 em D0 na Pergunta 5, definição de "carta" (par productId + subTypeName com raridade preenchida, sem Code Card), publicação de gold_turma com taxa_venda = 0.15 (permitindo sensibilidade 0.0 no dashboard), desempate na cesta_raras por productId e subTypeName, e prefixos propostos silver/<tabela>/group_id=24448/ e gold/<tabela>/group_id=24448/.
2. Atualize o gate de aprovação (2026-12-05) e o registro em docs/prompts.md (incluindo este prompt literal), e marque T-06 e T-07 como ✅ em specs/tasks.md (mantendo T-18 em 🔄 até o registro da tarefa agendada no Windows pela aluna).
3. Rode uv run pytest, uv run ruff check . e uv run ruff format --check ., verifique que .env e .pfl/ não entram no stage nem no commit, e faça o git commit (SEM git push) desse bloco.

**Passo 2 — Implementação da camada Silver (T-19 a T-22):**
4. Implemente o núcleo da camada Silver para group_id=24448 (PFL) conforme specs/spec.md, specs/plan.md e specs/tasks.md:
   - Modelos/validações em Pydantic para produtos, preços TCGCSV, PTAX e CDI (SGS 12);
   - Preservação de market_price nulo como NULL (nunca zero) e registro auditável de rejeições e lacunas/datas de negócio (incluindo o caso de data do build vs. data da partição/coleta, sem alterar raw/);
   - Comando/rotina idempotente de reconstrução (rebuild-silver) escrevendo sob o prefixo da Silver com PUT condicional / sem sobrescrita destrutiva e sem tocar em raw/;
   - Testes unitários em pytest (sem rede e sem escrita remota) e atualização de status das tarefas da Silver concluídas em specs/tasks.md.
5. Rode novamente uv run pytest, uv run ruff check . e uv run ruff format --check ., deixe o novo bloco da Silver pronto para commit (SEM commitar ainda e SEM git push) e prepare o registro para docs/prompts.md.

[E] Exemplos
- Commit do Passo 1 concluído de forma limpa com .env e .pfl/ ignorados/fora do Git.
- rebuild-silver testado com pytest, preservando NULL em market_price e registrando rejeições/lacunas sem modificar raw/.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env ou credenciais/segredos em código, logs, testes, docs, prompts ou respostas.
- Nunca apague ou sobrescreva objetos em raw/ e não execute git push.
- Pare ao final e aguarde minha revisão antes de commitar o Passo 2 ou avançar.

[T] Tipo de saída
Responda em português com:
1. Resumo do commit do Passo 1 (hash, arquivos e status de T-06/T-07/T-18).
2. Resumo da implementação da camada Silver no Passo 2 (módulos, regras de nulos/rejeições/lacunas e rebuild-silver).
3. Resultado de uv run pytest, uv run ruff check . e uv run ruff format --check . e estado do git status.
4. Bloco de registro pronto para docs/prompts.md e checklist antes do commit do Passo 2.

[E] Extras
Pare ao final desta resposta e aguarde minha revisão antes de commitar ou avançar.

e veja se eu já posso rodar uv run python -m pfl schedule-command
```

**Decisões aprovadas pela aluna (2026-12-05):**
- ADR-008 (fallback do `selado`, booster box `654137` acima de R$ 1.000) e ADR-009 (`propria`) continuam abertos e **não bloqueiam a camada Silver**.
- D0 = 2026-12-04 pela data de negócio; corte de US$ 5 medido em D0 na Pergunta 5; "carta" = `productId` + `subTypeName` com `Rarity` preenchida, sem Code Card; `gold_turma` com `taxa_venda = 0.15` (sensibilidade 0.0 no dashboard); desempate da `cesta_raras` por `productId` e `subTypeName`; prefixos `silver/<tabela>/group_id=24448/` e `gold/<tabela>/group_id=24448/`.
- Registradas em `specs/spec.md` §4.2 ("Confirmações da revisão da aluna") e §4.4.

**Status em `specs/tasks.md`:** T-06 e T-07 ✅; T-18 🔄 até a aluna registrar a tarefa no Agendador de Tarefas do Windows.

**Gate:** aprovado pela aluna em 2026-12-05.

**Commit:** `feat(T-18): consolida decisoes da T-06, revisa spec e plano (T-07) e cria coleta diaria agendada [RF-01] [RNF-02]`

---

## Etapa 6, T-19 a T-22: camada `silver/` (modelos, construtor, lacunas e `rebuild-silver`)

**Data:** 2026-12-05

**Prompt recebido:** o mesmo prompt registrado literalmente na seção anterior ("Prompt de aprovação do bloco"), **Passo 2**, itens 4 e 5.

**Autorização registrada:** instalação do `pyarrow` (dependência de runtime, `uv add pyarrow`, versão 26.0.1) autorizada pela aluna em 2026-12-05, respondendo a uma pergunta do agente (AGENTS.md §2.2).

**Arquivos gerados ou alterados:**
- `src/pfl/silver_models.py` (T-19): modelos Pydantic `TcgProduct`, `TcgPrice`, `PtaxQuote` e `CdiRate`, com os campos de docs/fontes.md; `Decimal` com até 6 casas (8 no CDI); preço nulo continua `None`; tipo do produto (carta, selado, code_card).
- `src/pfl/silver_build.py` (T-20, T-21): transformação pura de `raw/` para 7 tabelas (`produtos`, `precos`, `ptax`, `cdi`, `rejeicoes`, `lacunas`, `datas_referencia`), data de referência do build TCGCSV (P23), seleção entre coletas da mesma data, deduplicação e conflitos de PTAX e CDI, lacunas de calendário, e `build_id` derivado do conteúdo de `raw/`.
- `src/pfl/silver_io.py` (T-22): esquemas Parquet, leitura de `raw/` só com `list_objects_v2` e `get_object`, gravação local atômica com ponteiro `CURRENT`, publicação com PUT condicional só sob `silver/` (manifesto por último) e `rebuild_silver`.
- `src/pfl/cli.py`: subcomando `rebuild-silver` (`--read-remote`, `--allow-remote-write`, `--out-dir`), com o tempo da reconstrução na saída (H19).
- `tests/test_silver_build.py` (30 testes) e `tests/test_silver_rebuild.py` (17 testes).
- `pyproject.toml` e `uv.lock`: `pyarrow`.
- `specs/tasks.md` (T-19 a T-22 em revisão), `specs/plan.md` §4.3 (regras e layout da silver), `specs/spec.md` RF-06 (regra da data de referência) e `README.md`.

**Decisões de implementação para a revisão:**
- **Data de referência do TCGCSV:** coleta antes de 20:00 UTC recebe o build do dia UTC anterior; entre 20:00 e 21:00 UTC a data fica marcada como incerta; sem metadado, usa D e marca incerta. A coleta real de 05/12 (03:54 UTC) recebe 2026-12-04.
- **Coletas repetidas** da mesma data de referência: vence a mais recente; a outra fica auditada em `datas_referencia`.
- **PTAX:** a chave natural inclui a data e hora do boletim, porque há 3 boletins Intermediários por dia (achado no teste com a fixture real; a primeira versão gerava falsos conflitos).
- **Tabela nova `datas_referencia`**, além das 6 do plano, para auditar a data de coleta contra a data de negócio.
- **Builds versionados pelo conteúdo** (`build=<id>`): a publicação nunca sobrescreve; builds antigos ficam no RustFS e localmente.

**Verificação:**
- `uv run pytest`: 177 testes passaram, 47 deles novos.
- `uv run ruff check .` e `uv run ruff format --check .`: saída 0.
- Nenhuma execução real sobre o RustFS foi feita: `rebuild-silver --read-remote` e `--allow-remote-write` aguardam autorização.

**Prompt de aprovação do bloco (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, docs/fontes.md, specs/spec.md, specs/plan.md, specs/tasks.md e docs/prompts.md (considerando o commit 37228e3 concluído), e execute em dois passos integrados:

**Passo 1 — Aprovação e commit da camada Silver (T-19 a T-22):**
1. Aprovo a implementação da camada Silver (T-19 a T-22) com as seguintes definições:
   - Regra das 20:00 UTC: corte de publicação diária do TCGCSV em 20:00 UTC (coleta antes desse horário mapeia para a data de negócio do dia anterior), registrando explicitamente a faixa de transição das 20:00 às 21:00 UTC e mantendo raw/ imutável;
   - Tabela datas_referencia: aprovada para registrar o mapeamento entre data da coleta/partição e data de negócio sem alterar raw/;
   - Conflitos de PTAX/CDI e reexecuções: "vence a coleta mais recente" (com chave da PTAX incluindo hora do boletim), mantendo divergências registradas em lacunas para auditoria;
   - ADR-008 e ADR-009 permanecem abertos sem bloquear Silver nem Gold.
2. Atualize o gate de aprovação (2026-12-05) e o registro em docs/prompts.md (incluindo este prompt literal) e marque T-19, T-20, T-21 e T-22 como ✅ em specs/tasks.md.
3. Rode uv run pytest, uv run ruff check . e uv run ruff format --check ., verifique que .env e .pfl/ não entram no stage nem no commit, e faça o git commit (SEM git push) do bloco da Silver.

**Passo 2 — Primeira execução real do rebuild-silver no RustFS:**
4. Com minha autorização explícita de leitura e escrita remota na Silver, execute a primeira execução real do rebuild-silver lendo o RustFS e publicando na Silver (`--read-remote` e `--allow-remote-write`), sem apagar ou sobrescrever nada em raw/ e registrando o tempo de execução (H19) e os builds/contagens resultantes.
5. Atualize o registro em docs/prompts.md com o resultado da execução real do rebuild-silver, rode novamente uv run pytest, uv run ruff check . e uv run ruff format --check ., e pare ao final aguardando minha revisão antes de commitar o resultado da execução real ou avançar.

[E] Exemplos
- Commit da Silver concluído de forma limpa, com T-19 a T-22 em ✅ e .env / .pfl/ fora do Git.
- Primeira execução real de rebuild-silver no RustFS concluída com tempo H19 medido, PUT condicional na Silver e raw/ intacto.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env ou credenciais/segredos em código, logs, testes, docs, prompts ou respostas.
- Nunca apague ou sobrescreva objetos em raw/ e não execute git push.
- Pare ao final e aguarde minha revisão antes de commitar o Passo 2 ou avançar.

[T] Tipo de saída
Responda em português com:
1. Resumo do commit da Silver (hash, arquivos e status de T-19 a T-22).
2. Resumo da 1ª execução real do rebuild-silver no RustFS (tempo H19, prefixos/contagens e confirmação de raw/ intacto).
3. Resultado de uv run pytest, uv run ruff check . e uv run ruff format --check . e estado do git status.
4. Bloco de registro pronto para docs/prompts.md e checklist antes do commit da execução real.

[E] Extras
Pare ao final desta resposta e aguarde minha revisão antes de commitar ou avançar.
```

**Decisões aprovadas pela aluna (2026-12-05):**
- Corte de publicação diária do TCGCSV em 20:00 UTC (coleta antes do corte = data de negócio do dia anterior), com a faixa de transição 20:00–21:00 UTC marcada como incerta e `raw/` imutável.
- Tabela `datas_referencia` aprovada.
- Em reexecuções e em conflitos de PTAX/CDI vence a coleta mais recente (chave da PTAX com a hora do boletim), com a divergência registrada em `lacunas`.
- ADR-008 e ADR-009 continuam abertos, sem bloquear a Silver nem a Gold.
- Registradas em `specs/spec.md` §4.2 e `specs/plan.md` §4.3.

**Status em `specs/tasks.md`:** T-19, T-20, T-21 e T-22 ✅.

**Gate:** aprovado pela aluna em 2026-12-05.

**Commit:** `feat(T-22): implementa camada silver com rebuild-silver idempotente [RF-06] [RF-07] [RF-19]`

---

## Etapa 6, T-22: primeira execução real do `rebuild-silver` (somente leitura do RustFS)

**Data:** 2026-12-05

**Prompt recebido:** o prompt de aprovação registrado literalmente na seção anterior, **Passo 2**, itens 4 e 5 (autorização explícita de leitura e escrita remota na Silver).

**Achado antes da escrita e decisão da aluna:**
- Uma listagem somente leitura do bucket mostrou que `silver/` já tinha 167 objetos de 10 coleções, todos num layout comum: `silver/produto/group_id=X/produto.parquet`, `silver/preco_diario/group_id=X/data=AAAA-MM-DD/preco.parquet`, `silver/cambio_diario/…`, `silver/cdi_diario/…`, `silver/colecao/…` e `silver/quarentena/…`. Em `raw/`, as outras coleções particionam por `data=`; a PFL usa `dt=`.
- Esse layout difere do aprovado para a PFL (`silver/<tabela>/group_id=24448/build=<id>/`). O agente perguntou antes de gravar, e a aluna decidiu **só ler agora**: rodar `rebuild-silver --read-remote`, sem `--allow-remote-write`, e decidir depois o alinhamento com o padrão da turma (spec §4.4, item 5).

**Execução:** `uv run python -m pfl rebuild-silver --read-remote`

| Item | Resultado |
|---|---|
| Objetos brutos lidos | 4 (`raw/{tcgplayer,bcb_ptax,bcb_cdi}/group_id=24448/dt=2026-12-05/…`) |
| Build | `a4a9a6f6a3c59212`, em `.pfl/silver/` (local, ignorado pelo Git) |
| Tabelas | `produtos` 159 (130 cartas, 25 selados, 4 Code Cards), `precos` 242, `ptax` 25 (5 Fechamentos de 30/11 a 04/12), `cdi` 4 (30/11 a 03/12), `rejeicoes` 0, `lacunas` 3, `datas_referencia` 2 |
| Data de negócio | `dt=2026-12-05` (coleta 03:54 UTC) → data de referência **2026-12-04**, não incerta (P23) |
| Lacunas | `preco_referencia_nulo` (685215), `produto_sem_preco` (688345), CDI de 04/12 ainda não publicado na coleta |
| `market_price` | 1 NULL, 0 zeros |
| **Tempo (H19)** | **0,62 s** na 1ª execução; 0,56 s na reexecução |
| Reexecução | mesmo build, `already_exists` (idempotente) |
| RustFS | nada gravado: `raw/` (669 objetos) e `silver/` (167 objetos) com chaves, ETags, datas e tamanhos idênticos antes e depois |

**Verificação:** `uv run pytest` (177 passaram), `uv run ruff check .` e `uv run ruff format --check .` com saída 0.

**Arquivos alterados:** `specs/spec.md` §4.4 (evidência do padrão da turma e item 5 aberto), `specs/tasks.md` (linha da T-22) e este registro.

**Prompt de aprovação (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, docs/fontes.md, specs/spec.md, specs/plan.md, specs/tasks.md e docs/prompts.md (considerando o commit 7b870c4 concluído), e execute em dois passos integrados:

**Passo 1 — Commit do registro da 1ª execução real (somente leitura) e confirmação do agendador:**
1. Atualize o gate de aprovação no registro da primeira execução real em docs/prompts.md (incluindo este prompt literal) e marque T-18 como ✅ em specs/tasks.md (visto que a tarefa PFL-24448-coleta-diaria foi registrada no Agendador do Windows com status Ready).
2. Rode uv run pytest, uv run ruff check . e uv run ruff format --check ., verifique que .env e .pfl/ não entram no stage nem no commit, e faça o git commit (SEM git push) do registro da execução real.

**Passo 2 — Alinhamento da camada Silver ao padrão da turma (opção a) e publicação:**
3. Atualize specs/spec.md, specs/plan.md, specs/tasks.md e a camada Silver (src/pfl/silver_build.py, src/pfl/silver_io.py, src/pfl/silver_models.py, src/pfl/cli.py e testes em tests/) para adotar o padrão comum da turma na Silver (produto, preco_diario particionado por data=AAAA-MM-DD, cambio_diario, cdi_diario, colecao e quarentena sob group_id=24448), preservando raw/ 100% intacto e imutável, mantendo NULL em market_price e registrando rejeições/lacunas/datas de referência.
4. Rode uv run pytest, uv run ruff check . e uv run ruff format --check ., execute rebuild-silver --read-remote --allow-remote-write para publicar a nova Silver no RustFS (medindo tempo H19), registre tudo em docs/prompts.md e pare aguardando minha revisão antes de commitar o Passo 2 (SEM git push).

[E] Exemplos
- Commit do Passo 1 feito sem .env ou .pfl/, com T-18 em ✅ e gate atualizado.
- Silver alinhada ao padrão da turma, testada com pytest e publicada via PUT condicional sem alterar raw/.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env ou credenciais/segredos em código, logs, testes, docs, prompts ou respostas.
- Nunca apague ou sobrescreva objetos em raw/ e não execute git push.
- Pare ao final e aguarde minha revisão antes de commitar o Passo 2 ou avançar.

[T] Tipo de saída
Responda em português com:
1. Resumo do commit do Passo 1 (hash, arquivos e status de T-18).
2. Resumo da adaptação ao padrão da turma e da publicação da Silver no Passo 2 (tabelas, particionamento, tempo H19 e confirmação de raw/ intacto).
3. Resultado de uv run pytest, uv run ruff check . e uv run ruff format --check . e estado do git status.
4. Bloco de registro para docs/prompts.md e checklist antes do commit do Passo 2.

[E] Extras
Pare ao final desta resposta e aguarde minha revisão antes de commitar ou avançar.
```

**Decisão da aluna:** opção (a), alinhar a Silver da PFL ao padrão observado na turma (registrado na seção seguinte).

**Confirmação do agendador (T-18), verificada em 2026-12-08 só com leitura (`Get-ScheduledTask`, `Get-ScheduledTaskInfo` e `.pfl/logs/daily_runs.jsonl`):**
- Tarefa `PFL-24448-coleta-diaria` registrada, estado `Ready`; última execução em 08/12/2026 às 18:00:01 com resultado 0; próxima em 09/12/2026 às 18:00.
- Execuções do `pfl daily`: D=2026-12-06 (iniciada 2026-12-07T02:02 UTC, saída 0), D=2026-12-07 (21:00 UTC, saída 0) e D=2026-12-08 (21:00 UTC, saída 0).
- **Lacuna real:** não houve execução em 05/12 às 18:00, porque a tarefa ainda não estava registrada. A coleta de D=2026-12-06 começou às 02:02 UTC de 07/12, antes do corte das 20:00 UTC, e por isso contém o build de **06/12**. A data de referência **2026-12-05 ficou sem coleta TCGCSV**: os produtos desse dia não são recuperáveis, e os preços só pelo arquivo opcional do TCGCSV (P25). A Silver registra a data como `ausencia_coleta`, sem preencher nada.

**Status em `specs/tasks.md`:** T-18 ✅.

**Gate:** aprovado pela aluna em 2026-12-08.

**Commit:** `data(T-22): registra primeira execucao real do rebuild-silver e confirma agendador [RF-07] [RNF-02]`

---

## Etapa 6, T-22 (Passo 2): Silver alinhada ao padrão da turma e publicada no RustFS

**Data:** 2026-12-08

**Prompt recebido:** o prompt registrado literalmente na seção anterior ("Prompt de aprovação (literal)"), **Passo 2**, itens 3 e 4.

**Decisões da aluna nesta etapa (respostas literais às perguntas do agente):**
- Publicação quando a chave fixa da turma já existe com outro conteúdo: "Substituir com If-Match (Recomendado)".
- `colecao.responsavel`: "Usar mirela_psr".

**O que mudou:**
- `src/pfl/silver_build.py`: `SILVER_RULES_VERSION = "2"`; `to_class_tables` projeta as tabelas internas (validadas com Pydantic, sem mudança em `silver_models.py`) no padrão da turma; constantes `CLASS_TABLES` e `COLECAO` (nome, sigla e `publishedOn` 2025-11-14 de docs/fontes.md §1.2).
- `src/pfl/silver_io.py`: esquemas da turma (ids int32, preços double, `data_hora_cotacao` timestamp[us]), chaves `silver/<tabela>/group_id=24448/<arquivo>.parquet` e `preco_diario` particionado por `data=AAAA-MM-DD`; manifesto só local (`_manifest.json`); publicador create (`If-None-Match: *`) / inalterado (mesmo SHA-256) / substituição (`If-Match` no ETag lido), que recusa chaves fora da silver da coleção e nunca apaga.
- `src/pfl/cli.py`: a saída do `rebuild-silver` mostra linhas por tabela, partições e criados/inalterados/substituídos.
- `tests/test_silver_rebuild.py`: reescrito (31 testes): layout e partição, tipos da turma, NULL em `market_price`, quarentena, manifesto local, criação/inalterado/substituição com `If-Match`, falha do `If-Match` (412 e 501) sem sobrescrever, 13 chaves recusadas (inclusive `group_id` de colega e `raw/`), `raw/` intacto e partição antiga intocada quando chega um dia novo.
- Documentação: spec §4.2 (decisões de 2026-12-08), §4.4 (item 5 adotado; H19 medido), plano §4.3 e E18, tasks (T-22) e README.

**Verificação local:** `uv run pytest` → 191 passaram; `uv run ruff check .` → sem erros; `uv run ruff format --check .` → 36 arquivos formatados.

**Execução real:** `uv run python -m pfl rebuild-silver --read-remote --allow-remote-write`, das 23:07:02 às 23:07:04 UTC.

| Item | Resultado |
|---|---|
| Objetos brutos lidos | 16 (`dt=2026-12-05` a `dt=2026-12-08`, 4 por dia) |
| Build | `2261a0d53a06fa61`, em `.pfl/silver/` (local, ignorado pelo Git) |
| `produto` | 159 linhas |
| `preco_diario` | 968 linhas em 4 partições: `data=2026-12-04`, `2026-12-06`, `2026-12-07` e `2026-12-08`, com 242 linhas cada; 1 `market_price` NULL por partição (685215), nenhum zero |
| `cambio_diario` | 7 Fechamentos (30/11 a 04/12, 07/12 e 08/12) |
| `cdi_diario` | 6 taxas (30/11 a 04/12 e 07/12), 0,050788 % a.d. |
| `colecao` / `quarentena` | 1 linha / 0 linhas |
| `lacunas` | 15: `ausencia_coleta` 2 (products e prices de **2026-12-05**), `preco_referencia_nulo` 4, `produto_sem_preco` 4 (688345), `sem_publicacao` 5 (PTAX e CDI no fim de semana; CDI de 08/12 ainda não publicado) |
| `datas_referencia` | 8 objetos TCGCSV, todos selecionados e nenhum incerto: `dt=05/12` → 04/12; `dt=06/12` (coleta 02:02 UTC de 07/12) → 06/12; `dt=07/12` → 07/12; `dt=08/12` → 08/12 |
| RustFS | **11 criados**, 0 inalterados, 0 substituídos |
| **Tempo (H19)** | **1,19 s** (medido pelo comando; 1,68 s no relógio do processo, com o início do `uv`) |
| Reexecução | mesmo build, `already_exists` local; RustFS 0 criados, **11 inalterados**, 0 substituídos (1,07 s) |
| Esquemas | as 6 tabelas comuns têm nomes e tipos de coluna **idênticos** aos da silver de outra coleção da turma (leitura somente leitura) |

**`raw/` intacto:** fotos somente leitura do bucket antes e depois (chave, ETag, LastModified, tamanho): `raw/` com 825 objetos idênticos; `silver/` das outras coleções com 229 objetos idênticos; as únicas chaves novas são as 11 da PFL sob `silver/<tabela>/group_id=24448/`. Nenhum objeto foi alterado ou removido.

**Pontos para a revisão:**
- A data de referência 2026-12-05 continua sem partição em `preco_diario` (lacuna real, registrada como `ausencia_coleta`, sem preenchimento).
- `lacunas` e `datas_referencia` são tabelas a mais em relação ao padrão da turma, no mesmo layout.
- O `If-Match` do RustFS real ainda não foi exercitado (nesta publicação todas as chaves eram novas). A primeira substituição real deve acontecer depois da próxima coleta diária (09/12); se o servidor não suportar `If-Match`, a publicação para sem sobrescrever e com mensagem explícita.

**Status em `specs/tasks.md`:** T-22 ✅ mantida, com o alinhamento anotado e o gate aprovado.

**Gate:** aprovado pela aluna em 2026-12-08, com os três pontos da revisão: manter a proteção de `If-Match` (para sem sobrescrever e com mensagem explícita) até a validação real depois da coleta de 09/12; manter 2026-12-05 sem partição de preço, como lacuna real não preenchida; manter `lacunas` e `datas_referencia` publicadas sob `group_id=24448` para auditoria, além das 6 tabelas do padrão da turma.

**Prompt de aprovação (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, docs/fontes.md, specs/spec.md, specs/plan.md, specs/tasks.md e docs/prompts.md (considerando os commits 37228e3 e 3db23d8 concluídos), e execute em dois blocos integrados:

**Bloco 1 — Aprovação e commit do Passo 2 (Silver alinhada ao padrão da turma e publicada):**
1. Aprovo os três pontos da revisão da Silver:
   - Manter a proteção de If-Match na publicação (parando sem sobrescrever com mensagem explícita se houver rejeição) para validação real após a coleta de 09/12;
   - Manter 2026-12-05 sem partição de preço como lacuna real não preenchida;
   - Manter lacunas e datas_referencia publicadas sob group_id=24448 para auditoria, preservando as 6 tabelas do padrão da turma.
2. Atualize o gate de aprovação no registro "Etapa 6, T-22 (Passo 2)" em docs/prompts.md (incluindo este prompt literal).
3. Rode uv run pytest, uv run ruff check . e uv run ruff format --check ., verifique que .env e .pfl/ não entram no stage nem no commit, e faça o git commit (SEM git push) com a mensagem:
   feat(T-22): alinha silver ao padrao da turma e publica no RustFS [RF-06] [RF-07] [RF-19]

**Bloco 2 — Fechamento dos ADR-008 e ADR-009 e base da camada Gold:**
4. Inspecione os dados reais da PFL (group_id=24448) em D0 = 2026-12-04 (a partir dos dados já coletados) e redija os arquivos formais docs/adr/ADR-008-... e docs/adr/ADR-009-...:
   - ADR-008 (carteira selado): registre que o booster box (654137) excede os R$ 1.000,00 iniciais em D0 e aplique o fallback previsto no material escolhendo o produto selado elegível de maior valor dentro do orçamento em D0 (comprando unidades inteiras e enviando eventual sobra ao caixa/CDI);
   - ADR-009 (carteira propria): registre uma regra determinística e auditável de R$ 1.000,00 em D0 baseada nas CARTAS PRIORIDADE da coleção PFL (Mega Charizard X ex 125/094, Mega Charizard X ex 130/094, Mega Charizard X ex 109/094, Toxtricity 103/094, Nymble 096/094 e Zacian 100/094), mapeando cada carta pelos dados reais da PFL em D0 (excluindo Code Card e exigindo market_price válido em D0), dividindo o capital inicial igualmente entre as cartas elegíveis da lista (com desempate determinístico por productId + subTypeName se houver múltiplas variações/acabamentos), comprando apenas unidades inteiras em D0, sem rebalanceamento futuro, com sobra em caixa rendendo CDI nos dias úteis e liquidação/taxa conforme as regras da turma.
5. Atualize specs/spec.md, specs/plan.md e specs/tasks.md (marcando T-29 e T-33 como concluídas após os ADRs), implemente a base inicial da camada Gold e das métricas/carteiras com testes unitários em pytest (sem rede e sem escrita remota), rode uv run pytest, uv run ruff check . e uv run ruff format --check ., registre em docs/prompts.md e PARE ao final aguardando minha revisão antes de commitar o Bloco 2 ou fazer push.

[E] Exemplos
- Commit do Bloco 1 concluído com segurança, sem .env, sem .pfl/ e sem git push.
- ADR-008 e ADR-009 commitados antes do cálculo automatizado das carteiras, com base da Gold testada por pytest e ruff limpo.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env ou credenciais/segredos em código, logs, testes, docs, prompts ou respostas.
- Nunca apague ou sobrescreva objetos em raw/ e não execute git push.
- Pare ao final e aguarde minha revisão antes de commitar o Bloco 2 ou avançar.

[T] Tipo de saída
Responda em português com:
1. Resumo do commit do Bloco 1 da Silver (hash, arquivos e verificações).
2. Resumo do ADR-008 e ADR-009 (ativo/regra escolhida em D0 = 2026-12-04 com as cartas prioridade).
3. Resumo da base da camada Gold implementada e status das tarefas em specs/tasks.md.
4. Resultado de uv run pytest, uv run ruff check . e uv run ruff format --check ., estado do git status e bloco para docs/prompts.md.

[E] Extras
Pare ao final desta resposta e aguarde minha revisão antes de commitar o Bloco 2 ou avançar.
```

**Commit:** `feat(T-22): alinha silver ao padrao da turma e publica no RustFS [RF-06] [RF-07] [RF-19]`

---

## Etapa 6, Bloco 2: ADR-008, ADR-009 e base da camada Gold (T-23 a T-33)

**Data:** 2026-12-08

**Prompt recebido:** o prompt registrado literalmente na seção anterior ("Prompt de aprovação (literal)" da T-22, Passo 2), **Bloco 2**, itens 4 e 5. O Bloco 1 do mesmo prompt resultou no commit `9aadb68`.

**Dados reais usados em D0 = 2026-12-04:** silver local `build=2261a0d53a06fa61` (a mesma publicada no RustFS), partição `preco_diario/…/data=2026-12-04` e PTAX de Fechamento de 04/12 (compra 5,6928, venda 5,6934). Nenhuma chamada de rede e nenhuma escrita remota.

**ADRs (docs/adr/):**
- **ADR-008** (`selado`): a booster box `654137` custa US$ 369,16 × 5,6934 = **R$ 2.101,78** em D0, acima de R$ 1.000,00. Fallback: o selado elegível de maior valor que caiba no orçamento (sem cartas e sem Code Card, com `market_price` válido, desempate por `productId` e `subTypeName`).
  - Ativo: **Elite Trainer Box `654136`** (US$ 149,12, R$ 848,999808).
  - Compra: **1 unidade**; caixa **R$ 151,000192** rendendo CDI; `fallback_usado = true`.
- **ADR-009** (`propria`): as 6 cartas prioridade foram mapeadas por número e nome, todas com um acabamento (`Holofoil`), nenhuma Code Card. N = 6, cota **R$ 166,66**.

  | Carta | productId | R$ em D0 | Unidades |
  |---|---|---|---|
  | Mega Charizard X ex 125/094 | 662184 | 2.996,38 | 0 |
  | Mega Charizard X ex 130/094 | 662185 | 1.000,67 | 0 |
  | Mega Charizard X ex 109/094 | 662183 | 116,89 | 1 |
  | Toxtricity 103/094 | 662235 | 9,34 | 17 |
  | Nymble 096/094 | 662204 | 6,89 | 24 |
  | Zacian 100/094 | 662245 | 19,41 | 8 |

  Investido R$ 596,269782; caixa **R$ 403,730218** rendendo CDI; sem rebalanceamento.
- Antes dos ADRs, o `build-gold` real falhou com "fallback requer ADR-008 (booster box custa R$ 2101.78 em D0, acima de R$ 1.000,00)", conforme o CA-15.3.

**Base da Gold implementada (local, sem rede, sem escrita remota):**
- `src/pfl/gold.py`:
  - leitura da silver local;
  - `dim_produto` (carta, selado, code_card) e `dim_data`;
  - `fato_mercado_diario` e `fato_preco_diario` (BRL pela PTAX de venda; dia sem boletim usa o Fechamento anterior, com marca; sem boletim, BRL nulo);
  - decomposição de efeitos P11 e `fato_efeitos`;
  - filtros estritos sem Code Card.
- `src/pfl/carteiras.py`:
  - as 5 carteiras com Decimal e caixa rendendo CDI composto;
  - avaliação diária com carry-forward marcado;
  - cenários `SALE_FEE_RATE` e 0,0, com `dolar` e `cdi` isentas;
  - verificação de ADR aprovado (`**Status:** Aprovado`) e prévia do contrato `gold_turma` (RF-18).
- `src/pfl/gold_io.py`: esquemas explícitos (DECIMAL(20,6) e (20,10)); gravação atômica em `.pfl/gold/<tabela>/group_id=24448/<tabela>.parquet`.
- `src/pfl/cli.py`: subcomando `build-gold`.
- `tests/test_gold.py` (14 testes) e `tests/test_carteiras.py` (25 testes): CA-08.1 (sem órfãos), CA-09.1 a 09.3, CA-10.1 e 10.2, CA-11.1 e 11.2, CA-15.1 a 15.5, CA-16.1, CA-17.1 e 17.2, RF-18 e determinismo por bytes.
- O DuckDB (plano E04) **não foi instalado**: depende de autorização da aluna (AGENTS.md §2.2). A gold em Parquet fica pronta para ele.

**Execução local:** `uv run python -m pfl build-gold`, em 0,10 s. D0 = 2026-12-04, DN = 2026-12-08.

| Carteira | Caixa em D0 (R$) | DN com taxa 0,15 (R$) | DN sem taxa (R$) |
|---|---|---|---|
| `selado` (fallback) | 151,00 | 895,72 | 1.027,11 |
| `cesta_raras` | 456,11 | 919,62 | 1.001,33 |
| `propria` | 403,73 | 906,24 | 994,85 |
| `dolar` | 0,01 | 1.013,81 | 1.013,81 |
| `cdi` | 1.000,00 | 1.001,02 | 1.001,02 |

Tabelas: `dim_produto` 159, `dim_data` 5, `fato_mercado_diario` 5, `fato_preco_diario` 968, `fato_efeitos` 241, `dim_carteira` 5, `fato_alocacao` 17, `fato_carteira_diaria` 50, `carteira_turma` 25. A data de 05/12 é avaliada com o último preço observado (`carry_forward`) e a PTAX de 04/12 (`ptax_anterior`); a silver continua sem preço nessa data.

**Verificação:** `uv run pytest` → 230 passaram; `uv run ruff check .` → sem erros; `uv run ruff format --check .` → 43 arquivos formatados.

**Documentação:** spec (revisão de 2026-12-08, RF-15, §4.2 e §4.4 itens 1 e 2), plano (§4.4, §4.5, RT-13, §6.1 e §6.2), tasks (T-29, T-32 e T-33 ✅; T-23 a T-28, T-30 e T-31 🔄 com a base implementada) e README.

**Pontos para a revisão:**
- Pela regra aprovada, as duas cartas mais valiosas da `propria` (125/094 e 130/094) recebem 0 unidades em D0, e cerca de 40% da carteira começa em caixa. Mudar isso exige um novo ADR.
- A `cesta_raras` também fica com R$ 456,11 em caixa, porque as 3 cartas mais caras custam mais que R$ 100.
- CA-16.2: o ADR-009 precisa ser commitado **antes** do código da `propria`. Por isso o Bloco 2 vai em dois commits, primeiro os ADRs.
- Instalar o DuckDB: pendente de autorização.

**Gate:** aprovado pela aluna em 2026-12-08: textos do ADR-008 e do ADR-009 aprovados, incluindo a alocação da `propria` com 0 unidades nas duas Charizards acima da cota em D0 (sem olhar o futuro). A instalação do DuckDB foi autorizada.

**Depois da aprovação:**
- `uv add duckdb` instalou o **duckdb 2.0.1** (`pyproject.toml` e `uv.lock`).
- Novo teste `test_duckdb_le_a_gold_sem_chaves_orfas_ca_08_1` (`tests/test_carteiras.py`, agora com 26 testes): o DuckDB lê os Parquet da gold e encontra 0 chaves órfãs (CA-08.1).
- Na gold real local, o DuckDB também encontrou 0 órfãos de produto e de data, e os mesmos valores de DN da tabela acima.
- T-23 passa de "consulta DuckDB depende da instalação" para base com a consulta DuckDB coberta.
- Verificação: `uv run pytest` → 231 passaram; ruff check e format limpos.

**Prompt de aprovação (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, docs/fontes.md, specs/spec.md, specs/plan.md, specs/tasks.md e docs/prompts.md (considerando o commit 9aadb68 concluído), e execute a finalização do Bloco 2 na ordem abaixo:

1. Aprovo os textos do ADR-008 e do ADR-009 (incluindo a alocação da carteira propria com as 6 cartas prioridade e 0 unidades nas duas Charizards acima da cota individual em D0, sem olhar o futuro) e autorizo instalar o duckdb com uv add duckdb caso necessário para a base analítica/DuckDB.
2. Atualize o gate de aprovação da seção "Etapa 6, Bloco 2" em docs/prompts.md incluindo este prompt literal.
3. Rode uv run pytest, uv run ruff check . e uv run ruff format --check ., verifique que .env e .pfl/ não entram no stage em nenhum momento, e faça DOIS commits locais (SEM git push):
   - Commit 1 (apenas docs/adr/): docs(T-32): registra ADR-008 e ADR-009 das carteiras selado e propria [RF-15] [RF-16]
   - Commit 2 (demais arquivos alterados/novos do Bloco 2): feat(T-33): implementa base da gold e simulacao das carteiras [RF-08] [RF-09] [RF-10] [RF-11] [RF-15] [RF-16] [RF-17]
4. Confirme a ordem com git log --oneline -- docs/adr/ADR-009* src/pfl/carteiras.py, rode novamente uv run pytest, uv run ruff check . e uv run ruff format --check ., e pare ao final aguardando minha revisão antes de avançar.

[E] Exemplos
- Dois commits limpos em sequência, com docs/adr/ antes do código das carteiras, sem .env, sem .pfl/ e sem git push.
- pytest e ruff passando após a instalação do duckdb e os commits.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env ou credenciais/segredos em código, logs, testes, docs, prompts ou respostas.
- Nunca apague ou sobrescreva objetos em raw/ e não execute git push.
- Pare ao final e aguarde minha revisão antes de avançar.

[T] Tipo de saída
Responda em português com:
1. Resumo dos dois commits do Bloco 2 (hashes, mensagens, arquivos e verificação da ordem no git log).
2. Status da instalação do duckdb e das tarefas em specs/tasks.md.
3. Resultado de uv run pytest, uv run ruff check . e uv run ruff format --check . e estado do git status.
4. Registro resumido em docs/prompts.md e próximos passos sugeridos.

[E] Extras
Pare ao final desta resposta e aguarde minha revisão antes de avançar.
```

**Commits (sem `git push`), nesta ordem, para o CA-16.2:**
1. `docs(T-32): registra ADR-008 e ADR-009 das carteiras selado e propria [RF-15] [RF-16]` (só `docs/adr/`);
2. `feat(T-33): implementa base da gold e simulacao das carteiras [RF-08] [RF-09] [RF-10] [RF-11] [RF-15] [RF-16] [RF-17]`.

---

## Etapa 6: ADR-010 (`cesta_raras`) e gates da base Gold (T-23 a T-28, T-30, T-31)

**Data:** 2026-12-12

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Leia AGENTS.md, docs/01_objetivos_negocio.md, docs/fontes.md, specs/spec.md, specs/plan.md, specs/tasks.md, docs/prompts.md e os ADRs em docs/adr/ (considerando os commits c8d05b8 e c52a95b concluídos), e execute em dois passos integrados:

**Passo 1 — Formalização do ADR-010 (cesta_raras) e fechamento dos gates da base Gold (T-23 a T-28, T-30 e T-31):**
1. Crie docs/adr/ADR-010-carteira-cesta-raras.md formalizando a regra da carteira cesta_raras em D0 = 2026-12-04 (R$ 100,00 em cada uma das 10 cartas elegíveis de maior market_price em D0, sem Code Card, em unidades inteiras, desempate determinístico por productId + subTypeName, sobra em caixa rendendo CDI nos dias úteis, liquidação/taxa conforme regras da turma e publicação no contrato gold_turma/carteira/group_id=24448/carteira.parquet).
2. Atualize specs/spec.md, specs/plan.md, specs/tasks.md (marcando T-23 a T-28, T-30 e T-31 conforme validados) e docs/prompts.md (incluindo este prompt literal), rode uv run pytest, uv run ruff check . e uv run ruff format --check ., e faça um commit local (SEM git push, sem .env e sem .pfl/) para o ADR-010 e os gates da Gold.

**Passo 2 — Preparação da publicação da Gold/gold_turma e base do dashboard (sem escrita remota no RustFS sem autorização explícita):**
3. Implemente a geração/validação do artefato gold_turma/carteira/group_id=24448/carteira.parquet localmente (com taxa_venda = 0.15 e suporte a sensibilidade 0.0) e a estrutura inicial do dashboard em Python/Streamlit (lendo via DuckDB, com alternância BRL/USD, imagem, link do TCGplayer e as 5 perguntas), sem publicar remotamente no RustFS neste passo.
4. Rode uv run pytest, uv run ruff check . e uv run ruff format --check ., registre em docs/prompts.md e PARE ao final aguardando minha revisão antes de commitar o Passo 2 ou autorizar a escrita remota no RustFS.

[E] Exemplos
- ADR-010 commitado com gates da Gold atualizados, sem .env, sem .pfl/ e sem git push.
- Artefato gold_turma e estrutura inicial do dashboard testados localmente com pytest e ruff limpo, aguardando revisão antes do commit/publicação remota.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env ou credenciais/segredos em código, logs, testes, docs, prompts ou respostas.
- Nunca apague ou sobrescreva objetos em raw/, não publique remotamente no RustFS neste passo e não execute git push.
- Pare ao final e aguarde minha revisão antes de commitar o Passo 2 ou avançar.

[T] Tipo de saída
Responda em português com:
1. Resumo do commit do Passo 1 (hash, ADR-010, arquivos e status de T-23 a T-28, T-30 e T-31).
2. Resumo do Passo 2 (estrutura de gold_turma e base do dashboard Streamlit/DuckDB).
3. Resultado de uv run pytest, uv run ruff check . e uv run ruff format --check . e estado do git status.
4. Bloco de registro para docs/prompts.md e checklist antes do commit do Passo 2.

[E] Extras
Pare ao final desta resposta e aguarde minha revisão antes de commitar ou avançar.
```

**Passo 1 (este registro):**
- **ADR-010** ([docs/adr/ADR-010-carteira-cesta-raras.md](adr/ADR-010-carteira-cesta-raras.md)) formaliza a regra P08 com os dados reais de D0 = 2026-12-04:
  - 10 pares de cartas sem selados nem Code Cards, ordenados por `market_price` com desempate por `productId` e `subTypeName`;
  - R$ 100,00 por par em unidades inteiras;
  - as 3 Mega Charizard X ex (125, 130 e 109/094) recebem 0 unidades; Wigglytuff 105/094 recebe 3 e as outras 6 recebem 1;
  - investido R$ 543,890502 e caixa inicial **R$ 456,109498**, rendendo CDI;
  - publicação no contrato `gold_turma` com `carteira = 'cesta_raras'`.
- **Ajustes de validação dos gates:**
  - CA-09.3 pede o BRL nulo "marcado como lacuna": nova coluna `sem_ptax` em `fato_preco_diario` (`gold.py`, `gold_io.py`, teste em `tests/test_gold.py`);
  - CA-17.2 pela configuração: novo teste do CLI `build-gold` com `SALE_FEE_RATE=0.10` fictício, que também cobre uma execução completa com sucesso.
- **Gates marcados em `specs/tasks.md`:** T-23, T-24, T-25, T-26, T-27, T-28, T-30 e T-31 ✅. Desvio registrado na T-27: a simulação roda dentro de `build-gold`, sem subcomando `simulate`.
- **Documentação:** spec (RF-15 e revisão), plano (§4.5 e §6.1) e tasks (T-30 e T-41).
- **Verificação:** `uv run pytest` → 232 passaram; `uv run ruff check .` → sem erros; `uv run ruff format --check .` → 43 arquivos formatados.
- `build-gold` local regenerado (só `.pfl/gold/`). A silver local continua a de 08/12, então o DN local é 2026-12-08.

**Gate do Passo 1:** aprovado no próprio prompt (commit autorizado, sem `git push`).

**Commit:** `docs(T-30): formaliza ADR-010 da cesta_raras e fecha gates da gold [RF-08] [RF-09] [RF-10] [RF-11] [RF-15] [RF-16] [RF-17]`

---

## Etapa 6: Passo 2, artefato `gold_turma` e estrutura inicial do dashboard

**Data:** 2026-12-12

**Prompt recebido:** o prompt registrado literalmente na seção anterior (ADR-010 e gates da Gold), **Passo 2**, itens 3 e 4. O Passo 1 resultou no commit `99587fc`.

**Artefato `gold_turma/carteira/` (T-38, só local):**
- `src/pfl/gold_turma.py`:
  - lê `fato_carteira_diaria` da gold local com DuckDB e monta o contrato RF-18 (`data DATE, group_id INTEGER, carteira VARCHAR, valor_brl DOUBLE, retorno_acumulado DOUBLE, taxa_venda DOUBLE`);
  - valida antes de gravar: colunas e tipos exatos, sem nulos, `group_id = 24448`, as 5 carteiras, uma única `taxa_venda`, `retorno_acumulado = valor_brl/1000 − 1`, sem `(carteira, data)` repetido e o mesmo D0..DN para todas.
- Subcomando `export-gold-turma`, só local e sem ler configuração nem RustFS:
  - oficial (0,15) em `.pfl/export/gold_turma/carteira/group_id=24448/carteira.parquet`, a mesma chave da publicação futura;
  - sensibilidade (0,0) em `.pfl/export/gold_local/carteira_sensibilidade/group_id=24448/taxa_venda=0.0/carteira.parquet`, que nunca vai para `gold_turma/`.
- Execução real local: **contrato válido, 25 linhas** (5 carteiras × 04/12 a 08/12). Nada foi publicado.

**Dashboard (T-34 a T-36, estrutura inicial):**
- `src/pfl/dashboard_data.py` (DuckDB sobre `.pfl/gold`, somente leitura):
  - cabeçalho com período, última data com preço, datas sem preço e uso de PTAX anterior;
  - as 5 perguntas com o texto literal da spec e as métricas do RF-12;
  - moeda BRL/USD, com os valores em USD lidos direto da gold;
  - imagem, aviso "imagem indisponível" e link do TCGplayer;
  - carteiras nos cenários 0,15 e 0,0.
- `src/pfl/dashboard_app.py`: app Streamlit que só desenha os resultados da camada de dados.
- **O Streamlit não está instalado**: a instalação depende de autorização (AGENTS.md §2.2). O app não foi executado. A lógica está coberta por pytest.
- As perguntas 3 a 5 mostram só a PFL, com aviso. As coleções dos colegas entram na T-37 (leitura somente leitura).
- Com os dados reais (D0 04/12, DN 08/12):
  - Pergunta 1: 33 cartas acima de US$ 1 em D0;
  - Pergunta 2: selados 101,18 × cartas Double Rare+ 101,55 (base 100); 05/12 fica sem ponto;
  - Pergunta 4: 3 de 214 cartas somam 80% do valor;
  - Pergunta 5: 10 cartas acima de US$ 5 em D0.
- **Defeito encontrado pelos testes e corrigido:** com uma cesta vazia, a série da Pergunta 2 perdia todas as datas (`CROSS JOIN`); agora toda data aparece, com valor ausente.

**Testes novos:** `tests/test_gold_turma.py` (6) e `tests/test_dashboard.py` (12). Ao todo, `uv run pytest` → 250 passaram; `uv run ruff check .` → sem erros; `uv run ruff format --check .` → 49 arquivos formatados.

**Tasks:** T-34, T-35 e T-36 🔄 estrutura inicial; T-38 🔄 artefato validado localmente, publicação pendente de autorização.

**Gate:** aguardando revisão da aluna antes do commit do Passo 2 e de qualquer escrita remota no RustFS (sem `git push`).

---

## Etapa 6: dashboard com pokébolas em pixel art nas abas e fotos das cartas

**Data:** 2026-12-12

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Leia AGENTS.md, src/pfl/dashboard_app.py, src/pfl/dashboard_data.py, tests/test_dashboard.py e docs/prompts.md (considerando o commit 99587fc concluído), e aplique as melhorias visuais abaixo no dashboard Streamlit:

1. **Pokébolas em pixel art na frente de cada seleção das Perguntas 1 a 5:**
   - Extraia/prepare os ícones individuais das pokébolas da grade de referência em arquivos PNG limpos (sem o fundo quadriculado branco/cinza da grade), salvos em um diretório local do repositório (ex.: src/pfl/assets/pokeballs/q1.png ... q5.png, e o ícone extra se aplicável).
   - Ajuste src/pfl/dashboard_app.py para que cada opção selecionável correspondente às Perguntas 1 a 5 exiba a respectiva pokébola em pixel art na frente da seleção da pergunta (mantendo a seleção funcional e acessível no Streamlit, sem quebrar a estrutura das abas/visões).

2. **Exibição real das fotos das cartas (em vez de só exibir a URL crua em texto):**
   - Ajuste a visualização das cartas (começando pela Pergunta 1 e demais seções que listam cartas com image_url / url) para que a foto da carta apareça visualmente na tela (ex.: galeria/cards com miniatura via st.image, nome, raridade, número, variação de preço e link clicável para o TCGplayer, com fallback seguro e legível quando image_url estiver ausente/nulo ou indisponível, e evitando URLs longas truncadas em texto puro).
   - Garanta que não haja injeção de HTML não escapado e que os testes em tests/test_dashboard.py sejam atualizados/expandidos para cobrir a renderização das imagens das cartas e a associação dos ícones das perguntas sem exigir rede externa.

3. Rode uv run pytest, uv run ruff check . e uv run ruff format --check ., registre o ajuste em docs/prompts.md e PARE ao final aguardando minha revisão antes de commitar ou avançar.

[E] Exemplos
- Cada seleção das Perguntas 1 a 5 exibe sua pokébola em pixel art logo à frente, com PNGs limpos e organizados no repositório.
- As cartas exibem suas imagens reais na interface e links limpos para o TCGplayer, com fallback quando a URL não existe e testes passando sem rede.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env ou credenciais/segredos em código, logs, testes, docs, prompts ou respostas.
- Nunca apague ou sobrescreva objetos em raw/ e não execute git push.
- Pare ao final e aguarde minha revisão antes de commitar ou avançar.

[T] Tipo de saída
Responda em português com:
1. Como os ícones das pokébolas foram extraídos/organizados e ligados à seleção de cada pergunta em src/pfl/dashboard_app.py.
2. Como a exibição das fotos das cartas e links foi implementada (e como o fallback funciona quando não há imagem).
3. Resultado de uv run pytest, uv run ruff check . e uv run ruff format --check . e estado do git status.
4. Bloco de registro para docs/prompts.md.

[E] Extras
Pare ao final desta resposta e aguarde minha revisão antes de commitar ou avançar.
```

A grade de referência (2 linhas × 3 pokébolas em papel quadriculado) veio anexada ao prompt. A primeira tentativa foi interrompida porque o disco C: estava com 0 MB livres. Nada foi gravado no repositório. Depois que a aluna liberou espaço, recebi a mensagem "continue de onde parou".

**Pokébolas (ícones das abas):**
- A grade foi versionada em `src/pfl/assets/pokeballs/grade_referencia.png`.
- `src/pfl/pokebolas.py` faz a extração de forma reproduzível (`uv run python -m pfl.pokebolas`):
  - detecta as linhas cinza da grade;
  - calcula a cor média do miolo de cada célula, sem a linha da grade, e a aproxima de uma paleta fixa de 10 cores medida na própria grade;
  - o branco ligado à borda do sprite vira transparente; o branco cercado pelo contorno é o miolo da pokébola e fica branco.
- Cada pokébola tem 7×7 células. As matrizes revisadas ficam em texto (`SPRITES`), e os PNGs têm 56×56 px (escala 8, vizinho mais próximo): `q1.png` a `q5.png` e `extra.png` (cruz vermelha).
- Ligação com as abas:
  - Pergunta i → `q{i}.png`, e `extra.png` vai para a aba Carteiras (`ABAS`/`ICONES_ABAS` em `dashboard_data.py`);
  - `st.html(css_icones_abas())` põe cada PNG em base64 como `::before` da aba correspondente (`[data-testid="stTab"]:nth-of-type(i)`). O `st.tabs` e os rótulos de texto ficam intactos, e o ícone é só decorativo;
  - dentro de cada aba, o título tem a mesma pokébola via `st.image`, com `alt="Pokébola: <aba>"`.

**Fotos das cartas (Perguntas 1 e 5):**
- `galeria()` desenha cartões de 5 por linha. Cada cartão tem:
  - a foto via `st.image(image_url)`, com `alt` "Foto da carta …". A URL vai direto para o navegador, sem download no servidor;
  - o nome em negrito e "raridade · nº · acabamento";
  - na Pergunta 1, a variação D0→DN em verde ou vermelho e "preço D0 → preço DN"; na Pergunta 5, o retorno acumulado e a volatilidade diária;
  - o botão "Ver no TCGplayer" (`st.link_button`).
- **Fallback:** se `image_url` estiver ausente, vazia ou não for `http(s)://host`, o cartão mostra "imagem indisponível". Sem `url` válida, aparece "link do TCGplayer indisponível". Uma imagem com URL válida que falhe ao carregar no navegador não é detectável sem rede: aparece o `alt` do navegador.
- **Sem injeção:**
  - todo texto vindo da gold passa por `escapar_markdown` (pontuação Markdown, `<>`, `$` e `:` escapados, quebras de linha viram espaço);
  - URLs passam por `url_segura` (só `http`/`https` com host, sem espaços, aspas ou `<>`);
  - o app não usa `unsafe_allow_html`, e o único HTML (`st.html`) tem só seletores fixos e o base64 dos PNGs versionados.
- A tabela de antes continua em "Ver em tabela", agora sem as colunas `image_url`/`url` cruas (só a miniatura e o link "abrir").

**Testes novos (`tests/test_dashboard.py`, +6, sem rede):**
- extração da grade = `SPRITES`, e os PNGs batem com a renderização: fundo transparente, sem cinza da grade;
- ordem aba → ícone e CSS com o base64 de cada PNG;
- escape de Markdown e URL segura contra `javascript:`, `data:` e aspas;
- cartões das Perguntas 1 e 5, com e sem imagem e link;
- o app inteiro roda no `streamlit.testing.v1.AppTest` sobre uma gold sintética:
  - 6 abas e os 6 ícones na ordem;
  - 3 fotos com a URL repassada;
  - 27 avisos "imagem indisponível";
  - links do TCGplayer;
  - nenhum `unsafe_allow_html`.

**Arquivos:**
- novos: `src/pfl/pokebolas.py`, `src/pfl/assets/pokeballs/` (`grade_referencia.png`, `q1.png` a `q5.png`, `extra.png`);
- alterados: `src/pfl/dashboard_app.py`, `src/pfl/dashboard_data.py`, `tests/test_dashboard.py`, `docs/prompts.md`.

**Verificação:** `uv run pytest` → 256 passaram, 3 avisos. Os avisos vêm do Altair (tipo `decimal` inferido como nominal nos gráficos, agora exercitados pelo `AppTest`). `uv run ruff check .` → sem erros. `uv run ruff format --check .` → 50 arquivos formatados.

**Pendências para revisão:**
- O ícone no rótulo das abas depende do `data-testid="stTab"` do Streamlit 1.68 e **não foi conferido no navegador**. O ícone ao lado do título é independente do CSS.
- O `Pillow` é importado diretamente por `pfl.pokebolas`, só ao extrair ou gerar os PNGs. Hoje ele chega como dependência do Streamlit. Declará-lo no `pyproject.toml` altera o ambiente e depende de autorização (AGENTS.md §2.2).

**Gate:** aguardando revisão da aluna antes do commit (sem `git push`).

---

## Etapa 6: gráficos diários de índice base 100 (Perguntas 2 e 3) e das carteiras

**Data:** 2026-12-12

**Prompt recebido (literal):**

```text
[C] Personagem
Você é um engenheiro de dados sênior atuando em Spec-Driven Development (SDD) no repositório individual do aluno na disciplina Data Collection and Storage (MBA em Engenharia de Dados — Mackenzie, Professor Afonso). Estamos na Etapa 6 (implementação acelerada em blocos coesos e auditáveis) para a coleção ME02: Phantasmal Flames (groupId = 24448, sigla PFL). Não execute comandos destrutivos nem exponha segredos.

[R] Pedido
Leia AGENTS.md, src/pfl/dashboard_app.py, src/pfl/dashboard_data.py, tests/test_dashboard.py e docs/prompts.md (considerando o trabalho já feito no dashboard e na Gold), e corrija o aspecto visual dos gráficos temporais de índice base 100 da **Pergunta 2** e da **Pergunta 3** (e de eventuais gráficos equivalentes no dashboard) sem alterar os dados reais nem inventar pontos:

1. **Padronização visual dos gráficos da Pergunta 2 e da Pergunta 3:**
   - **Escala do eixo Y (base 100):** não force o eixo Y a começar em 0 quando os valores estão concentrados em torno de 100; calcule um domínio/escala adequado com margem ao redor dos valores observados (mantendo a referência visual na base 100 visível e legível) sem distorcer os números.
   - **Eixo X diário e em português:** evite subdivisões de hora (`06 AM`, `12 PM`, `06 PM`) e formatação em inglês (`Fri 04`, `Sat 05`, `Dec 06`, `Mon 07`, `Tue 08`); exiba datas diárias limpas (ex.: `DD/MM` ou `YYYY-MM-DD`) e use rótulo `Data` em vez de `data`.
   - **Lacunas reais (como `05/12`):** respeite as datas sem coleta/preço sem ligar indevidamente pontos de forma enganosa nem inventar valores.
   - **Legenda, cores e marcadores:** use rótulos claros em português na legenda (ex.: `Cartas avulsas (Double Rare+)` e `Selados` na Pergunta 2; nomes legíveis da coleção / PTAX na Pergunta 3), adicione marcadores nos dias com medição e utilize cores contrastantes harmonizadas com o tema escuro do app.

2. **Testes e verificações:**
   - Atualize/adicione testes em tests/test_dashboard.py cobrindo os gráficos da Pergunta 2 e da Pergunta 3 (inclusive com lacunas de data e séries parciais/vazias).
   - Rode uv run pytest, uv run ruff check . e uv run ruff format --check ., registre a melhoria em docs/prompts.md e PARE ao final aguardando minha revisão antes de commitar ou avançar.

[E] Exemplos
- Gráficos da Pergunta 2 e da Pergunta 3 com eixo Y focado na variação em torno da base 100, datas diárias em português no eixo X (sem 06 AM / 12 PM / 06 PM), marcadores e legendas legíveis.
- pytest e ruff passando sem alterar raw/ nem fazer git push.

[A] Ajustes
- Nunca leia, abra ou exiba valores de .env ou credenciais/segredos em código, logs, testes, docs, prompts ou respostas.
- Nunca apague ou sobrescreva objetos em raw/ e não execute git push.
- Pare ao final e aguarde minha revisão antes de commitar ou avançar.

[T] Tipo de saída
Responda em português com:
1. Resumo das alterações visuais aplicadas aos gráficos da Pergunta 2 e da Pergunta 3.
2. Como o eixo Y, o eixo X diário e as lacunas de data (como `05/12`) foram configurados sem alterar os valores reais.
3. Resultado de uv run pytest, uv run ruff check . e uv run ruff format --check . e estado do git status.
4. Bloco de registro para docs/prompts.md.

[E] Extras
Pare ao final desta resposta e aguarde minha revisão antes de commitar ou avançar.
```

**O que mudou:**
- **Módulo novo `src/pfl/dashboard_graficos.py` (Altair):** os gráficos de Pergunta 2, Pergunta 3 e Carteiras saíram do `st.line_chart` e passaram a usar `st.altair_chart`. Os valores vêm prontos de `pfl.dashboard_data`, sem recálculo, arredondamento ou preenchimento.
- **Eixo X:** ordinal com rótulo `DD/MM` (`DD/MM/AA` se o período cruzar anos), título `Data`, na ordem cronológica de `dim_data`. Sem eixo temporal contínuo não há marcas de hora (`06 AM`, `12 PM`) nem nomes em inglês.
- **Eixo Y:** sem forçar o zero. O domínio vai do mínimo ao máximo observados, sempre incluindo a referência, com 15% de folga e no mínimo 1 ponto (R$ 10 nas carteiras), em inteiros e sem `nice`. A referência aparece como linha tracejada cinza com rótulo: "base 100" nas Perguntas 2 e 3 e "capital inicial R$ 1.000" nas Carteiras. Os rótulos do eixo usam ponto como separador de milhar.
- **Lacunas:**
  - a data sem medição continua no eixo com valor nulo, e a linha é interrompida ali (`invalid="break-paths-show-domains"`), sem ligar os vizinhos;
  - os marcadores só aparecem nos dias com medição (`isValid(datum.valor)`);
  - abaixo do gráfico, uma nota lista as datas sem medição de todas as séries, as lacunas de cada série e as séries sem pontos no período.
- **PTAX repetida (Pergunta 3):** a Pergunta 3 passa a expor o `ptax_anterior` que já existe na gold, sem mudar valores. Os dias com a PTAX do dia útil anterior ficam com **marcador vazado**, aviso no tooltip e menção na nota.
- **Legenda, cores e marcadores:**
  - Pergunta 2: "Selados" e "Cartas avulsas (Double Rare+)";
  - Pergunta 3: "Coleção PFL (ME02: Phantasmal Flames)" e "PTAX de venda (USD/BRL)";
  - Carteiras: "Selado", "Cesta de raras", "Própria", "Dólar (PTAX)" e "CDI";
  - cores: tons escuros da paleta categórica de referência, em ordem fixa (`#338ced`, `#e76624`, `#00a888`, `#d28e05`, `#e24d8b`). O validador de paleta passou em todos os checks em modo escuro;
  - cada série tem um formato de marcador próprio, então a identidade não depende só da cor;
  - o tooltip mostra data `DD/MM/AAAA`, série, valor em pt-BR e observação.
- **Dados reais da gold local** (só leitura):
  - Pergunta 2: eixo Y de 98 a 103 (observado 99,46 a 101,55); a linha é interrompida em 05/12;
  - Pergunta 3: eixo Y de 98 a 103; a coleção fica sem valor em 05/12; a PTAX de 05/12 e 06/12 é do dia útil anterior;
  - Carteiras: eixo Y de R$ 844 a R$ 1.036.

**Arquivos:**
- novo: `src/pfl/dashboard_graficos.py`;
- alterados: `src/pfl/dashboard_app.py`, `src/pfl/dashboard_data.py` (campo `ptax_anterior` na série da Pergunta 3), `tests/test_dashboard.py`, `docs/prompts.md`.

**Testes novos (`tests/test_dashboard.py`, +5):**
- Pergunta 2 com lacunas e uma série vazia:
  - eixos ordinal/`Data` sem `temporal` nem `timeUnit`;
  - domínio sem zero, linha interrompida, nulos preservados, marcadores só nos dias medidos;
  - cores e formatos.
- Pergunta 3 com série parcial e PTAX repetida (marcador vazado, tooltip em pt-BR, nota).
- Gráfico sem dados, série toda nula, domínio que inclui a base 100 e período que cruza anos.
- Carteiras: 5 séries e capital inicial no domínio.
- O app não usa mais `st.line_chart`.

**Verificação:** `uv run pytest` → 261 passaram, sem avisos (os avisos do Altair sumiram com a saída do `st.line_chart`). `uv run ruff check .` → sem erros. `uv run ruff format --check .` → 51 arquivos formatados.

**Pendência para revisão:** o gráfico não foi conferido no navegador. A especificação é validada contra o schema do Vega-Lite e o app roda no `AppTest`. Renderizar um PNG exigiria instalar o `vl-convert-python`, o que depende de autorização (AGENTS.md §2.2).

**Gate:** aguardando revisão da aluna antes do commit (sem `git push`).

---

## Etapa 6: enunciados das Perguntas 3 e 5 no dashboard

**Data:** 2026-12-12

**Prompt recebido (literal):**

```text
Leia AGENTS.md, src/pfl/dashboard_app.py, src/pfl/dashboard_data.py e tests/test_dashboard.py, e altere APENAS os enunciados das duas perguntas no dashboard e nos testes correspondentes (sem alterar regras de cálculo, dados, raw/ ou fazer git push):
- Troque o título/enunciado da Pergunta 3 para: "Qual coleção valorizou mais no período?"
- Troque o título/enunciado da Pergunta 5 para: "Quais cartas da turma deram mais retorno para o risco assumido?"

Ao final, rode uv run pytest, uv run ruff check . e uv run ruff format --check ., registre a alteração em docs/prompts.md e pare aguardando minha revisão antes de commitar ou avançar.
```

**O que mudou:**
- `src/pfl/dashboard_data.py` (`PERGUNTAS`): a Pergunta 3 passou de "Qual coleção da turma valorizou mais no período?" para **"Qual coleção valorizou mais no período?"**. O comentário registra a origem do novo texto.
- A Pergunta 5 **já tinha** o texto pedido ("Quais cartas da turma deram mais retorno para o risco assumido?"): nada mudou.
- `src/pfl/dashboard_app.py` não precisou mudar, porque os títulos das abas vêm de `PERGUNTAS`. Nenhuma regra de cálculo ou dado foi alterado.
- `tests/test_dashboard.py`:
  - `test_perguntas_sao_o_texto_literal_da_spec` continua exigindo o texto literal da spec para as Perguntas 1, 2, 4 e 5;
  - o novo `test_enunciados_das_perguntas_3_e_5` fixa os dois enunciados pedidos.

**Divergência em aberto:** `specs/spec.md` (RF-12, linha 230) ainda traz "Qual coleção da turma valorizou mais no período?". A spec não foi alterada porque o pedido restringiu a mudança ao dashboard e aos testes. Alinhar a spec depende de decisão da aluna.

**Verificação:** `uv run pytest` → 262 passaram. `uv run ruff check .` → sem erros. `uv run ruff format --check .` → 51 arquivos formatados.

**Gate:** aguardando revisão da aluna antes do commit (sem `git push`).

**Correção (mesma data), prompt recebido (literal):**

```text
a pergunta era para ficar Quais cartas deram mais retorno para o risco assumido?
```

- `PERGUNTAS[4]` passou a ser **"Quais cartas deram mais retorno para o risco assumido?"**, sem "da turma", e o comentário em `dashboard_data.py` foi atualizado.
- `tests/test_dashboard.py`: o teste da spec deixa de exigir o texto literal das Perguntas 3 e 5, e `test_enunciados_das_perguntas_3_e_5` fixa os dois novos enunciados.
- A divergência com `specs/spec.md` (RF-12) agora vale para as **Perguntas 3 e 5** (linhas 230 e 232). Alinhar a spec depende de decisão da aluna.
- **Verificação:** `uv run pytest` → 262 passaram. `uv run ruff check .` → sem erros. `uv run ruff format --check .` → 51 arquivos formatados.
- **Gate:** aguardando revisão da aluna antes do commit (sem `git push`).

---

## Etapa 6: spec alinhada aos novos enunciados das Perguntas 3 e 5

**Data:** 2026-12-12

**Prompt recebido (literal):**

```text
alinhe a spec com os nobvos anunciados e me diga o que ainda falta
```

**O que mudou:**
- `specs/spec.md` (RF-12):
  - a tabela das perguntas passou a ter "Qual coleção valorizou mais no período?" (3) e "Quais cartas deram mais retorno para o risco assumido?" (5);
  - uma nota abaixo da tabela registra os textos anteriores e que só o enunciado mudou: métricas e escopo seguem os da tabela.
- `tests/test_dashboard.py`: `test_perguntas_sao_o_texto_literal_da_spec` voltou a exigir o texto literal das 5 perguntas na spec.
- `src/pfl/dashboard_data.py`: o comentário de `PERGUNTAS` foi simplificado, já que a divergência com a spec acabou.

**Verificação:** `uv run pytest` → 262 passaram. `uv run ruff check .` → sem erros. `uv run ruff format --check .` → 51 arquivos formatados.

**Gate:** aguardando revisão da aluna antes do commit (sem `git push`).

---

## Etapa 6: resumo do Índice Base 100 na Pergunta 2

**Data:** 2026-12-12

**Prompt recebido (literal):**

```text
Leia AGENTS.md, src/pfl/dashboard_app.py, tests/test_dashboard.py e docs/prompts.md, e adicione na seção/aba da Pergunta 2 um bloco curto e claro explicando o "Índice Base 100" (Selados = média dos produtos selados vs. Cartas avulsas Double Rare+ = soma das cartas Double Rare em diante; 100 = ponto de partida em D0; >100 = ganho percentual acumulado desde D0; <100 = queda percentual acumulada desde D0; leitura no último dia DN sem preencher dias sem dado como 05/12 com valores inventados), sem alterar os dados reais, raw/ ou fazer git push.

Atualize/adicione teste em tests/test_dashboard.py cobrindo a presença do resumo do Índice Base 100 na Pergunta 2, rode uv run pytest, uv run ruff check . e uv run ruff format --check ., registre a alteração em docs/prompts.md e PARE ao final aguardando minha revisão antes de commitar ou avançar.
```

**O que mudou:**
- `src/pfl/dashboard_graficos.py`: a nova `resumo_indice_base100(rows)` monta um Markdown curto com:
  - o que é cada série: Selados é a média dos selados; Cartas avulsas (Double Rare+) é a soma das cartas Double Rare em diante;
  - 100 como ponto de partida em D0, com a data;
  - a leitura acima e abaixo de 100, com exemplos (103 = +3%, 97 = −3%);
  - as datas sem dado nas duas séries, que ficam em branco;
  - a leitura em DN: valor e variação desde D0.
- Se uma série não tem valor em DN, o texto diz "sem dado em DN, nenhum valor preenchido". Não busca o dia anterior nem preenche lacunas. Os valores vêm de `Painel.pergunta2` e não são recalculados.
- `src/pfl/dashboard_app.py`: a aba da Pergunta 2 mostra o resumo num bloco com borda logo abaixo do gráfico. A consulta da Pergunta 2 passa a rodar uma vez só, para o gráfico e o resumo.
- Com a gold local real, o resumo mostra D0 = 04/12, sem dado em 05/12, e em DN (08/12) Selados 101,18 (+1,18%) e Cartas avulsas (Double Rare+) 101,55 (+1,55%).

**Testes novos (`tests/test_dashboard.py`, +3, sem rede):**
- resumo com lacunas (05/12 e 06/12) e com a cesta de cartas sem valor em DN;
- queda abaixo de 100, série sem dado em DN (sem voltar ao valor de D0) e período vazio;
- no `AppTest`, o bloco aparece na aba da Pergunta 2 e em nenhuma outra.

**Verificação:** `uv run pytest` → 265 passaram. `uv run ruff check .` → sem erros. `uv run ruff format --check .` → 51 arquivos formatados.

**Gate:** aguardando revisão da aluna antes do commit (sem `git push`).

---

## Etapa 6: blocos "Como ler" nas Perguntas 1, 3, 4, 5 e nas Carteiras

**Data:** 2026-12-12

**Prompt recebido (literal):**

```text
Leia AGENTS.md, src/pfl/dashboard_graficos.py, src/pfl/dashboard_app.py, tests/test_dashboard.py e docs/prompts.md (considerando o bloco "Como ler o Índice Base 100" já implementado na Pergunta 2), e adicione um bloco explicativo com borda no mesmo estilo em cada uma das demais seções (Perguntas 1, 3, 4 e 5) e na aba/seção da Carteira, sem alterar cálculos, dados reais, raw/ ou fazer git push:

1. **Padrão visual e de conteúdo (seguindo o estilo do bloco da Pergunta 2):**
   - Posicione cada bloco de forma clara e coerente na respectiva seção/aba (Pergunta 1, Pergunta 3, Pergunta 4, Pergunta 5 e Carteira), mantendo o bloco da Pergunta 2 intacto ou harmonizado ao mesmo estilo.
   - Gere o texto a partir dos dados já carregados/exibidos naquela visão (sem recalcular métricas nem inventar valores), incluindo:
     * O que a visão mede e quais filtros/regras se aplicam ali (ex.: recorte em USD quando aplicável, conversão em BRL/PTAX, ausência de interpolação em lacunas de data, ou regras da carteira como unidades inteiras, taxa de venda padrão de 15% vs. sensibilidade 0% e caixa em CDI, conforme o que constar nos dados/estado da visão).
     * Leitura objetiva do último dia / estado atual da visão, indicando explicitamente quando não houver dado disponível naquele recorte/dia (sem preencher com valor inventado).

2. **Testes, qualidade e registro:**
   - Atualize/adicione testes em tests/test_dashboard.py (sem rede) cobrindo a presença e o comportamento dos blocos explicativos nas Perguntas 1, 3, 4, 5 e na Carteira (inclusive com dados parciais/vazios ou ausentes).
   - Rode uv run pytest, uv run ruff check . e uv run ruff format --check ., registre a alteração em docs/prompts.md e PARE ao final aguardando minha revisão antes de commitar ou avançar.
   - Nunca leia ou exponha valores de .env ou segredos, nunca altere raw/ e não faça git push.
```

**O que mudou:**
- **`src/pfl/dashboard_resumos.py` (novo):** `resumo_pergunta1`, `resumo_pergunta3`, `resumo_pergunta4`, `resumo_pergunta5` e `resumo_carteiras` montam blocos Markdown no estilo do bloco da Pergunta 2: título "Como ler…", o que a visão mede, recorte e regras, e a leitura do último dia ou do estado atual.
  - O texto usa só o que a visão já carregou: nenhuma métrica é recalculada.
  - Falta de dado vira frase explícita ("sem dado em DN, nenhum valor preenchido"), nunca um valor.
  - Texto vindo da gold (nomes, regras, detalhes) passa por `escapar_markdown`, e o `$` das moedas é escapado.
- **Conteúdo por aba:**
  - **Pergunta 1** (topo da aba, antes das galerias): variação D0→DN por carta/acabamento; recorte acima de US$ 1 em D0 (sempre em US$); conversão pela PTAX de venda do dia em BRL ou USD direto; só cartas com preço em D0 e DN; maior alta e maior baixa.
  - **Pergunta 3** (abaixo do gráfico): valor da coleção e PTAX em base 100; coleções carregadas (só a PFL); dias sem dado em branco; leitura em DN por série, com o aviso de PTAX do dia útil anterior quando for o caso.
  - **Pergunta 4** (abaixo do gráfico de barras): participação por raridade no último dia com preço; cartas sem preço em DN fora da conta (não como zero); valor total, raridade com mais valor e cartas para somar 80%.
  - **Pergunta 5** (abaixo do gráfico de dispersão): definição de retorno acumulado e de volatilidade; recorte acima de US$ 5 em D0; dias sem preço pulados, não preenchidos; maior retorno e quantas cartas estão sem volatilidade.
  - **Carteiras** (abaixo do gráfico):
    - R$ 1.000 em D0 e o cenário exibido: taxa de 15% oficial ou sensibilidade 0%, conforme o seletor;
    - a taxa só incide sobre cartas e selados (spec RF-17), compras em unidades inteiras e caixa rendendo CDI;
    - a regra, o ADR, o caixa inicial e o detalhe de cada carteira, citados da `dim_carteira`;
    - leitura em DN com valor, retorno e os avisos de carry-forward, PTAX anterior e CDI pendente quando marcados.
- **`src/pfl/dashboard_data.py`:** a nova consulta de leitura `Painel.regras_carteiras()` lê a `dim_carteira`, e `Painel.carteiras()` passou a trazer também `ptax_anterior` e `cdi_pendente`, que já existem na gold. Nenhum cálculo mudou.
- **`src/pfl/dashboard_app.py`:** o helper `como_ler()` desenha o bloco com borda e agora vale para as 6 abas. O bloco da Pergunta 2 ficou com o mesmo texto e a mesma posição.
- **Com a gold local real (BRL, cenário de 15%):**
  - Pergunta 1: maior alta Ignition Energy +14,69%; maior baixa Togedemaru −17,74%;
  - Pergunta 4: R$ 5.201,00 em 214 cartas, Special Illustration Rare com 64,61%, 3 de 214 cartas somam 80%;
  - Pergunta 5: maior retorno Dawn +9,23% (volatilidade 2,98%);
  - Carteiras em 08/12: Selado R$ 895,72; Cesta de raras R$ 919,62; Própria R$ 906,24; Dólar R$ 1.013,81; CDI R$ 1.001,02.

**Testes novos (`tests/test_dashboard.py`, +6, sem rede):**
- um por bloco, com a gold sintética e com casos parciais e vazios montados à mão: carta sem variação, série sem valor em DN, PTAX repetida, nenhuma carta no recorte, cenário sem dados, carteira sem linha em DN e escape de Markdown e `$`;
- no `AppTest`, cada uma das 6 abas tem exatamente um bloco "Como ler" com o título certo, e o bloco das carteiras muda quando o seletor vai de 0,15 para 0,0.

**Verificação:** `uv run pytest` → 271 passaram. `uv run ruff check .` → sem erros. `uv run ruff format --check .` → 52 arquivos formatados.

**Gate:** aguardando revisão da aluna antes do commit (sem `git push`).

---

## Etapa 6: correção do erro `'Painel' object has no attribute 'regras_carteiras'`

**Data:** 2026-12-12

**Prompt recebido (literal):**

```text
esse erro apareceu após a aplicação do topico de explicação em todas as páginas, quero que corrija,

AttributeError: 'Painel' object has no attribute 'regras_carteiras'
Traceback:
File "C:\Users\mirel\Downloads\ProjPokemon\mba-data-collection-storage-pfl-24448\src\pfl\dashboard_app.py", line 195, in <module>
    main()
    ~~~~^^
File "C:\Users\mirel\Downloads\ProjPokemon\mba-data-collection-storage-pfl-24448\src\pfl\dashboard_app.py", line 192, in main
    como_ler(resumo_carteiras(carteiras, p.regras_carteiras(), Decimal(taxa)))
                                         ^^^^^^^^^^^^^^^^^^
```

**Causa:** o método existia no código. O app guarda o `Painel` com `@st.cache_resource`, e a chave era só o diretório da gold. Com o Streamlit aberto durante a mudança, o script foi reexecutado, mas o cache devolveu o objeto criado pela versão anterior da classe, que não tinha `regras_carteiras`. Os testes não pegaram o caso porque cada `AppTest` sobe um app novo, sem cache.

**Correção (`src/pfl/dashboard_app.py`):** `painel(gold_dir, versao_painel)` recebe `id(Painel)` como parte da chave do cache. Quando o módulo `pfl.dashboard_data` é recarregado, a classe nova tem outro id e o cache cria um painel novo. Nenhum dado ou cálculo mudou.

**Teste de regressão (`tests/test_dashboard.py`, +1, sem rede):** `test_cache_do_painel_muda_com_a_versao_da_classe` abre o app, recarrega `pfl.dashboard_data`, tira `regras_carteiras` da classe antiga e roda de novo na mesma sessão. Prova negativa: com uma cópia do app sem a correção (temporária, fora do repositório), o mesmo roteiro reproduz exatamente o `AttributeError`; com a correção, passa.

**Verificação:** `uv run pytest` → 272 passaram. `uv run ruff check .` → sem erros. `uv run ruff format --check .` → 52 arquivos formatados.

**Para a aluna:** no Streamlit já aberto, a correção vale depois de recarregar a página. Se o erro persistir na sessão antiga, basta reiniciar o `streamlit run`, ou usar o menu ⋮ → "Clear cache" e depois "Rerun".

**Gate:** aguardando revisão da aluna antes do commit (sem `git push`).

---

## Etapa 6: ajustes menores e plano de commits do trabalho pendente

**Data:** 2026-12-12

**Prompts recebidos (literais):**

```text
agora eu quero saber o que ainda falta, sabendo que eu queroq ue a ultima colecção de dados que acontecerá hoje 18h seja incluida na entrega final
```

```text
Sim, prepare os commits do trabalho pendente um por bloco no formato `tipo(T-xx): descrição [RF-yy]` (sem `git push`, mantendo `.env` e `.pfl/` fora do stage e sem alterar `raw/`).

Inclua também os ajustes menores apontados (`specs/tasks.md` na T-34/T-36 e `Pillow` em `pyproject.toml` se utilizado), e pare após apresentar a lista proposta de commits/ações para minha aprovação antes de executar os commits e a publicação remota autorizada (`rebuild-silver` / `gold_turma`).
```

**Diagnóstico da coleta (só leitura, 17:31):**
- A tarefa `PFL-24448-coleta-diaria` estava pronta para 12/12 às 18:00.
- A execução de 11/12 às 18h não ocorreu. Ela rodou às 00:19 de 12/12 e gravou `dt=2026-12-12` (4 objetos `created`).
- Como a chave do `raw/` é fixa por data e o `raw/` é só de acréscimo, a execução das 18h de 12/12 deve terminar com o código 3 ("já coletado").
- Decisão da aluna: o dia 12/12 da entrega é a coleta das 00:19, e **11/12 fica como lacuna real documentada** (sem coleta).
- Estado local: silver e gold cobrem 04/12 a 08/12. O `raw/` tem ainda 09, 10 e 12/12, que entram com `rebuild-silver` e `build-gold`.

**Ajustes menores:**
- `specs/tasks.md`:
  - linhas da T-34, T-35 e T-36 atualizadas. A nota "Streamlit aguarda autorização de instalação" saiu, e entraram o estado real e o que falta do gate manual;
  - o detalhamento da T-34 a T-36 passou de ⬜ para 🔄;
  - a regra da T-36 registra os enunciados 3 e 5 redefinidos pela aluna.
- `pyproject.toml`: `pillow>=13.0.0` declarado com `uv add`, autorizado neste prompt. A versão continua 13.0.0, só o `pfl` foi reinstalado, e o `uv.lock` foi atualizado.
- `README.md`: o comentário do comando do dashboard não diz mais "requer o Streamlit instalado".

**Verificação:**
- `uv run pytest` → 272 passaram. `uv run ruff check .` → sem erros. `uv run ruff format --check .` → 52 arquivos formatados.
- `git check-ignore -v` confirma `.env` e `.pfl/` ignorados, e `.env` não está versionado.

**Gate:** plano de commits apresentado. Aguardando aprovação da aluna antes de qualquer commit, `rebuild-silver` remoto ou publicação de `gold_turma` (sem `git push`).

---

## Etapa 6: commits aprovados, publicador `gold_turma` (E1) e reprocessamento após a coleta das 18h

**Data:** 2026-12-12

**Prompt recebido (literal):**

```text
Aprovo os 5 commits e a publicação pela E1 recomendada
```

**Commits** (sem `git push`; antes de cada um, o `pytest` rodou sobre o conteúdo exato do stage):

| Commit | Mensagem | `pytest` |
|---|---|---|
| `178e7a8` | `feat(T-38)` contrato `gold_turma` local | 238 |
| `857d4f1` | `docs(T-36)` enunciados 3 e 5 na spec | 238 |
| `9f01868` | `feat(T-34)` pokébolas | 238 |
| `cf8090d` | `feat(T-34)` dashboard | 272 |
| `13fc59b` | `docs(T-34)` tasks, README e prompts | 272 |
| `5a2fb9e` | `feat(T-38)` `publish-gold-turma` com PUT condicional | 278 |

**Publicador (E1):** o subcomando `publish-gold-turma` (`src/pfl/gold_turma.py`):
- revalida o arquivo oficial exportado contra o contrato antes de qualquer rede;
- grava só `gold_turma/carteira/group_id=24448/carteira.parquet`: `If-None-Match: *` para criar, `unchanged` pelo sha256, `If-Match` no ETag para substituir;
- nunca apaga e nunca toca `raw/` nem a sensibilidade 0,0;
- tem 6 testes novos com `moto`.

**Execução real:**
1. **Coleta das 18:00:** `daily` com código 3, os 4 objetos de `dt=2026-12-12` como `already_exists` e nada regravado (manifesto `2026-12-12_20261212T210002Z-c630654b`).
2. **`rebuild-silver --read-remote --allow-remote-write`:**
   - build `083a7d0d31eb6fca`, 28 objetos brutos, `preco_diario` com 7 partições;
   - lacunas: `ausencia_coleta` 2, `preco_referencia_nulo` 7, `produto_sem_preco` 7, `sem_publicacao` 5;
   - RustFS: 3 criados, 7 inalterados, 4 substituídos com `If-Match`.
3. **`build-gold`:** D0 = 04/12, DN = **11/12**; `dim_data` com 8 datas e `fato_carteira_diaria` com 80 linhas. Valores em DN:

   | Carteira | Taxa 0,15 | Taxa 0 |
   |---|---|---|
   | selado | R$ 888,71 | R$ 1.018,83 |
   | cesta_raras | R$ 920,78 | R$ 1.002,58 |
   | propria | R$ 887,49 | R$ 972,68 |
   | dolar | R$ 1.008,20 | R$ 1.008,20 |
   | cdi | R$ 1.002,54 | R$ 1.002,54 |

4. **`export-gold-turma`:** contrato válido, 40 linhas.
5. **`publish-gold-turma --allow-remote-write`:** `gold_turma/carteira/group_id=24448/carteira.parquet` **created** (sha256 `12dd46e2cb59…`).

**Correção do registro anterior (data do último preço):**
- Na etapa "ajustes menores e plano de commits", registrei que 12/12 seria a coleta das 00:19 e que 11/12 ficaria como lacuna. **Estava errado.**
- A silver data o preço pela regra `build_tcgcsv_20h_utc`: a coleta de 03:19 UTC de 12/12 (`dt=2026-12-12`) traz a publicação do TCGCSV de **11/12**, e por isso entra como `data_referencia = 2026-12-11`.
- Assim, **11/12 tem preço**. O preço de **12/12** (publicação das 20h UTC) **não está no `raw/`**: a coleta das 18h foi barrada pela idempotência da chave `dt=2026-12-12`.
- A entrega cobre preços de **04/12 a 11/12, com lacuna em 05/12** (`ausencia_coleta`). A PTAX de 05 e 06/12 é a do dia útil anterior, e o CDI de 11/12 ainda não estava publicado na última coleta (`sem_publicacao`).
- Gravar agora uma coleta com `--date 2026-12-13` traria o preço de 12/12, mas rotularia no `raw/` uma coleta de 12/12 como 13/12. **Não foi feito.**

**Dashboard com a gold nova (BRL):**
- cabeçalho com DN 11/12, sem preço em 05/12 e com PTAX anterior;
- Pergunta 1: maior alta Mega Charizard X ex 013/094 +17,64%; maior baixa Ignition Energy −20,24%;
- Pergunta 2 em DN: selados 100,00 (0,00%) e cartas Double Rare+ 99,90 (−0,10%);
- Pergunta 4: R$ 5.122,54, Special Illustration Rare com 63,80%, 3 de 214 cartas somam 80%;
- Pergunta 5: maior retorno Rotom ex 126/094 +5,96% (volatilidade 2,62%).

**Defeito encontrado e corrigido:** a Pergunta 2 mostrava "−0,00%" para um índice logo abaixo de 100.
- `formatar_pct` e a variação do índice agora mostram "0,00%" quando o valor arredonda para zero.
- O novo `formatar_pct_sem_sinal` substitui os três `formatar_pct(...)[1:]`, que cortariam um dígito em "0,00%".
- Teste novo: `test_percentual_que_arredonda_para_zero_nao_mostra_menos_zero`.

**Docs:** `specs/tasks.md` com a T-38 ✅ (publicada) e o README com o comando `publish-gold-turma`.

**Verificação:** `uv run pytest` → 279 passaram. `uv run ruff check .` → sem erros. `uv run ruff format --check .` → 52 arquivos formatados.

**Gate:** aguardando aprovação da aluna para o commit desta etapa (sem `git push`).


---

## Etapa 6: commits 7 e 8 e auditoria de segredos (T-39)

**Data:** 2026-12-12

**Prompt recebido (literal):**

> aprovo os commits e fix

**Commits:** `48a880f` fix(T-34): evita -0,00% nos percentuais do dashboard [RF-12]; `69d1b3e` data(T-22): registra reprocessamento ate 11/12 e publicacao da gold_turma [RF-07] [RF-18]. O snapshot do índice do primeiro commit passou nos 279 testes. Sem `git push`.

**Auditoria T-39 (somente leitura, sem abrir o `.env`):**

- `git check-ignore -v .env` → `.gitignore:2`; `.pfl/` → `.gitignore:30`.
- `git log --all --oneline -- .env` → vazio.
- `.env.example` → `RUSTFS_ACCESS_KEY` e `RUSTFS_SECRET_KEY` vazias; os demais campos preenchidos são configuração não sensível.
- Busca de padrões (chave AWS, chave privada, senha literal) no conteúdo rastreado e no histórico → nenhum segredo; o único achado é `src/pfl/storage.py:37`, que lê a chave das configurações (`get_secret_value()`), sem valor literal.
- Log de `uv run pytest -q -rA` (279 passaram) → os nomes `RUSTFS_*_KEY` aparecem só como parâmetros de teste, sem valores.

**Arquivos alterados:** `specs/tasks.md` (T-39 🔄) e `docs/prompts.md`.

**Prompt seguinte (literal):**

> aprovo tudo

- gitleaks 8.30.1 instalado via `winget install --id Gitleaks.Gitleaks`.
- `gitleaks git . --redact` (só o histórico do Git, sem ler o `.env` da árvore de trabalho) → **0 achados em 31 commits**.

**Gate:** T-39 aprovada (4 de 4 verificações). Reexecutar no commit final da T-42.


---

## Etapa 6: reprodutibilidade (T-40) e Etapa 7 mínima (T-41)

**Data:** 2026-12-12

**Prompt recebido (literal):**

> sim

(Resposta à proposta: "Posso seguir com a T-40 (revisão do README e teste num clone limpo numa pasta temporária) e a T-41 mínima (registro das lacunas), e parar antes do commit e do push?")

**T-40:** clone do commit `0943fe5` numa pasta temporária fora do repositório; `uv sync --frozen`; `uv run pytest` → 279 passaram; `ruff check` e `ruff format --check` ok. Sem `.env`, `collect` e `rebuild-silver` saem com código 2 e listam só nomes de variáveis. Com o código do clone e o `.env` da aluna (encontrado pelo programa na pasta do projeto, sem ser aberto), `rebuild-silver --read-remote --out-dir <temp>` (só leitura) → build `083a7d0d31eb6fca`, 28 objetos, produto 159, preco_diario 1694, cambio 10, cdi 9, lacunas 21; `build-gold` → D0 04/12, DN 11/12, carteiras iguais às publicadas; `export-gold-turma` → `carteira.parquet` com sha256 `12dd46e2cb59640a…`, idêntico ao publicado. Nada foi gravado no RustFS.

**T-41 mínima:** ADR-001 a ADR-007 transcritos das decisões do plano (§3), com o estado na entrega; o ADR-003 registra que a gold completa ficou só local. ATAM e matriz final RF/RNF → tarefa → teste ficam como LACUNA.

**Arquivos:** `README.md` (comando `rebuild-silver` corrigido com `--read-remote`; seções "Reprodução do zero" e "Período coberto e lacunas da entrega"; link para os ADRs), `docs/adr/ADR-001` a `ADR-007`, `specs/tasks.md` (T-37 ❌, T-38 ✅ no detalhe, T-40 ✅, T-41 🔄) e `docs/prompts.md`.

**Gate:** T-40 aprovada pelos critérios objetivos; T-41 parcial. Aguardando aprovação da aluna para o commit (sem `git push`).


---

## Etapa 6: entrega final (T-42), commit e push

**Data:** 2026-12-12

**Prompts recebidos (literais):**

> aprovo commit e push

> faça isso

(O segundo pede o registro do push neste histórico.)

**Execução:**

- Commit `e77d42a` docs(T-40) com README, tasks, prompts e ADR-001 a ADR-007.
- Varredura final `gitleaks git . --redact` → 0 achados em 33 commits; `.env` e `.pfl/` fora do índice (T-39 reexecutada no commit final).
- `git push origin main` → `9b87abb..e77d42a`, 29 commits; sem force push; `raw/` intocado.
- Este registro vai num commit `docs(T-42)` e num segundo push, autorizados pela aluna.

**Arquivos:** `specs/tasks.md` (T-42 🔄) e `docs/prompts.md`.

**Gate:** pendente com a aluna: tornar o repositório público (a CLI `gh` não está instalada, então a visibilidade não foi verificada pelo agente) e enviar o formulário até 12/12/2026, 23h59.
