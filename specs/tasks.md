# Plano de tarefas: projeto PFL 24448

> Coleção: **ME02: Phantasmal Flames**. `groupId = 24448`. Sigla **PFL**.
> Etapa 5 do SDD. Fontes: [AGENTS.md](../AGENTS.md), [00_persona.md](../docs/00_persona.md), [01_objetivos_negocio.md](../docs/01_objetivos_negocio.md), [spec.md](spec.md) e [plan.md](plan.md).
> Convenções do texto: **[F]** marca fato, **[H]** marca `hipótese, validação pendente` e **[L]** marca `LACUNA`. Os IDs RF, RNF, CA, E, RT, L e H seguem os da spec e do plano.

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
| T-06 | Levar a pauta e registrar as respostas da mentoria | RNF-15 | T-05 | ⬜ (05/12) |
| T-07 | Atualizar spec e plano com as respostas da mentoria | RF-01 a RF-19 | T-06 | ⛔ até a mentoria |
| T-08 | Esqueleto do projeto (uv, pacote, ruff, pytest) 🔐 | RNF-12, RNF-14 | T-05 | ✅ |
| T-09 | Configuração segura com pydantic-settings | RNF-06, RNF-07 | T-08 | ✅ |
| **Bloco B: proteção de `raw/` e coleta** | | | | |
| T-10 | Gravador idempotente em `raw/` (PUT se ausente) | RF-04, RNF-01, RNF-03 | T-09 | ✅ |
| T-11 | Layout de chaves e metadados de coleta | RF-05, RNF-11 | T-10 | ✅ (parametrizada: L13, L22, L23; revisar na T-07) |
| T-12 | Inspeção das fontes e fixtures reais 🔐 | RF-01 a RF-03 (L3) | T-08 | ✅ (docs/fontes.md e fixtures reais) |
| T-13 | Coletor TCGCSV (`group_id=24448`) | RF-01, RNF-13 | T-11, T-12 | ✅ revalidada com fixtures reais |
| T-14 | Coletor PTAX (com janela de datas) | RF-02 | T-11, T-12 | ✅ revalidada com fixtures reais (L17 na silver) |
| T-15 | Coletor CDI (SGS 12) | RF-03 | T-11, T-12 | ✅ revalidada com fixtures reais (L18 na silver) |
| T-16 | CLI `collect` e idempotência ponta a ponta | RF-04, RF-05, RNF-01 | T-13 a T-15 | ✅ |
| T-17 | Verificação de compatibilidade com o RustFS da turma 🔐 | RF-04 (H22) | T-16 | ✅ (2026-12-05: PUT condicional suportado, modo `conditional`) |
| T-18 | Agendador diário e primeira coleta real 🔐 | RF-01 a RF-03, RNF-02 | T-17 | ⚠️ primeira coleta feita (2026-12-05); agendador pendente |
| **Bloco C: `silver/`** | | | | |
| T-19 | Modelos Pydantic da silver | RF-06 | T-12 | ⬜ |
| T-20 | Construtor silver, rejeições e linhagem | RF-06, RNF-11 | T-19, T-11 | ⬜ |
| T-21 | Registro de lacunas | RF-19 | T-20 | ⬜ |
| T-22 | `rebuild-silver`: comando único, atômico e determinístico | RF-07, RNF-04, RNF-05 | T-20, T-21 | ⬜ |
| **Bloco D: `gold/`** | | | | |
| T-23 | Dimensões e fatos base em esquema estrela (DuckDB) | RF-08 | T-22 | ⬜ |
| T-24 | Conversão USD→BRL pela PTAX | RF-09 | T-23 | ⚠️ H12, L17 |
| T-25 | Decomposição em efeitos carta, câmbio e cruzado | RF-10 | T-24 | ⚠️ H13, H14 |
| T-26 | Filtros de US$ 1 e US$ 5 e exclusão de Code Card | RF-11 | T-23 | ⚠️ L15, L19 |
| **Bloco E: carteiras de R$ 1.000** | | | | |
| T-27 | Motor de simulação, caixa rendendo CDI e carteiras `cdi` e `dolar` | RF-15 | T-24 | ⚠️ L9, L14, L18, H15 |
| T-28 | Taxa de venda: parâmetro e cenários com e sem taxa | RF-17 | T-27 | ⚠️ H16, H17, L8 |
| T-29 | Carteira `selado` (booster box inteira e fallback por ADR-008) | RF-15 | T-27, T-28 | ⚠️ L20, ADR-008 |
| T-30 | Carteira `cesta_raras` | RF-15 | T-27, T-28 | ⛔ L10, ADR-010 |
| T-31 | Bloqueio da `propria` sem ADR | RF-16 (CA-16.1) | T-27 | ⬜ |
| T-32 | ADR-009 da carteira `propria` (escrito e aprovado pela aluna) | RF-16, OBJ-03 | T-31 | ⬜ (decisão da aluna) |
| T-33 | Implementação da carteira `propria` | RF-15, RF-16 (CA-16.2) | T-32 | ⛔ ADR-009 |
| **Bloco F: dashboard** | | | | |
| T-34 | Base do dashboard: moeda BRL/USD, período e lacunas | RF-12, RF-14, RNF-08, RNF-09 | T-24, T-21 | ⬜ |
| T-35 | Imagem e link do TCGplayer | RF-13 | T-34 | ⬜ |
| T-36 | As 5 perguntas | RF-12, RF-11 | T-34, T-26, T-27 | ⛔ L1 |
| T-37 | Visões entre coleções (Silvers dos colegas) | RF-12, R7 | T-34 | ⛔ L1, L22 |
| **Bloco G: turma, auditorias e entrega** | | | | |
| T-38 | Publicador `gold_turma/carteira/` 🔐 | RF-18 | T-27 a T-29 | ⛔ L2, L22 |
| T-39 | Auditoria de segredos | RNF-06, RNF-07 | T-08 | ⬜ (recorrente) |
| T-40 | Auditoria de reprodutibilidade (clone limpo e README) | RNF-04, RNF-14 | T-22, T-34 | ⬜ |
| T-41 | Etapa 7: ATAM, ADRs e matriz de rastreabilidade | RNF-16, OBJ-07 | T-38 a T-40 | ⬜ |
| T-42 | Entrega final (repositório público e formulário) 🔐 | RNF-15, OBJ-08 | T-41 | ⬜ (até 12/12, 23h59) |

