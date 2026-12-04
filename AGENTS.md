# AGENTS.md — Governança do projeto PFL 24448

> Regras para qualquer agente de IA (Claude Code, Codex, Copilot etc.) e para a própria aluna ao construir este repositório.
> Disciplina: **Data Collection and Storage**. MBA em Engenharia de Dados, Mackenzie (Prof. Afonso).
> Coleção: **ME02: Phantasmal Flames**. `groupId = 24448`. Sigla **PFL**.
> Método: **Spec-Driven Development (SDD)**. Primeiro a especificação, depois o plano, depois as tarefas, por último o código.

---

## 1. Escopo do projeto

### 1.1 Objetivo
Construir um pipeline **diário** de coleta e armazenamento. Os preços dos produtos da coleção PFL (24448) serão combinados com câmbio e juros para responder 5 perguntas de negócio em um dashboard e para simular 5 carteiras de investimento.

### 1.2 Fontes de dados

| Fonte | O que coletar | Observação |
|---|---|---|
| TCGplayer via TCGCSV | Produtos e preços do `group_id = 24448` (imagem e link do TCGplayer incluídos) | Endpoints, campos e categoria: **a confirmar** na documentação da disciplina/TCGCSV |
| Banco Central: PTAX (API OData) | Cotação USD/BRL | Recurso OData, parâmetros e tipo de cotação (compra/venda): **a confirmar** |
| Banco Central: SGS série 12 | CDI diário | URL e formato de resposta: **a confirmar** |

**Regra:** nenhum agente inventa URLs, parâmetros, nomes de campos ou schemas. Tudo o que não foi confirmado fica marcado como `hipótese, validação pendente` até ser confirmado.

### 1.3 Camadas e armazenamento (RustFS da turma, compatível com S3)

| Camada | Conteúdo | Regras obrigatórias |
|---|---|---|
| `raw/` | Respostas brutas das fontes, como recebidas | **Append-only.** Nunca sobrescrever nem apagar. **Idempotente:** rodar de novo no mesmo dia não duplica a série daquele dia. Layout de chaves e particionamento: **a definir na spec** |
| `silver/` | Parquet tipado e validado com **Pydantic** | Precisa ser **reconstruível a partir de `raw/` com um único comando**. Registros inválidos são reportados e nunca descartados em silêncio |
| `gold/` | **Esquema estrela** (fatos + dimensões) | Lido e consultado com **DuckDB** |
| `gold_turma/carteira/` | Saída padronizada da simulação de carteiras, compartilhada com a turma | Formato e contrato: **a confirmar** com o professor/turma |

Bucket, endpoint e credenciais do RustFS vêm **somente** de variáveis de ambiente (ver §3).

### 1.4 Dashboard (Python)
- Responde às **5 perguntas** do projeto. O texto exato das perguntas: **a confirmar** a partir do enunciado. Nenhum agente redige as perguntas por conta própria.
- Moeda padrão **BRL**, com alternância para **USD** (conversão pela PTAX).
- Mostra a **imagem** e o **link do TCGplayer** de cada produto exibido.
- Biblioteca do dashboard (ex.: Streamlit): decisão da spec/plano, **a confirmar**.

### 1.5 Simulação de carteiras
Capital inicial de **R$ 1.000 no D0** em cada carteira:

| Carteira | Descrição |
|---|---|
| `selado` | Produtos selados da coleção |
| `cesta_raras` | Cesta de cartas raras |
| `propria` | Estratégia da aluna, **documentada em ADR antes** de qualquer implementação |
| `dolar` | Exposição ao USD (PTAX) |
| `cdi` | Rendimento pelo CDI |

- Saldo em **caixa** (o que não foi alocado) **rende CDI**.
- Os resultados aparecem em **dois cenários**: **com taxa de 15%** e **sem taxa**. A base de incidência da taxa (venda, ganho, operação) segue o enunciado: **a confirmar**.
- Definição de D0, critérios de composição das cestas e regras de rebalanceamento: **a definir na spec**, sem suposições silenciosas.

### 1.6 Fora do escopo desta etapa
Nada de código de aplicação, `src/`, persona, objetivos, spec, plan ou tasks enquanto a etapa correspondente não for aberta e aprovada.

---

## 2. Comandos permitidos e gates por etapa

