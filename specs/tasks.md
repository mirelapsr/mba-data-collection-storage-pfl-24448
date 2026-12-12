# Plano de tarefas: projeto PFL 24448

> Coleção: **ME02: Phantasmal Flames**. `groupId = 24448`. Sigla **PFL**.
> Etapa 5 do SDD. Fontes: [AGENTS.md](../AGENTS.md), [00_persona.md](../docs/00_persona.md), [01_objetivos_negocio.md](../docs/01_objetivos_negocio.md), [spec.md](spec.md) e [plan.md](plan.md).
> Convenções do texto: **[F]** marca fato, **[D]** marca decisão consolidada na T-06 (spec.md §4.2), **[H]** marca `hipótese, validação pendente` e **[L]** marca `LACUNA`. Os IDs RF, RNF, CA, E, RT, L e H seguem os da spec e do plano.

---

## 0. Regras de execução das tarefas

1. **Numeração:** T-00 a T-04 já foram usados nos commits das etapas SDD de documentação, e T-05 é este arquivo. As tarefas de implementação começam em **T-06** e continuam a sequência, para que a convenção `tipo(T-xx)` do AGENTS.md §5 nunca aponte para duas coisas diferentes.
2. **Uma tarefa, um commit:** cada tarefa vira **um commit** depois de aprovada pela aluna (AGENTS.md §5), e ganha um registro em `docs/prompts.md` quando foi feita com um prompt.
3. **Gate:** a tarefa só é marcada como concluída quando a **verificação** passa e a aluna aprova. Se a verificação falha, a tarefa continua em andamento.
4. **Status possíveis:**
   - ✅ concluída;
   - 🔄 em revisão;
   - ⬜ pendente;
   - ⛔ bloqueada (por lacuna, ADR ou autorização);
   - ⚠️ parcial (pode começar, mas uma parte depende de lacuna).
5. **Ações que exigem autorização explícita da aluna** (AGENTS.md §2.2): rede às fontes, escrita no RustFS, instalação de dependências e commits. Essas tarefas estão marcadas com 🔐.
6. **Nomes de arquivos, comandos e testes** citados nas verificações são **propostas** do plano (E11). Eles podem ser ajustados na implementação sem mudar o critério.
7. **Nenhum segredo** aparece em tarefas, testes, fixtures ou logs. As fixtures nunca contêm credenciais.

---

## 1. Visão geral (ordem de execução)

| T | Título | Atende | Depende de | Status |
|---|---|---|---|---|
| T-00 | Governança (AGENTS.md, CLAUDE.md) | AGENTS.md | — | ✅ |
| T-01 | Personas | OBJ (todos) | T-00 | ✅ |
| T-02 | Objetivos de negócio | OBJ-01 a OBJ-08 | T-01 | ✅ |
| T-03 | Especificação | RF, RNF | T-02 | ✅ |
| T-04 | Plano de arquitetura | E01 a E22 | T-03 | ✅ |
| T-05 | Plano de tarefas (este arquivo) | todas | T-04 | ✅ |
| **Bloco A: mentoria e fundação** | | | | |
| T-06 | Levar a pauta e registrar as respostas da mentoria | RNF-15 | T-05 | ✅ decisões consolidadas em 05/12 (ata dispensada) |
| T-07 | Atualizar spec e plano com as respostas da mentoria | RF-01 a RF-19 | T-06 | ✅ |
| T-08 | Esqueleto do projeto (uv, pacote, ruff, pytest) 🔐 | RNF-12, RNF-14 | T-05 | ✅ |
| T-09 | Configuração segura com pydantic-settings | RNF-06, RNF-07 | T-08 | ✅ |
| **Bloco B: proteção de `raw/` e coleta** | | | | |
| T-10 | Gravador idempotente em `raw/` (PUT se ausente) | RF-04, RNF-01, RNF-03 | T-09 | ✅ |
| T-11 | Layout de chaves e metadados de coleta | RF-05, RNF-11 | T-10 | ✅ (padrões alinhados na T-07: L13, L22, L23) |
| T-12 | Inspeção das fontes e fixtures reais 🔐 | RF-01 a RF-03 (L3) | T-08 | ✅ (docs/fontes.md e fixtures reais) |
| T-13 | Coletor TCGCSV (`group_id=24448`) | RF-01, RNF-13 | T-11, T-12 | ✅ revalidada com fixtures reais |
| T-14 | Coletor PTAX (com janela de datas) | RF-02 | T-11, T-12 | ✅ revalidada com fixtures reais (L17 na silver) |
| T-15 | Coletor CDI (SGS 12) | RF-03 | T-11, T-12 | ✅ revalidada com fixtures reais (L18 na silver) |
| T-16 | CLI `collect` e idempotência ponta a ponta | RF-04, RF-05, RNF-01 | T-13 a T-15 | ✅ |
| T-17 | Verificação de compatibilidade com o RustFS da turma 🔐 | RF-04 (H22) | T-16 | ✅ (2026-12-05: PUT condicional suportado, modo `conditional`) |
| T-18 | Agendador diário e primeira coleta real 🔐 | RF-01 a RF-03, RNF-02 | T-17 | ✅ (tarefa `Ready`; coletas de 06, 07 e 08/12 com saída 0) |
| **Bloco C: `silver/`** | | | | |
| T-19 | Modelos Pydantic da silver | RF-06 | T-12 | ✅ |
| T-20 | Construtor silver, rejeições e linhagem | RF-06, RNF-11 | T-19, T-11 | ✅ |
| T-21 | Registro de lacunas | RF-19 | T-20 | ✅ |
| T-22 | `rebuild-silver`: comando único, atômico e determinístico | RF-07, RNF-04, RNF-05 | T-20, T-21 | ✅ (padrão da turma adotado e publicado em 2026-12-08; gate aprovado) |
| **Bloco D: `gold/`** | | | | |
| T-23 | Dimensões e fatos base em esquema estrela (DuckDB) | RF-08 | T-22 | ✅ gate aprovado em 2026-12-12 (esquema estrela em Parquet; DuckDB sem órfãos) |
| T-24 | Conversão USD→BRL pela PTAX | RF-09 | T-23 | ✅ gate aprovado em 2026-12-12 (CA-09.1 a 09.3; `sem_ptax` marca o BRL nulo) |
| T-25 | Decomposição em efeitos carta, câmbio e cruzado | RF-10 | T-24 | ✅ gate aprovado em 2026-12-12 (CA-10.1 e 10.2) |
| T-26 | Filtros de US$ 1 e US$ 5 e exclusão de Code Card | RF-11 | T-23 | ✅ gate aprovado em 2026-12-12 (CA-11.1 e 11.2) |
| **Bloco E: carteiras de R$ 1.000** | | | | |
| T-27 | Motor de simulação, caixa rendendo CDI e carteiras `cdi` e `dolar` | RF-15 | T-24 | ✅ gate aprovado em 2026-12-12 (simulação dentro de `build-gold`) |
| T-28 | Taxa de venda: parâmetro e cenários com e sem taxa | RF-17 | T-27 | ✅ gate aprovado em 2026-12-12 (CA-17.1 e 17.2 via `SALE_FEE_RATE`) |
| T-29 | Carteira `selado` (booster box inteira e fallback por ADR-008) | RF-15 | T-27, T-28 | ✅ (ADR-008 aprovado; fallback para a Elite Trainer Box 654136 em D0) |
| T-30 | Carteira `cesta_raras` | RF-15 | T-27, T-28 | ✅ gate aprovado em 2026-12-12 (ADR-010) |
| T-31 | Bloqueio da `propria` sem ADR | RF-16 (CA-16.1) | T-27 | ✅ gate aprovado em 2026-12-12 (CA-16.1) |
| T-32 | ADR-009 da carteira `propria` (escrito e aprovado pela aluna) | RF-16, OBJ-03 | T-31 | ✅ (regra da aluna em 2026-12-08) |
| T-33 | Implementação da carteira `propria` | RF-15, RF-16 (CA-16.2) | T-32 | ✅ (CA-16.2: commit do ADR antes do código) |
| **Bloco F: dashboard** | | | | |
| T-34 | Base do dashboard: moeda BRL/USD, período e lacunas | RF-12, RF-14, RNF-08, RNF-09 | T-24, T-21 | 🔄 implementada em 2026-12-12 (Streamlit no `pyproject.toml`); gate manual pendente: checklist por visão e tempo de abertura (H20) |
| T-35 | Imagem e link do TCGplayer | RF-13 | T-34 | 🔄 galeria com foto, fallback e link em 2026-12-12; gate manual pendente: 3 produtos reais |
| T-36 | As 5 perguntas | RF-12, RF-11 | T-34, T-26, T-27 | 🔄 5 visões com blocos "Como ler" em 2026-12-12 (enunciados 3 e 5 redefinidos pela aluna); perguntas 3 a 5 só com a PFL até a T-37 |
| T-37 | Visões entre coleções (Silvers dos colegas) | RF-12, R7 | T-34 | ❌ não implementada até a entrega (LACUNA registrada no README) |
| **Bloco G: turma, auditorias e entrega** | | | | |
| T-38 | Publicador `gold_turma/carteira/` 🔐 | RF-18 | T-27 a T-29 | ✅ `publish-gold-turma` publicado no RustFS em 2026-12-12 (40 linhas, D0 04/12, DN 11/12), autorizado pela aluna |
| T-39 | Auditoria de segredos | RNF-06, RNF-07 | T-08 | ✅ (recorrente; reexecutar no commit final) |
| T-40 | Auditoria de reprodutibilidade (clone limpo e README) | RNF-04, RNF-14 | T-22, T-34 | ✅ clone limpo em 2026-12-12 |
| T-41 | Etapa 7: ATAM, ADRs e matriz de rastreabilidade | RNF-16, OBJ-07 | T-38 a T-40 | 🔄 ADR-001 a 010 ✅; ATAM e matriz final: LACUNA |
| T-42 | Entrega final (repositório público e formulário) 🔐 | RNF-15, OBJ-08 | T-41 | 🔄 push feito em 2026-12-12; falta tornar público e enviar o formulário (aluna) |