---

## 2. Detalhamento das tarefas

### Bloco A: mentoria e fundação

#### T-06: Levar a pauta e registrar as respostas da mentoria
- **Entregável:** as respostas da mentoria de **05/12/2026** registradas em `docs/prompts.md` (ou num arquivo de ata, se a aluna preferir), item por item da pauta da Etapa 3 e de L21 a L23 e H22.
- **Atende:** RNF-15; OBJ-08.
- **Verificação:** cada item da pauta tem uma das três situações: **respondido** (com a resposta e a origem), **adiado** (com o motivo) ou **continua lacuna**. Nenhum item fica sem situação.
- **Depende de:** T-05. **Status:** ⬜ (data fixa: 05/12/2026).

#### T-07: Atualizar spec e plano com as respostas da mentoria
- **Entregável:** uma revisão de `specs/spec.md` e `specs/plan.md` que transforma as lacunas e hipóteses respondidas em fatos com origem, e atualiza os status deste arquivo.
- **Atende:** RF-01 a RF-19 (as lacunas afetadas).
- **Verificação:** um `git diff` mostra cada L ou H respondido movido para Fatos com origem "mentoria 05/12/2026". As tarefas ⛔ e ⚠️ afetadas mudam de status.
- **Depende de:** T-06. **Status:** ⛔ até a mentoria.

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
- **Pendências:** o particionamento `dt=` é [H] H11. O fuso de D é [L] L13. A inclusão de `group_id=24448` nos prefixos de PTAX e CDI é [L] L23. A chave fica parametrizada para mudar sem refatoração.
- **Depende de:** T-10. **Status:** ✅ concluída em 2026-12-05. Implementada parametrizada (H11, L13, L22, L23), revisável depois da T-07.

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
- **Pendências:** tipo de cotação e boletim [L] L17, que serão aplicados só na silver e na gold, sem afetar a coleta.
- **Depende de:** T-11, T-12. **Status:** ✅ concluída em 2026-12-05. Revalidada com as fixtures reais (dia útil e fim de semana com `value` vazio); recurso `CotacaoMoedaPeriodo` com todos os boletins.

