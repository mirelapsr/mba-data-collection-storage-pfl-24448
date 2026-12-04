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