---

## 2. Detalhamento das tarefas

### Bloco A: mentoria e fundação

#### T-06: Levar a pauta e registrar as respostas da mentoria
- **Entregável:** as decisões de **05/12/2026** registradas em `docs/prompts.md`, item por item da pauta da Etapa 3 e de L21 a L23 e H22. **Ata separada dispensada:** as decisões foram consolidadas a partir das diretrizes da disciplina e das evidências verificadas, e o rascunho `docs/02_mentoria_2026-12-05.md` (nunca versionado) foi removido.
- **Atende:** RNF-15; OBJ-08.
- **Verificação:** cada item da pauta tem uma das três situações: **respondido** (com a resposta e a origem), **adiado** (com o motivo) ou **continua lacuna**. Nenhum item fica sem situação.
- **Depende de:** T-05. **Status:** ✅ concluída em 2026-12-05 (gate aprovado pela aluna). Todos os itens têm situação: respondidos por decisão ou por fato (spec.md §4.2 e §4.3), com o ADR-009 aberto por decisão e o ADR-008 necessário pelos dados (spec.md §4.4).

#### T-07: Atualizar spec e plano com as respostas da mentoria
- **Entregável:** uma revisão de `specs/spec.md` e `specs/plan.md` que transforma as lacunas e hipóteses respondidas em fatos com origem, e atualiza os status deste arquivo.
- **Atende:** RF-01 a RF-19 (as lacunas afetadas).
- **Verificação:** um `git diff` mostra cada L ou H respondido movido para Fatos ou Decisões com a origem "T-06, 05/12/2026" (spec.md §4.2 e §4.3). As tarefas ⛔ e ⚠️ afetadas mudam de status.
- **Depende de:** T-06. **Status:** ✅ concluída em 2026-12-05 (gate aprovado pela aluna, com as confirmações da spec.md §4.2). `specs/spec.md` (§0, RF-01 a RF-19, RNF-02, RNF-13, RNF-15 e §4) e `specs/plan.md` (E06, E10, E13, E18, E20 a E22, §4, §5 e §6) revisados em 2026-12-05.

#### T-08: Esqueleto do projeto 🔐
- **Entregável:**
  - `pyproject.toml` (uv) com o pacote `src/pfl/`;
  - ruff e pytest configurados;
  - um teste de fumaça;
  - o README com a seção de instalação.
- **Atende:** RNF-12, RNF-14; E01, E15 e E17.
- **Verificação:**
  - `uv run pytest` passa (o teste de fumaça);
  - `uv run ruff check .` e `uv run ruff format --check .` saem com código 0;
  - `git check-ignore -v .env` continua resolvendo.