#### T-15: Coletor CDI (SGS 12)
- **Entregável:** um coletor CDI com janela de datas, gravando o bruto via T-10 e T-11.
- **Atende:** RF-03 (CA-03.1).
- **Verificação:** pytest com fixture: objeto novo sob `tcg/raw/bcb_cdi/` para D, com metadados.
- **Pendências:** unidade e convenção [L] L18, que afetam só a silver e as carteiras.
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
- **Pendências:** o prefixo autorizado e a convenção da turma [L] L22, L23.
- **Depende de:** T-16. **Status:** ✅ concluída em 2026-12-05. Executada com autorização da aluna, no prefixo `tmp/pfl-24448-check/`: conexão, gravação, PUT condicional (H22 confirmada, modo `conditional`) e metadados legíveis. O RustFS devolve os nomes de metadados com outra caixa (`Check`), e a leitura passou a ignorar maiúsculas. Parâmetros informados pela aluna: L22 `RAW_PREFIX=raw/` (bucket `tcg`), L23 `true`, L13 `-3`.

#### T-18: Agendador diário e primeira coleta real 🔐
- **Entregável:** uma tarefa no Agendador do Windows (ou cron) que roda `collect --source all` uma vez por dia, mais a primeira coleta real das 3 fontes no RustFS.
- **Atende:** RF-01 a RF-03, RNF-02, RNF-13. **ADR:** ADR-005 (agendador).
- **Verificação:**
  1. Os objetos de D aparecem sob os 3 prefixos no RustFS.
  2. Uma reexecução manual em D não muda a listagem nem os ETags.
  3. A tarefa agendada aparece no agendador com o horário definido.
  4. O log não contém segredos.
- **Prioridade:** **máxima depois da T-17** (RT-01, RT-04). Cada dia sem esta tarefa pode ser uma lacuna permanente [H] H2.
- **Depende de:** T-17. **Status:** ⚠️ parcial. A primeira coleta real foi feita em 2026-12-05 (4 objetos em `raw/`, reexecução com saída 3 e ETags idênticos). Lacuna registrada: o `dt=2026-12-05` do TCGCSV contém o build de 04/12 (coleta às 00:54 de Brasília); a decisão fica para a T-07. Falta a tarefa no Agendador do Windows, que exige confirmação da aluna (alteração do ambiente) e o horário recomendado em docs/fontes.md §4.

### Bloco C: `silver/`

#### T-19: Modelos Pydantic da silver
- **Entregável:** modelos `produtos`, `precos`, `ptax`, `cdi`, `rejeicoes` e `lacunas`, baseados **só** nos campos confirmados na T-12.
- **Atende:** RF-06.
- **Verificação:** pytest: registros válidos das fixtures passam; registros sintéticos inválidos (campo faltante, tipo errado, preço negativo) são rejeitados com o motivo.
- **Pendências:** campo de preço de referência [L] L16 (o modelo guarda os campos de preço disponíveis e a escolha fica para a gold).
- **Depende de:** T-12. **Status:** ⬜.

#### T-20: Construtor silver, rejeições e linhagem
- **Entregável:** transformação do bruto em Parquet (pyarrow), com tabela de rejeições e referência ao objeto bruto em cada registro.
- **Atende:** RF-06 (CA-06.1, CA-06.2), RNF-11; E03.
- **Verificação:** pytest com um bruto sintético de N registros, dos quais K são inválidos: a silver tem N−K registros, as rejeições têm K, e N−K+K = N (CA-06.1). Uma consulta DuckDB acha 0 registros sem linhagem (RNF-11).
- **Depende de:** T-19, T-11. **Status:** ⬜.

#### T-21: Registro de lacunas
- **Entregável:** tabela `lacunas` derivada de `raw/` mais um calendário: falha de coleta, fonte sem publicação, produto sem preço, rejeição. Para PTAX e CDI, remove duplicatas por data de referência e registra conflitos (plano §4.2).
- **Atende:** RF-19 (CA-19.1, CA-19.2); E19.
- **Verificação:** pytest:
  1. Um calendário com a data D sem objeto TCGCSV gera a lacuna "tcgplayer/ausência" e nenhum preço em D (CA-19.1).
  2. Um produto sem preço em D gera a lacuna, sem preço atribuído (CA-19.2).
  3. Valores divergentes para a mesma data PTAX geram um conflito registrado.
