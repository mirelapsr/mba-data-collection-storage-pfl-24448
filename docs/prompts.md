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