- **Depende de:** T-05. **Status:** ✅ concluída em 2026-12-04. Instalação das ferramentas de dev autorizada pela aluna em 2026-12-04.

#### T-09: Configuração segura com pydantic-settings
- **Entregável:** um módulo de configuração que lê `RUSTFS_*`, `TCG_*`, `TCGCSV_USER_AGENT` e `SALE_FEE_RATE` do ambiente, com as credenciais como `SecretStr`.
- **Atende:** RNF-06, RNF-07; E12; R1.
- **Verificação:** pytest com variáveis **fictícias** injetadas (monkeypatch):
  1. Se falta uma variável obrigatória, o erro é claro e não mostra valores.
  2. `repr` e `str` da configuração não contêm o valor da chave.
  3. `SALE_FEE_RATE` é lido como decimal.
- **Depende de:** T-08. **Status:** ✅ concluída em 2026-12-04. Instalação do pydantic-settings autorizada pela aluna em 2026-12-04.

### Bloco B: proteção de `raw/` e coleta

#### T-10: Gravador idempotente em `raw/`
- **Entregável:** uma função de gravação "se ausente". Usa o PUT condicional `If-None-Match: *` e recai para HEAD+PUT quando ele não é suportado. Nunca usa DELETE nem sobrescreve, e rejeita qualquer chave fora de `tcg/raw/`.
- **Atende:** RF-04, RNF-01, RNF-03. **ADR:** ADR-001 (idempotência), a registrar na T-41.
- **Verificação:** pytest com moto (S3 simulado):
  1. Duas gravações na mesma chave: a segunda retorna "já existe", e o ETag e o conteúdo do original ficam iguais (CA-04.1).
  2. Falha simulada no meio da operação não deixa objeto (RNF-03).
  3. Chave fora de `tcg/raw/` é recusada.
  4. Nenhum caminho de código chama `delete_object`, conferido por teste com um spy no cliente.
- **Depende de:** T-09. **Status:** ✅ concluída em 2026-12-05. Instalação do boto3 e do moto autorizada pela aluna em 2026-12-05.

#### T-11: Layout de chaves e metadados de coleta
- **Entregável:**
  - função de chave determinística por (fonte, data D) sob os três prefixos de F9;
  - metadados (fonte, D, timestamp UTC, hash, status HTTP) no user-metadata;
  - manifesto por execução.
- **Atende:** RF-05, RNF-11. **ADR:** ADR-002 (bruto como recebido).
- **Verificação:** pytest: chaves geradas para as 3 fontes começam pelos prefixos certos (CA-05.1); a mesma entrada gera sempre a mesma chave; os metadados estão presentes no objeto gravado (moto).
- **Decisões [D] (T-07):** particionamento `dt=` pela data D (H11); fuso UTC−3 (L13); `group_id=24448` também em PTAX e CDI (L23); `RAW_PREFIX=raw/` no bucket `tcg` (L22).
- **Depende de:** T-10. **Status:** ✅ concluída em 2026-12-05. Implementada parametrizada; na T-07 os padrões da configuração passaram a ser `RAW_PREFIX=raw/`, `BCB_PREFIX_INCLUDE_GROUP_ID=true` e UTC−3.

#### T-12: Inspeção das fontes e fixtures reais 🔐
- **Entregável:**
  - um documento `docs/fontes.md` com os endpoints, parâmetros e campos **confirmados**, cada um com a referência da documentação oficial consultada (fecha L3 e, se possível, L15, L16 e L20);
  - respostas reais **pequenas** gravadas como fixtures de teste, sem nenhum segredo.
- **Atende:** RF-01 a RF-03; RNF-13; RT-09.
- **Verificação:** cada endpoint em `docs/fontes.md` tem uma origem citada; as fixtures passam no parse (JSON ou CSV válido); uma revisão confirma que nenhuma URL foi registrada sem origem.
- **Depende de:** T-08. **Status:** ✅ concluída em 2026-12-05. Rede autorizada pela aluna; endpoints confirmados com origem em `docs/fontes.md`; fixtures reais em `tests/fixtures/real/`.

#### T-13: Coletor TCGCSV (`group_id=24448`)
- **Entregável:** um coletor de produtos e preços que baixa tudo, confere o parse e grava via T-10 e T-11, com o User-Agent configurado.
- **Atende:** RF-01 (CA-01.1, CA-01.2), RNF-13.
- **Verificação:** pytest com as fixtures da T-12 e um HTTP simulado:
  1. Sucesso: objetos novos sob `tcg/raw/tcgplayer/group_id=24448/` para D (CA-01.1).
  2. Erro HTTP ou corpo inválido: nenhum objeto gravado e código de saída diferente de 0 (CA-01.2).
  3. O cabeçalho User-Agent é enviado.
- **Depende de:** T-11, T-12. **Status:** ✅ concluída em 2026-12-05. Revalidada com as fixtures reais da T-12, validação do envelope `success`/`results` e prova ponta a ponta com a fonte real e o S3 simulado.

#### T-14: Coletor PTAX
- **Entregável:** um coletor PTAX que pede uma janela de datas (tamanho como parâmetro) e grava o bruto via T-10 e T-11.
- **Atende:** RF-02 (CA-02.1, CA-02.2).
- **Verificação:** pytest com fixtures:
  1. Dia útil: objeto gravado.
  2. Resposta sem boletim (fim de semana ou feriado): o bruto é gravado como recebido, sem erro e sem valor inventado (CA-02.2).
- **Regra [D] L17:** Fechamento; venda para preços e compra em D0, compra para liquidação. Aplicada só na silver e na gold, sem afetar a coleta.
- **Depende de:** T-11, T-12. **Status:** ✅ concluída em 2026-12-05. Revalidada com as fixtures reais (dia útil e fim de semana com `value` vazio); recurso `CotacaoMoedaPeriodo` com todos os boletins.

#### T-15: Coletor CDI (SGS 12)
- **Entregável:** um coletor CDI com janela de datas, gravando o bruto via T-10 e T-11.
- **Atende:** RF-03 (CA-03.1).
- **Verificação:** pytest com fixture: objeto novo sob `tcg/raw/bcb_cdi/` para D, com metadados.
- **Regra [D] L18:** % ao dia, acúmulo composto só em dias úteis. Afeta só a silver e as carteiras.
- **Depende de:** T-11, T-12. **Status:** ✅ concluída em 2026-12-05. Revalidada com as fixtures reais, inclusive o 404 "Value(s) not found" do SGS, que não grava.