- **Depende de:** T-20. **Status:** ⬜.

#### T-22: `rebuild-silver`: comando único, atômico e determinístico
- **Entregável:** o subcomando `python -m pfl rebuild-silver`, que lê só `tcg/raw/`, grava num diretório temporário e troca a silver anterior só no fim.
- **Atende:** RF-07 (CA-07.1), RNF-04, RNF-05.
- **Verificação:** pytest de integração:
  1. Construir, apagar a silver **do ambiente de teste** e reconstruir: as contagens e os hashes das tabelas são iguais.
  2. Com o cliente HTTP bloqueado (qualquer chamada falha o teste), a reconstrução passa, provando que não há rede.
  3. Uma falha simulada no meio da reconstrução mantém a silver anterior intacta.
  4. O tempo é medido e registrado (H19).
- **Depende de:** T-20, T-21. **Status:** ⬜.

### Bloco D: `gold/`

#### T-23: Dimensões e fatos base em esquema estrela
- **Entregável:** `build-gold`, que gera `dim_produto`, `dim_data`, `fato_preco_diario` (sem BRL ainda) e `fato_mercado_diario` em Parquet, legíveis com DuckDB.
- **Atende:** RF-08 (CA-08.1); E04, E18. **ADR:** ADR-003.
- **Verificação:** pytest: uma consulta DuckDB junta os fatos com as dimensões e encontra 0 chaves órfãs (CA-08.1); a mesma silver gera a mesma gold (RNF-05, comparação por hash).
- **Pendências:** tipo e raridade em `dim_produto` dependem de L15, L20 e da T-12.
- **Depende de:** T-22. **Status:** ⬜.

#### T-24: Conversão USD→BRL pela PTAX
- **Entregável:** preço em BRL, PTAX usada, data do boletim e flag "PTAX anterior" em `fato_preco_diario`.
- **Atende:** RF-09 (CA-09.1 a CA-09.3). **ADR:** ADR-007 (regra para dias sem boletim).
- **Verificação:** pytest com dados sintéticos:
  1. Dia útil: BRL = USD × PTAX(D) (CA-09.1).
  2. Sábado: usa a PTAX de D−1 com a flag marcada (CA-09.2).
  3. Sem boletim anterior: BRL nulo e lacuna registrada (CA-09.3).
- **Pendências:** a regra do dia anterior é [H] H12. Tipo de cotação [L] L17. A regra fica parametrizada até a T-07.
- **Depende de:** T-23. **Status:** ⚠️.

#### T-25: Decomposição em efeitos carta, câmbio e cruzado
- **Entregável:** `fato_efeitos` por produto e por par de datas, com aritmética Decimal.
- **Atende:** RF-10 (CA-10.1, CA-10.2); E13. **ADR:** ADR-006 (Decimal e tolerância).
- **Verificação:** pytest:
  1. O caso sintético do CA-10.1 dá 10,00 / 5,00 / 1,00 e total 16,00.
  2. Teste de propriedade: a soma dos efeitos é igual ao total, dentro da tolerância, em pares aleatórios (CA-10.2).
- **Pendências:** a fórmula é [H] H13 e a tolerância é [H] H14. A fórmula fica isolada numa função, para trocar facilmente se a mentoria definir outra.
- **Depende de:** T-24. **Status:** ⚠️.

#### T-26: Filtros de US$ 1 e US$ 5 e exclusão de Code Card
- **Entregável:** funções ou visões de consulta com o filtro de preço mínimo (limite e regra de borda parametrizados) e a exclusão de Code Card.
- **Atende:** RF-11 (CA-11.1, CA-11.2).
- **Verificação:** pytest com o conjunto sintético do CA-11.1: o Code Card fica fora; o resultado do filtro de US$ 5 é subconjunto do de US$ 1 (CA-11.2); há testes nas bordas 1,00 e 5,00 conforme a regra configurada.
- **Pendências:** identificação do Code Card [L] L15; onde cada filtro se aplica, a data e a regra de borda [L] L19.
- **Depende de:** T-23. **Status:** ⚠️.

### Bloco E: carteiras de R$ 1.000