### 2.1 Permitidos sem pedir confirmação
- **Inspeção e leitura:** `git status`, `git diff`, `git log`, `ls`, `cat`/`head` de arquivos versionados (**nunca** do `.env`), `grep`/`rg`.
- **Formatação e lint:** por exemplo `ruff format`, `ruff check` (ferramenta definitiva escolhida no plano).
- **Testes:** `pytest` e suas variações (`pytest -q`, `pytest tests/...`).
- **Execução de etapas e gates já aprovados:** os comandos de pipeline/gate que a spec e o plano definirem, depois de aprovados pela aluna.

### 2.2 Exigem confirmação explícita da aluna
- `git commit`, `git push`, criar branch ou PR.
- Instalar dependências ou alterar o ambiente.
- Qualquer escrita no RustFS da turma (inclusive a primeira coleta real).
- Chamadas de rede às APIs fora de um gate aprovado.

### 2.3 Proibidos
- Comandos destrutivos: `rm -rf`, `git reset --hard`, `git push --force`, `git clean -fd`, reescrita de histórico.
- Qualquer operação que apague ou sobrescreva objetos em `raw/`.
- Ler, exibir, copiar ou logar o conteúdo do `.env` ou de qualquer credencial.

### 2.4 Gates
- Cada etapa tem um **gate de validação** com critérios objetivos, por exemplo testes passando, arquivo revisado ou checagem manual descrita.
- **Nenhuma etapa avança sem o gate anterior aprovado pela aluna.**
- Um gate reprovado leva à correção dentro da mesma etapa. Não se pula para a próxima.
- Os gates de cada etapa ficam registrados na spec/plano e no histórico (`docs/prompts.md`).

---

## 3. Política de segredos

- **Proibição absoluta** de versionar `.env`, chaves, tokens, senhas ou credenciais no Git, em commits, mensagens de commit, logs, testes, notebooks, docs ou prompts. Isso inclui a **chave de acesso do RustFS da turma**.
- Configuração via **variáveis de ambiente** ou secrets locais. O repositório contém apenas o `.env.example`, com **nomes** de variáveis e valores fictícios/vazios.
- O `.env` (e `.env.*`, exceto `.env.example`) deve permanecer no `.gitignore`; conferir com `git check-ignore -v .env` antes de criar credenciais locais.
- Agentes **não leem nem exibem** o `.env`. Se uma credencial aparecer em saída de comando, o agente interrompe, avisa a aluna e não repete o valor.
- Se um segredo for commitado por engano: avisar imediatamente e **rotacionar a credencial**. Apagar o commit não basta.

---

## 4. Regras SDD e histórico

1. **Um bloco CREATE por etapa:** cada etapa produz somente os arquivos que ela pede.
2. **Revisão da aluna antes de avançar:** o agente para no fim de cada etapa, apresenta o gate e aguarda aprovação.
3. **Sem dados ou métricas inventados.** Sem confirmação, o item fica marcado como `LACUNA` ou `hipótese, validação pendente`. Isso vale para números, URLs, schemas, nomes de campos, datas e resultados.
4. **Registro em `docs/prompts.md`:** ao fim de cada etapa, acrescentar:
   - o **prompt recebido, literal**;
   - a **data** (AAAA-MM-DD);
   - os **arquivos gerados ou alterados**;
   - o resultado do gate.

   O objetivo é poder refazer todo o caminho da construção.
5. **Lacunas reais da série** (dias sem coleta, feriados sem PTAX/CDI, produtos sem preço, falhas de API) ficam **documentadas** e **nunca preenchidas silenciosamente**. Qualquer tratamento, como forward-fill, exige decisão registrada.
6. **Marcos:**
   - **05/12/2026:** mentoria. Levar o estado atual, os gates aprovados, as lacunas e as dúvidas em aberto.
   - **12/12/2026, 23h59:** entrega final.

---

## 5. Convenção de commits

Formato:

```
tipo(T-xx): descrição curta no imperativo [RF-yy]
```

- `tipo`: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `data`.
- `T-xx`: tarefa da lista de tasks (use `T-00` para a fundação).
- `[RF-yy]` / `[RNF-yy]`: requisito atendido, **quando houver**.
- **Um commit por etapa/tarefa revisada e aprovada.**
- Exemplos:
  - `feat(T-01): implementa gravador idempotente em raw [RF-02]`
  - `docs(T-00): cria AGENTS.md com regras de governanca`