#### T-16: CLI `collect` e idempotência ponta a ponta
- **Entregável:** o subcomando `python -m pfl collect --date D [--source tcgplayer|ptax|cdi|all]`, com códigos de saída distintos para sucesso, "já coletado" e falha.
- **Atende:** RF-04 (CA-04.1 a CA-04.3), RF-05, RNF-01, RNF-03; E11.
- **Verificação:** pytest de integração com moto e HTTP simulado:
  1. Rodar `collect` 2× em D: a listagem de chaves e os ETags são idênticos e a segunda execução reporta "já coletado" (CA-04.1, CA-04.3).
  2. Falha em D seguida de reexecução bem-sucedida: grava uma única vez (CA-04.2).
  3. Todos os objetos ficam sob `tcg/raw/` (CA-05.1).
- **Depende de:** T-13, T-14, T-15. **Status:** ✅ concluída em 2026-12-05. Testada com moto e HTTP simulado.

#### T-17: Verificação de compatibilidade com o RustFS da turma 🔐
- **Entregável:** um comando de diagnóstico, por exemplo `python -m pfl storage-check`. Num **prefixo de teste autorizado**, ele confere conexão, PUT condicional (H22) e leitura de metadados, sem gravar nada em `tcg/raw/` real.
- **Atende:** RF-04; RT-02, RT-03.
- **Verificação:** a saída indica "PUT condicional suportado: sim/não" e qual modo o gravador vai usar. O resultado é registrado (fecha H22). O comando não apaga nada fora do prefixo de teste, e nenhuma credencial aparece na saída.
- **Parâmetros:** prefixo de teste `tmp/pfl-24448-check/`; convenção da turma decidida na T-06 (L22, L23).
- **Depende de:** T-16. **Status:** ✅ concluída em 2026-12-05. Executada com autorização da aluna, no prefixo `tmp/pfl-24448-check/`: conexão, gravação, PUT condicional (H22 confirmada, modo `conditional`) e metadados legíveis. O RustFS devolve os nomes de metadados com outra caixa (`Check`), e a leitura passou a ignorar maiúsculas. Parâmetros informados pela aluna: L22 `RAW_PREFIX=raw/` (bucket `tcg`), L23 `true`, L13 `-3`.

#### T-18: Agendador diário e primeira coleta real 🔐
- **Entregável:**
  - o subcomando `python -m pfl daily`, que roda o `collect` de todas as fontes com trava local (`.pfl/daily.lock`), log em `.pfl/logs/daily_AAAA-MM-DD.log` e auditoria em `.pfl/logs/daily_runs.jsonl`;
  - o subcomando `python -m pfl schedule-command`, que imprime sem executar o comando de registro da tarefa `PFL-24448-coleta-diaria` às **18:00** (America/Sao_Paulo) no Agendador de Tarefas do Windows;
  - a primeira coleta real das 3 fontes no RustFS.
- **Atende:** RF-01 a RF-03, RNF-02, RNF-13. **ADR:** ADR-005 (agendador).
- **Verificação:**
  1. Os objetos de D aparecem sob os 3 prefixos no RustFS.
  2. Uma reexecução manual em D não muda a listagem nem os ETags.
  3. A tarefa agendada aparece no agendador com o horário definido.
  4. O log não contém segredos.
- **Prioridade:** **máxima depois da T-17** (RT-01, RT-04). Cada dia sem coleta perde os produtos daquele dia; os preços só voltariam pelo arquivo opcional do TCGCSV (P25).
- **Depende de:** T-17. **Status:** ✅ concluída em 2026-12-08. Critério 3: tarefa `PFL-24448-coleta-diaria` registrada pela aluna, estado `Ready`, execuções de D=2026-12-06, 07 e 08 com saída 0 (`.pfl/logs/daily_runs.jsonl`). A data de referência 2026-12-05 ficou sem coleta (lacuna real, registrada na Silver). Critérios 1, 2 e 4: cumpridos (primeira coleta de 2026-12-05 com 4 objetos em `raw/`, reexecução com saída 3 e ETags idênticos; `pfl daily` testado sem segredos no log). Critério 3: falta a aluna registrar a tarefa com o comando de `schedule-command` (alteração do ambiente, AGENTS.md §2.2) e conferir com `Get-ScheduledTaskInfo`. A coleta de 05/12 às 00:54 com o build de 04/12 fica intacta em `raw/` (decisão P23).

### Bloco C: `silver/`

#### T-19: Modelos Pydantic da silver
- **Entregável:** modelos `produtos`, `precos`, `ptax`, `cdi`, `rejeicoes` e `lacunas`, baseados **só** nos campos confirmados na T-12.
- **Atende:** RF-06.
- **Verificação:** pytest: registros válidos das fixtures passam; registros sintéticos inválidos (campo faltante, tipo errado, preço negativo) são rejeitados com o motivo.
- **Regras [D]:** o modelo guarda todos os campos de preço confirmados; `market_price` é a referência (L16) e nulos ficam NULL, nunca zero (P06). Os preços guardam D e a data de referência do build (P23).
- **Depende de:** T-12. **Status:** ✅ concluída em 2026-12-05 (`src/pfl/silver_models.py`, testes em `tests/test_silver_build.py`); gate aprovado pela aluna.

#### T-20: Construtor silver, rejeições e linhagem
- **Entregável:** transformação do bruto em Parquet (pyarrow), com tabela de rejeições e referência ao objeto bruto em cada registro.
- **Atende:** RF-06 (CA-06.1, CA-06.2), RNF-11; E03.
- **Verificação:** pytest com um bruto sintético de N registros, dos quais K são inválidos: a silver tem N−K registros, as rejeições têm K, e N−K+K = N (CA-06.1). Uma consulta DuckDB acha 0 registros sem linhagem (RNF-11).
- **Depende de:** T-19, T-11. **Status:** 🔄 implementada em 2026-12-05 (`src/pfl/silver_build.py`, `src/pfl/silver_io.py`). Além das 6 tabelas previstas, criou a tabela de auditoria `datas_referencia` (data da coleta × data de negócio do build TCGCSV, decisão P23), aprovada pela aluna. ✅ concluída; gate aprovado em 2026-12-05.