#### T-27: Motor de simulação, caixa rendendo CDI e carteiras `cdi` e `dolar`
- **Entregável:** o subcomando `simulate --d0 D0 --dn DN`, com D0 e DN obrigatórios e sem valor padrão. Gera `dim_carteira` e `fato_carteira_diaria`, com o caixa rendendo CDI e as carteiras `cdi` e `dolar`.
- **Atende:** RF-15 (CA-15.1, CA-15.4); E13, E21.
- **Verificação:** pytest com séries sintéticas:
  1. As carteiras valem R$ 1.000,00 no D0 (CA-15.1).
  2. O caixa em DN bate com um recálculo independente do CDI composto (CA-15.4).
  3. A carteira `dolar` reconverte pela PTAX diária.
  4. Sem `--d0` ou `--dn`, a execução falha com mensagem clara.
- **Pendências:** D0 e DN [L] L9, L14; convenção do CDI [L] L18; custo de câmbio [H] H15.
- **Depende de:** T-24. **Status:** ⚠️.

#### T-28: Taxa de venda e cenários com e sem taxa
- **Entregável:** liquidação em DN em dois cenários, `com_taxa` (lendo `SALE_FEE_RATE`, padrão 0,15) e `sem_taxa` (0).
- **Atende:** RF-17 (CA-17.1, CA-17.2); E22.
- **Verificação:** pytest:
  1. Um valor de V gera o líquido V×(1−0,15) no cenário com taxa e V no cenário sem taxa (CA-17.1).
  2. Com `SALE_FEE_RATE=0.10` fictício, o cenário com taxa usa 0,10 e o sem taxa continua em 0 (CA-17.2).
- **Pendências:** base de incidência [H] H16; isenção de `dolar` e `cdi` [H] H17; taxa na compra [L] L8. Tudo fica parametrizado.
- **Depende de:** T-27. **Status:** ⚠️.

#### T-29: Carteira `selado`
- **Entregável:** compra de `floor(1000 / X)` booster boxes no D0, com a sobra em caixa. Se não houver booster box válida, ou se X > 1.000, aplica o fallback do ADR-008. Se o ADR-008 não existir, a execução falha.
- **Atende:** RF-15 (CA-15.2, CA-15.3). **ADR:** ADR-008 (fallback), que precisa ser aprovado antes de o fallback ser usado.
- **Verificação:** pytest:
  1. X = 300 gera 3 unidades e caixa de 100 (CA-15.2).
  2. X = 1.200 sem ADR-008 faz a execução falhar com a mensagem "fallback requer ADR-008" (CA-15.3).
  3. Com ADR-008 presente, o resultado marca "fallback usado".
- **Pendências:** identificação da booster box [L] L20 (vem da T-12).
- **Depende de:** T-27, T-28. **Status:** ⚠️.

#### T-30: Carteira `cesta_raras`
- **Entregável:** montagem da cesta de cartas raras conforme o ADR-010.
- **Atende:** RF-15. **ADR:** ADR-010 (critério da cesta).
- **Verificação:** pytest: a cesta montada com dados sintéticos segue exatamente o critério do ADR-010; o valor no D0 é R$ 1.000,00 (ativos mais caixa).
- **Pendências:** critério, quantidade, pesos e rebalanceamento [L] L10.
- **Depende de:** T-27, T-28. **Status:** ⛔ até L10 e o ADR-010.

#### T-31: Bloqueio da `propria` sem ADR
- **Entregável:** uma verificação no simulador. Sem o arquivo do ADR-009 aprovado, a `propria` sai com status "bloqueada: ADR ausente" e as outras 4 carteiras continuam sendo simuladas. **Esta tarefa não implementa nenhuma lógica de estratégia.**
- **Atende:** RF-16 (CA-16.1).
- **Verificação:** pytest: num repositório de teste sem ADR-009, a `propria` não tem valores, o status fica bloqueado e as outras carteiras têm resultado.
- **Depende de:** T-27. **Status:** ⬜.

#### T-32: ADR-009 da carteira `propria`
- **Entregável:** `docs/adr/ADR-009-carteira-propria.md` com a estratégia, a justificativa e as regras de compra e venda, **escrito ou decidido pela aluna** e aprovado.
- **Atende:** RF-16, OBJ-03.
- **Verificação:** o arquivo existe com o status "aprovado", e o commit dele vem **antes** de qualquer commit da T-33 (CA-16.2), conferido com `git log --oneline -- docs/adr/ADR-009* src/`.
- **Observação:** é o único ADR que precisa ser antecipado em relação à Etapa 7, porque a spec exige que ele exista antes do código.
- **Depende de:** T-31. **Status:** ⬜ (decisão de negócio da aluna).