#### T-21: Registro de lacunas
- **Entregável:** tabela `lacunas` derivada de `raw/` mais um calendário: falha de coleta, fonte sem publicação, produto sem preço, rejeição. Para PTAX e CDI, remove duplicatas por data de referência e registra conflitos (plano §4.2).
- **Atende:** RF-19 (CA-19.1, CA-19.2); E19.
- **Verificação:** pytest:
  1. Um calendário com a data D sem objeto TCGCSV gera a lacuna "tcgplayer/ausência" e nenhum preço em D (CA-19.1).
  2. Um produto sem preço em D gera a lacuna, sem preço atribuído (CA-19.2).
  3. Valores divergentes para a mesma data PTAX geram um conflito registrado.
- **Depende de:** T-20. **Status:** 🔄 implementada em 2026-12-05. Tipos de lacuna: `ausencia_coleta`, `produto_sem_preco`, `preco_referencia_nulo`, `sem_publicacao`, `conflito` e `registro_rejeitado`. ✅ concluída; gate aprovado em 2026-12-05.

#### T-22: `rebuild-silver`: comando único, atômico e determinístico
- **Entregável:** o subcomando `python -m pfl rebuild-silver`, que lê só `raw/` (somente leitura, `--read-remote`), grava num diretório temporário e troca a silver anterior só no fim (ponteiro `CURRENT`). Com `--allow-remote-write`, publica a silver no **padrão da turma** (decisão de 2026-12-08, plano §4.3) sob `silver/<tabela>/group_id=24448/`: cria com `If-None-Match: *`, mantém o que não mudou e substitui com `If-Match` o que mudou.
- **Atende:** RF-07 (CA-07.1), RNF-04, RNF-05.
- **Verificação:** pytest de integração:
  1. Construir, apagar a silver **do ambiente de teste** e reconstruir: as contagens e os hashes das tabelas são iguais.
  2. Com o cliente HTTP bloqueado (qualquer chamada falha o teste), a reconstrução passa, provando que não há rede.
  3. Uma falha simulada no meio da reconstrução mantém a silver anterior intacta.
  4. O tempo é medido e registrado (H19).
- **Depende de:** T-20, T-21. **Status:** ✅ concluída em 2026-12-05 (`python -m pfl rebuild-silver`), gate aprovado pela aluna. Critérios 1 a 3 cobertos por pytest com moto; o critério 4 (tempo, H19) é medido a cada execução e registrado em docs/prompts.md na primeira execução real sobre o RustFS. **Alinhamento ao padrão da turma em 2026-12-08:** `to_class_tables` (silver_build.py), novo layout e publicador com `If-Match` (silver_io.py), testes reescritos em tests/test_silver_rebuild.py; publicado no RustFS com H19 = 1,19 s. Gate do alinhamento aprovado pela aluna em 2026-12-08.

### Bloco D: `gold/`

#### T-23: Dimensões e fatos base em esquema estrela
- **Entregável:** `build-gold`, que gera `dim_produto`, `dim_data`, `fato_preco_diario` (sem BRL ainda) e `fato_mercado_diario` em Parquet, legíveis com DuckDB.
- **Atende:** RF-08 (CA-08.1); E04, E18. **ADR:** ADR-003.
- **Verificação:** pytest: uma consulta DuckDB junta os fatos com as dimensões e encontra 0 chaves órfãs (CA-08.1); a mesma silver gera a mesma gold (RNF-05, comparação por hash).
- **Pendências:** tipo e raridade em `dim_produto` dependem de L15, L20 e da T-12.
- **Depende de:** T-22. **Status:** ✅ gate aprovado em 2026-12-12. Junção sem chaves órfãs (Python e DuckDB) e determinismo por bytes cobertos por pytest. Código: `src/pfl/gold.py`, `src/pfl/gold_io.py`, `src/pfl/carteiras.py`; testes em `tests/test_gold.py` e `tests/test_carteiras.py`.

#### T-24: Conversão USD→BRL pela PTAX
- **Entregável:** preço em BRL, PTAX usada, data do boletim e flag "PTAX anterior" em `fato_preco_diario`.
- **Atende:** RF-09 (CA-09.1 a CA-09.3). **ADR:** ADR-007 (regra para dias sem boletim).
- **Verificação:** pytest com dados sintéticos:
  1. Dia útil: BRL = USD × PTAX(D) (CA-09.1).
  2. Sábado: usa a PTAX de D−1 com a flag marcada (CA-09.2).
  3. Sem boletim anterior: BRL nulo e lacuna registrada (CA-09.3).
- **Regra [D] P10:** boletim de Fechamento, cotação de venda; dia sem boletim usa o Fechamento anterior por `ASOF JOIN`, nunca futuro.
- **Depende de:** T-23. **Status:** ✅ gate aprovado em 2026-12-12. CA-09.1 a CA-09.3 cobertos por pytest; o BRL nulo sem boletim anterior fica marcado em `fato_preco_diario.sem_ptax` (lacuna, nunca estimado). Código: `src/pfl/gold.py`, `src/pfl/gold_io.py`, `src/pfl/carteiras.py`; testes em `tests/test_gold.py` e `tests/test_carteiras.py`.

#### T-25: Decomposição em efeitos carta, câmbio e cruzado
- **Entregável:** `fato_efeitos` por produto e por par de datas, com aritmética Decimal.
- **Atende:** RF-10 (CA-10.1, CA-10.2); E13. **ADR:** ADR-006 (Decimal e tolerância).
- **Verificação:** pytest:
  1. O caso sintético do CA-10.1 dá `r_usd` 0,20, `r_cambio` 0,10, cruzado 0,02 e `r_brl` 0,32 (em R$: 10,00 / 5,00 / 1,00 e total 16,00).
  2. Teste de propriedade: a soma dos efeitos é igual ao total, dentro da tolerância, em pares aleatórios (CA-10.2).
- **Regra [D] P11:** `r_brl = r_usd + r_cambio + r_usd · r_cambio`; tolerância 0,01 (plano E13).
- **Depende de:** T-24. **Status:** ✅ gate aprovado em 2026-12-12. CA-10.1 e CA-10.2 (500 pares aleatórios) cobertos por pytest. Código: `src/pfl/gold.py`, `src/pfl/gold_io.py`, `src/pfl/carteiras.py`; testes em `tests/test_gold.py` e `tests/test_carteiras.py`.

#### T-26: Filtros de US$ 1 e US$ 5 e exclusão de Code Card
- **Entregável:** funções ou visões de consulta com o filtro de preço mínimo (limite e regra de borda parametrizados) e a exclusão de Code Card.
- **Atende:** RF-11 (CA-11.1, CA-11.2).
- **Verificação:** pytest com o conjunto sintético do CA-11.1: o Code Card fica fora; o resultado do filtro de US$ 5 é subconjunto do de US$ 1 (CA-11.2); há testes nas bordas 1,00 e 5,00 conforme a regra configurada.
- **Regra [D] P12:** corte estrito em D0, `> US$ 1` na Pergunta 1 e `> US$ 5` na Pergunta 5; Code Card por `Rarity == "Code Card"` [F].
- **Depende de:** T-23. **Status:** ✅ gate aprovado em 2026-12-12. CA-11.1 e CA-11.2, com bordas 1,00 e 5,00, cobertos por pytest. Código: `src/pfl/gold.py`, `src/pfl/gold_io.py`, `src/pfl/carteiras.py`; testes em `tests/test_gold.py` e `tests/test_carteiras.py`.

### Bloco E: carteiras de R$ 1.000

#### T-27: Motor de simulação, caixa rendendo CDI e carteiras `cdi` e `dolar`
- **Entregável:** o subcomando `simulate`, com D0 e DN derivados dos dados por padrão [D] P07 e `--d0`/`--dn` opcionais para testes. Gera `dim_carteira` e `fato_carteira_diaria`, com o caixa rendendo CDI e as carteiras `cdi` e `dolar`.
- **Atende:** RF-15 (CA-15.1, CA-15.4); E13, E21.
- **Verificação:** pytest com séries sintéticas:
  1. As carteiras valem R$ 1.000,00 no D0 (CA-15.1).
  2. O caixa em DN bate com um recálculo independente do CDI composto (CA-15.4).
  3. A carteira `dolar` reconverte pela PTAX diária.
  4. Sem `--d0`/`--dn`, D0 é a primeira data de referência com preços e DN a última com dados; sem nenhum dado, a execução falha com mensagem clara.
- **Regras [D]:** D0/DN (P07); CDI % a.d. composto em dias úteis (L18); `dolar` compra pela PTAX de venda e é avaliada pela de compra, sem outro custo (P09, P10).
- **Depende de:** T-24. **Status:** ✅ gate aprovado em 2026-12-12. Critérios 1 a 4 cobertos por pytest. Desvio registrado: a simulação roda dentro do subcomando `build-gold` (que grava `dim_carteira` e `fato_carteira_diaria` com `--d0`/`--dn`), sem um subcomando `simulate` separado. Código: `src/pfl/gold.py`, `src/pfl/gold_io.py`, `src/pfl/carteiras.py`; testes em `tests/test_gold.py` e `tests/test_carteiras.py`.

#### T-28: Taxa de venda e cenários com e sem taxa
- **Entregável:** avaliação de liquidação diária em dois cenários, `taxa_venda` 0,15 (lendo `SALE_FEE_RATE`) e 0,0.
- **Atende:** RF-17 (CA-17.1, CA-17.2); E22.
- **Verificação:** pytest:
  1. Um valor de V gera o líquido V×(1−0,15) no cenário com taxa e V no cenário sem taxa (CA-17.1).
  2. Com `SALE_FEE_RATE=0.10` fictício, o cenário com taxa usa 0,10 e o sem taxa continua em 0 (CA-17.2).
- **Regra [D] P09:** taxa só na venda bruta de cartas e selados; compra sem taxa; `dolar` e `cdi` isentas.
- **Depende de:** T-27. **Status:** ✅ gate aprovado em 2026-12-12. CA-17.1 e CA-17.2 cobertos por pytest; o CA-17.2 passa pela configuração (`SALE_FEE_RATE=0.10` fictício no teste do CLI). Código: `src/pfl/gold.py`, `src/pfl/gold_io.py`, `src/pfl/carteiras.py`; testes em `tests/test_gold.py` e `tests/test_carteiras.py`.

#### T-29: Carteira `selado`
- **Entregável:** compra de `floor(1000 / X)` booster boxes no D0, com a sobra em caixa. Se não houver booster box válida, ou se X > 1.000, aplica o fallback do ADR-008. Se o ADR-008 não existir, a execução falha.
- **Atende:** RF-15 (CA-15.2, CA-15.3). **ADR:** ADR-008 (fallback), que precisa ser aprovado antes de o fallback ser usado.
- **Verificação:** pytest:
  1. X = 300 gera 3 unidades e caixa de 100 (CA-15.2).
  2. X = 1.200 sem ADR-008 faz a execução falhar com a mensagem "fallback requer ADR-008" (CA-15.3).
  3. Com ADR-008 presente, o resultado marca "fallback usado".
- **Dados:** booster box = `productId 654137` [F]. No build de 04/12, ≈ R$ 2.101,77 (> R$ 1.000): o **ADR-008** precisa existir antes desta tarefa, ou a carteira falha pelo CA-15.3.
- **Depende de:** T-27, T-28. **Status:** ✅ 2026-12-08. ADR-008 aprovado; sem ele, a execução real falhou com "fallback requer ADR-008" (CA-15.3); com ele, D0 = 04/12 compra 1 Elite Trainer Box (`654136`) e deixa R$ 151,000192 em caixa, com `fallback_usado`. Testes em `tests/test_carteiras.py`.

#### T-30: Carteira `cesta_raras`
- **Entregável:** montagem da cesta [D] P08: R$ 100,00 para cada uma das 10 cartas de maior `market_price` em D0, em unidades inteiras, sobra no caixa rendendo CDI, sem rebalanceamento. A regra está no ADR-010 (2026-12-12).
- **Atende:** RF-15. **ADR:** ADR-010 (critério da cesta).
- **Verificação:** pytest: a cesta montada com dados sintéticos segue exatamente o critério do ADR-010; o valor no D0 é R$ 1.000,00 (ativos mais caixa).
- **Verificação adicional:** CA-15.5 da spec.
- **Depende de:** T-27, T-28. **Status:** ✅ gate aprovado em 2026-12-12. Regra formalizada no [ADR-010](../docs/adr/ADR-010-carteira-cesta-raras.md); CA-15.5 coberto por pytest. Em D0 = 04/12, as 3 cartas mais caras recebem 0 unidades e o caixa inicial é R$ 456,109498. Código: `src/pfl/gold.py`, `src/pfl/gold_io.py`, `src/pfl/carteiras.py`; testes em `tests/test_gold.py` e `tests/test_carteiras.py`.