#### T-33: Implementação da carteira `propria`
- **Entregável:** a estratégia do ADR-009 implementada no simulador.
- **Atende:** RF-15, RF-16 (CA-16.2).
- **Verificação:** pytest com cenário sintético que confere as regras do ADR-009; o teste do CA-16.2 na ordem dos commits; o valor no D0 é R$ 1.000,00.
- **Depende de:** T-32. **Status:** ⛔ até o ADR-009 ser aprovado.

### Bloco F: dashboard

#### T-34: Base do dashboard
- **Entregável:** um app Streamlit lendo a gold via DuckDB, com o controle global BRL (padrão) ou USD e um cabeçalho com o período, a última coleta, as lacunas e o uso de PTAX de dia anterior.
- **Atende:** RF-12 (CA-12.1, CA-12.2), RF-14 (CA-14.1), RNF-08, RNF-09, RNF-10; E09. **ADR:** ADR-004.
- **Verificação:**
  1. Pytest nas funções de dados e de formatação: alternar a moeda troca todos os valores e rótulos (R$ e US$); os valores em USD vêm direto da gold; as datas de lacuna não têm pontos de valor.
  2. Checklist manual por visão (RNF-08, RNF-09).
  3. O tempo de abertura e de troca de moeda é medido e registrado (H20).
- **Depende de:** T-24, T-21. **Status:** ⬜.

#### T-35: Imagem e link do TCGplayer
- **Entregável:** um componente de produto com imagem (ou o aviso "imagem indisponível") e link clicável.
- **Atende:** RF-13 (CA-13.1).
- **Verificação:** pytest no componente: a URL do link é igual à da `dim_produto`; sem URL de imagem, aparece o aviso. Checklist manual com 3 produtos reais.
- **Depende de:** T-34. **Status:** ⬜.

#### T-36: As 5 perguntas
- **Entregável:** uma visão por pergunta, com os filtros da T-26 onde a pergunta exigir.
- **Atende:** RF-12 (CA-12.1), RF-11.
- **Verificação:** existem 5 visões; um checklist por pergunta (respondida em BRL, em USD e com imagem e link) segue OBJ-01; há um teste de consulta por pergunta com dados sintéticos.
- **Pendências:** texto das perguntas [L] L1 e aplicação dos filtros [L] L19.
- **Depende de:** T-34, T-26, T-27. **Status:** ⛔ até L1.

#### T-37: Visões entre coleções
- **Entregável:** leitura somente leitura dos Silvers dos colegas e/ou de `gold_turma/`, tolerante a dados ausentes.
- **Atende:** RF-12; R7; RT-12.
- **Verificação:** pytest: com a fonte dos colegas ausente ou fora do padrão, a visão mostra um aviso e o app não quebra; nenhum caminho de código grava fora da área da aluna.
- **Pendências:** quais perguntas comparam coleções [L] L1; prefixos [L] L22.
- **Depende de:** T-34. **Status:** ⛔ até L1 e L22.

### Bloco G: turma, auditorias e entrega

#### T-38: Publicador `gold_turma/carteira/` 🔐
- **Entregável:** o subcomando `publish-turma`, que valida a saída contra o contrato da turma e grava só na área da aluna.
- **Atende:** RF-18 (CA-18.1); OBJ-06.
- **Verificação:** pytest: uma saída fora do contrato é recusada antes de gravar; com moto, nenhuma chave fora da área da aluna é escrita ou apagada. Depois disso, publicação real autorizada.
- **Pendências:** contrato [L] L2; área da aluna [L] L22. **A publicação fica sujeita ao contrato da turma: sem L2, a tarefa não começa.**
- **Depende de:** T-27 a T-29. **Status:** ⛔.

#### T-39: Auditoria de segredos (recorrente)
- **Entregável:** um checklist executado antes de cada commit de código e uma auditoria final.
- **Atende:** RNF-06, RNF-07; E16; RT-06.
- **Verificação:**
  - `git check-ignore -v .env` resolve;
  - `git log --all --oneline -- .env` sai vazio;
  - a varredura do gitleaks (H23) acha 0 segredos;
  - uma busca nos logs de teste pelos nomes `RUSTFS_ACCESS_KEY` e `RUSTFS_SECRET_KEY` não acha valores, só nomes.