#### T-31: Bloqueio da `propria` sem ADR
- **Entregável:** uma verificação no simulador. Sem o arquivo do ADR-009 aprovado, a `propria` sai com status "bloqueada: ADR ausente" e as outras 4 carteiras continuam sendo simuladas. **Esta tarefa não implementa nenhuma lógica de estratégia.**
- **Atende:** RF-16 (CA-16.1).
- **Verificação:** pytest: num repositório de teste sem ADR-009, a `propria` não tem valores, o status fica bloqueado e as outras carteiras têm resultado.
- **Depende de:** T-27. **Status:** ✅ gate aprovado em 2026-12-12. CA-16.1 coberto por pytest. Código: `src/pfl/gold.py`, `src/pfl/gold_io.py`, `src/pfl/carteiras.py`; testes em `tests/test_gold.py` e `tests/test_carteiras.py`.

#### T-32: ADR-009 da carteira `propria`
- **Entregável:** `docs/adr/ADR-009-carteira-propria.md` com a estratégia, a justificativa e as regras de compra e venda, **escrito ou decidido pela aluna** e aprovado.
- **Atende:** RF-16, OBJ-03.
- **Verificação:** o arquivo existe com o status "aprovado", e o commit dele vem **antes** de qualquer commit da T-33 (CA-16.2), conferido com `git log --oneline -- docs/adr/ADR-009* src/`.
- **Observação:** é o único ADR que precisa ser antecipado em relação à Etapa 7, porque a spec exige que ele exista antes do código.
- **Depende de:** T-31. **Status:** ✅ 2026-12-08: [docs/adr/ADR-009-carteira-propria.md](../docs/adr/ADR-009-carteira-propria.md), regra definida pela aluna, `**Status:** Aprovado`.

#### T-33: Implementação da carteira `propria`
- **Entregável:** a estratégia do ADR-009 implementada no simulador.
- **Atende:** RF-15, RF-16 (CA-16.2).
- **Verificação:** pytest com cenário sintético que confere as regras do ADR-009; o teste do CA-16.2 na ordem dos commits; o valor no D0 é R$ 1.000,00.
- **Depende de:** T-32. **Status:** ✅ 2026-12-08: `alocar_propria` em `src/pfl/carteiras.py`, testes em `tests/test_carteiras.py`. Em D0 = 04/12: N = 6, cota R$ 166,66, caixa inicial R$ 403,730218. CA-16.2 depende de commitar o ADR-009 antes do código.

### Bloco F: dashboard

#### T-34: Base do dashboard
- **Entregável:** um app Streamlit lendo a gold via DuckDB, com o controle global BRL (padrão) ou USD e um cabeçalho com o período, a última coleta, as lacunas e o uso de PTAX de dia anterior.
- **Atende:** RF-12 (CA-12.1, CA-12.2), RF-14 (CA-14.1), RNF-08, RNF-09, RNF-10; E09. **ADR:** ADR-004.
- **Verificação:**
  1. Pytest nas funções de dados e de formatação: alternar a moeda troca todos os valores e rótulos (R$ e US$); os valores em USD vêm direto da gold; as datas de lacuna não têm pontos de valor.
  2. Checklist manual por visão (RNF-08, RNF-09).
  3. O tempo de abertura e de troca de moeda é medido e registrado (H20).
- **Depende de:** T-24, T-21. **Status:** 🔄 (item 1 coberto por pytest em 2026-12-12; itens 2 e 3 pendentes).

#### T-35: Imagem e link do TCGplayer
- **Entregável:** um componente de produto com imagem (ou o aviso "imagem indisponível") e link clicável.
- **Atende:** RF-13 (CA-13.1).
- **Verificação:** pytest no componente: a URL do link é igual à da `dim_produto`; sem URL de imagem, aparece o aviso. Checklist manual com 3 produtos reais.
- **Depende de:** T-34. **Status:** 🔄 (pytest coberto em 2026-12-12; checklist manual pendente).

#### T-36: As 5 perguntas
- **Entregável:** uma visão por pergunta, com os filtros da T-26 onde a pergunta exigir.
- **Atende:** RF-12 (CA-12.1), RF-11.
- **Verificação:** existem 5 visões; um checklist por pergunta (respondida em BRL, em USD e com imagem e link) segue OBJ-01; há um teste de consulta por pergunta com dados sintéticos.
- **Regras:** texto literal e métricas na spec RF-12 [D] L1 (enunciados das perguntas 3 e 5 redefinidos pela aluna em 2026-12-12; a spec RF-12 registra o texto anterior); filtros da T-26.
- **Depende de:** T-34, T-26, T-27. **Status:** 🔄 (teste por pergunta com dados sintéticos em 2026-12-12; checklist BRL/USD pendente).

#### T-37: Visões entre coleções
- **Entregável:** leitura somente leitura dos Silvers dos colegas e/ou de `gold_turma/`, tolerante a dados ausentes.
- **Atende:** RF-12; R7; RT-12.
- **Verificação:** pytest: com a fonte dos colegas ausente ou fora do padrão, a visão mostra um aviso e o app não quebra; nenhum caminho de código grava fora da área da aluna.
- **Pendências:** as perguntas 3, 4 e 5 comparam coleções [D] L1; onde ler os dados dos colegas (áreas no bucket `tcg` ou `gold_turma/`) é verificado no início da tarefa, em modo somente leitura.
- **Depende de:** T-34. **Status:** ❌ não implementada até a entrega (LACUNA; as perguntas 3 a 5 usam só a PFL).

### Bloco G: turma, auditorias e entrega

#### T-38: Publicador `gold_turma/carteira/` 🔐
- **Entregável:** o subcomando `publish-turma`, que valida a saída contra o contrato da turma e grava só na área da aluna.
- **Atende:** RF-18 (CA-18.1); OBJ-06.
- **Verificação:** pytest: uma saída fora do contrato é recusada antes de gravar; com moto, nenhuma chave fora da área da aluna é escrita ou apagada. Depois disso, publicação real autorizada.
- **Contrato [D] L2:** `gold_turma/carteira/group_id=24448/carteira.parquet` com `data`, `group_id`, `carteira`, `valor_brl`, `retorno_acumulado` e `taxa_venda` (spec RF-18).
- **Resultado:** implementado como `publish-gold-turma` (nome final do subcomando); publicado em 2026-12-12 (created, sha256 `12dd46e2cb59…`).
- **Depende de:** T-27 a T-29. **Status:** ✅.