- **Depende de:** T-08. **Status:** ⬜.

#### T-40: Auditoria de reprodutibilidade
- **Entregável:** o README com os comandos de coleta, reconstrução, gold, simulação, testes e dashboard, validado num clone limpo.
- **Atende:** RNF-04, RNF-14; OBJ-05.
- **Verificação:** num clone limpo, com um `.env` local preenchido pela aluna, os comandos do README rodam na ordem; `uv run pytest` passa por completo; o `rebuild-silver` reproduz as contagens.
- **Depende de:** T-22, T-34. **Status:** ⬜.

#### T-41: Etapa 7: ATAM, ADRs e matriz de rastreabilidade
- **Entregável:**
  - os ADRs ainda não escritos: ADR-001 a ADR-007 e o ADR-010, se ainda faltar;
  - a análise ATAM;
  - a matriz final RF/RNF → T-xx → teste.
- **Atende:** RNF-16; OBJ-07.
- **Verificação:** todo RF e RNF aparece na matriz ligado a pelo menos uma tarefa e um teste ou checklist; todo ADR previsto no plano existe ou tem justificativa de dispensa.
- **Depende de:** T-38 a T-40. **Status:** ⬜.

#### T-42: Entrega final 🔐
- **Entregável:** repositório público com os gates aprovados, as lacunas documentadas, o histórico em `docs/prompts.md` e o formulário enviado.
- **Atende:** RNF-15; OBJ-08.
- **Verificação:** o último commit e o envio do formulário são anteriores a **12/12/2026, 23h59**; a T-39 e a T-40 foram reexecutadas no commit final.
- **Depende de:** T-41. **Status:** ⬜.

---

## 3. Bloqueios e dependências de lacunas

| Tarefa | Bloqueio ou dependência | Destrava com |
|---|---|---|
| T-07 | Respostas da mentoria | Mentoria de 05/12/2026 (T-06) |
| T-11 | L13 (fuso), L23 (prefixo PTAX/CDI); H11 | Mentoria; o código fica parametrizado |
| T-17, T-18 | L22, L23, H22 e autorização de escrita no RustFS | Mentoria e aprovação da aluna |
| T-14, T-15 | L17, L18 (afetam a silver e a gold, não a coleta) | Mentoria ou T-12 |
| T-24 | H12, L17 | Mentoria |
| T-25 | H13, H14 | Mentoria |
| T-26 | L15, L19 | T-12 e mentoria |
| T-27, T-28 | L9, L14, L18, H15, H16, H17, L8 | Mentoria |
| T-29 | L20; ADR-008 se precisar de fallback | T-12 e decisão da aluna |
| T-30 | L10, ADR-010 | Mentoria e decisão da aluna |
| T-33 | **ADR-009 aprovado (bloqueio obrigatório da spec)** | T-32 |
| T-36, T-37 | L1, L19, L22 | Mentoria |
| T-38 | **L2 (contrato da turma)**, L22 | Professor ou turma |

---

## 4. Cronograma sugerido

Proposta: [H], ajustável pela aluna.

| Data | Tarefas | Marco |
|---|---|---|
| 04/12 | T-05 (este arquivo) | — |
| **05/12** | **T-06 mentoria**, T-07, T-08, T-09 | Mentoria |
| 06/12 | T-10 a T-16; T-17 e **T-18 (início da coleta real)** | Coleta diária no ar |
| 07/12 | T-19 a T-22 | Silver reconstruível |
| 08/12 | T-23 a T-26 | Gold em estrela |
| 09/12 | T-27 a T-29, T-31, T-32 | Carteiras base e ADR-009 |
| 10/12 | T-30, T-33, T-34, T-35 | Carteiras completas e dashboard base |
| 11/12 | T-36 a T-40 | Dashboard completo e auditorias |
| **12/12** | T-41, **T-42 até 23h59** | **Entrega final** |

Com a coleta começando em 06/12, a série própria do TCGCSV terá no máximo cerca de 7 dias até a entrega (RT-04). Isso precisa aparecer no dashboard e na análise das carteiras.