#### T-39: Auditoria de segredos (recorrente)
- **Entregável:** um checklist executado antes de cada commit de código e uma auditoria final.
- **Atende:** RNF-06, RNF-07; E16; RT-06.
- **Verificação:**
  - `git check-ignore -v .env` resolve;
  - `git log --all --oneline -- .env` sai vazio;
  - a varredura do gitleaks (H23) acha 0 segredos;
  - uma busca nos logs de teste pelos nomes `RUSTFS_ACCESS_KEY` e `RUSTFS_SECRET_KEY` não acha valores, só nomes.
- **Resultado em 2026-12-12 (commit `69d1b3e`):** `.env` e `.pfl/` ignorados (`.gitignore:2` e `:30`); `git log --all -- .env` vazio; `.env.example` só com nomes e chaves vazias; busca de padrões de chave no conteúdo e no histórico sem achados; log do `pytest -rA` (279 testes) só com nomes das variáveis, sem valores. `gitleaks git . --redact` (v8.30.1, instalado com autorização da aluna) → 0 achados em 31 commits.
- **Depende de:** T-08. **Status:** ✅ (reexecutar no commit final).

#### T-40: Auditoria de reprodutibilidade
- **Entregável:** o README com os comandos de coleta, reconstrução, gold, simulação, testes e dashboard, validado num clone limpo.
- **Atende:** RNF-04, RNF-14; OBJ-05.
- **Verificação:** num clone limpo, com um `.env` local preenchido pela aluna, os comandos do README rodam na ordem; `uv run pytest` passa por completo; o `rebuild-silver` reproduz as contagens.
- **Resultado em 2026-12-12:** clone do commit `0943fe5` em pasta temporária; `uv sync --frozen`; 279 testes, `ruff check` e `ruff format --check` ok; sem `.env`, os comandos param com código 2 listando só nomes; com o `.env` da aluna (lido pelo programa, sem ser aberto), `rebuild-silver --read-remote` reproduziu o build `083a7d0d31eb6fca` e as contagens, o `build-gold` deu D0 04/12 e DN 11/12 com os mesmos valores das carteiras, e o `carteira.parquet` exportado é idêntico ao publicado. README ganhou a seção de reprodução e a de lacunas.
- **Depende de:** T-22, T-34. **Status:** ✅.

#### T-41: Etapa 7: ATAM, ADRs e matriz de rastreabilidade
- **Entregável:**
  - os ADRs ainda não escritos: ADR-001 a ADR-007 (ADR-008 a ADR-010 já existem);
  - a análise ATAM;
  - a matriz final RF/RNF → T-xx → teste.
- **Atende:** RNF-16; OBJ-07.
- **Verificação:** todo RF e RNF aparece na matriz ligado a pelo menos uma tarefa e um teste ou checklist; todo ADR previsto no plano existe ou tem justificativa de dispensa.
- **Resultado em 2026-12-12:** ADR-001 a ADR-007 escritos a partir do plano §3 (E04 a E07, E09, E10, E13, E18, E20), com o estado de cada decisão na entrega, inclusive o desvio da gold só local (ADR-003). **LACUNA:** análise ATAM e matriz final RF/RNF → T-xx → teste não feitas; existem a matriz RF × OBJ × personas (spec §3) e os requisitos por tarefa (tabela acima).
- **Depende de:** T-38 a T-40. **Status:** 🔄 parcial.

#### T-42: Entrega final 🔐
- **Entregável:** repositório público com os gates aprovados, as lacunas documentadas, o histórico em `docs/prompts.md` e o formulário enviado.
- **Atende:** RNF-15; OBJ-08.
- **Verificação:** o último commit e o envio do formulário são anteriores a **12/12/2026, 23h59**; a T-39 e a T-40 foram reexecutadas no commit final.
- **Resultado em 2026-12-12:** varredura final do gitleaks sem achados (33 commits); `git push origin main` (`9b87abb..e77d42a`) e este registro em seguida. Pendente com a aluna: visibilidade pública e formulário.
- **Depende de:** T-41. **Status:** 🔄.

---

## 3. Bloqueios e dependências de lacunas

Revisado na T-07 (2026-12-05). As lacunas L1 a L23 e as hipóteses de regra foram encerradas (spec.md §4.2 e §4.3).

| Tarefa | Bloqueio ou dependência | Destrava com |
|---|---|---|
| T-18 | Registro da tarefa no Agendador de Tarefas (alteração do ambiente) | Aluna, com o comando de `pfl schedule-command` |
| T-29 | **ADR-008** (booster box acima de R$ 1.000 nos dados de 04/12) | Decisão da aluna |
| T-33 | **ADR-009 aprovado (bloqueio obrigatório da spec, aberto por decisão)** | T-32 |
| T-37 | Onde ler os dados das outras coleções | Verificação somente leitura no início da T-37 |

---

## 4. Cronograma sugerido

Proposta: [H], ajustável pela aluna.

| Data | Tarefas | Marco |
|---|---|---|
| 04/12 | T-05 (este arquivo) | — |
| **05/12** | **T-06 mentoria**, T-07, T-08 a T-17, **T-18 (coleta real e agendador)** | Mentoria e coleta no ar |
| 06/12 | T-19 a T-22 | Silver reconstruível |
| 07/12 | T-23 a T-26 | Gold em estrela |
| 08/12 | T-27 a T-29, T-31, T-32 (ADR-008 e ADR-009) | Carteiras base |
| 09/12 | T-30, T-33, T-34, T-35 | Carteiras completas e dashboard base |
| 10/12 | T-36 a T-38 | Dashboard completo e publicação na turma |
| 11/12 | T-39, T-40 | Auditorias |
| **12/12** | T-41, **T-42 até 23h59** | **Entrega final** |

Com a coleta começando em 05/12 (data de referência 04/12), a série própria do TCGCSV terá no máximo cerca de 9 datas de referência até a entrega (RT-04). Isso precisa aparecer no dashboard e na análise das carteiras.
