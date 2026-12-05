# Fontes de dados: endpoints, contratos e regras confirmados (T-12)

> Coleção: **ME02: Phantasmal Flames**. `groupId = 24448`. Sigla **PFL**.
> Inspeção feita em **2026-12-05** (madrugada, horário de Brasília), com acesso de rede autorizado pela aluna. Foram feitas poucas requisições, com User-Agent identificado e intervalo entre elas. **Nenhuma escrita no RustFS.**
> Convenções: **[F]** fato com origem citada, **[H]** hipótese (validação pendente), **[L]** lacuna.
> As URLs abaixo estão no código em [src/pfl/sources.py](../src/pfl/sources.py). As respostas reais pequenas estão em [tests/fixtures/real/](../tests/fixtures/real/).

---

## 1. TCGplayer via TCGCSV (RF-01, T-13)

### 1.1 Origem consultada
- Documentação: <https://tcgcsv.com/docs> (seções "Usage Guidelines", "Products Collection" e "Market Prices Collection").
- FAQ: <https://tcgcsv.com/faq>.
- Página inicial: <https://tcgcsv.com/>.

### 1.2 Endpoints [F]

| Uso | URL | Origem |
|---|---|---|
| Grupos da categoria Pokémon | `https://tcgcsv.com/tcgplayer/3/groups` | docs ("URL Scheme `/tcgplayer/{categoryId}/groups`"); página inicial ("categoryId: 3 is Pokemon") |
| **Produtos da PFL** | `https://tcgcsv.com/tcgplayer/3/24448/products` | docs ("URL Scheme `/tcgplayer/{categoryId}/{groupId}/products`") |
| **Preços da PFL** | `https://tcgcsv.com/tcgplayer/3/24448/prices` | docs ("URL Scheme `/tcgplayer/{categoryId}/{groupId}/prices`") |
| Data da última atualização | `https://tcgcsv.com/last-updated.txt` | docs ("Check last-updated.txt first") |

**Confirmação do grupo [F]:** a resposta real de `/tcgplayer/3/groups` traz `groupId 24448`, `name "ME02: Phantasmal Flames"`, `abbreviation "PFL"`, `categoryId 3` e `publishedOn 2025-11-14`.

### 1.3 Contrato da resposta [F]
- **Envelope:** `{"totalItems", "success", "errors", "results"}`. A coleção de preços **não** tem `totalItems` (docs). O coletor exige `success == true` e `results` em forma de lista antes de gravar.
- **Produto:**
  - campos: `productId`, `name`, `cleanName`, `imageUrl`, `categoryId`, `groupId`, `url`, `modifiedOn`, `imageCount`, `presaleInfo` e `extendedData` (lista de `{name, displayName, value}`);
  - imagem e link do TCGplayer, pedidos pelo RF-13, estão em `imageUrl` e `url`;
  - o docs informa que trocar `_200w` por `_in_1000x1000` dá uma imagem maior.
- **Preço:**
  - campos: `productId`, `lowPrice`, `midPrice`, `highPrice`, `marketPrice` (pode ser nulo), `directLowPrice` (pode ser nulo) e `subTypeName`;
  - valores em **USD**;
  - um produto pode ter vários preços, então a **chave é `productId` + `subTypeName`** (docs);
  - o docs avisa que o `highPrice` não é confiável por causa do "price parking".

### 1.4 Retrato real da PFL em 2026-12-04 (build `2026-12-04T20:04:43+0000`) [F]
- **159 produtos e 242 preços.** Os `subTypeName` são: Normal 102, Reverse Holofoil 84 e Holofoil 56.
- **25 produtos sem `Rarity` nem `Number`.** São os selados, por exemplo booster box, ETB, blisters, bundles e cases.
- **Raridades:** Common 43, Uncommon 31, Rare 10, Double Rare 10, Ultra Rare 17, Illustration Rare 13, Special Illustration Rare 5, Mega Hyper Rare 1 e **Code Card 4**.
- **Lacunas reais do dia:**
  - 1 produto sem preço: `688345` "Sleeved Booster Case (48 ct)";
  - 1 preço com `marketPrice` nulo: `685215` "3-Pack Blister Case".

### 1.5 Lacunas e hipóteses afetadas

| Item | Situação | Evidência |
|---|---|---|
| **L3** (TCGCSV) | **Fechada** | Seções 1.2 e 1.3 |
| **L15**: como identificar um Code Card | **Fechada pelos dados** | `extendedData` com `Rarity == "Code Card"` (4 produtos: 664059, 664060, 666911 e 670144). O nome também começa com "Code Card -" |
| **L20**: como identificar a booster box | **Fechada pelos dados** | `productId 654137`, "Phantasmal Flames Booster Box". Não confundir com `655281` "Booster Box Case". A regra de identificação (id fixo ou nome exato) é decisão da T-07 |
| **L12**: termos de uso do TCGCSV | **Fechada** | User-Agent próprio obrigatório; cerca de 100 ms entre requisições; uma sincronização a cada 24 h; até 10.000 requisições por dia; atualização diária perto de **20:00 UTC** (docs e página inicial). O coletor espera 0,25 s entre requisições |
| **H2**: um dia perdido não é recuperável | **Refutada em parte** | O FAQ informa um **arquivo diário de preços desde 2024-02-08** (`https://tcgcsv.com/archive/tcgplayer/prices-AAAA-MM-DD.ppmd.7z`, formato 7z). Os preços de um dia perdido podem ser recuperados; os produtos, não. Usar o arquivo exige dependência nova (7z) e decisão registrada, além de cuidado com as regras de uso: baixar o mesmo arquivo repetidas vezes pode levar a bloqueio |
| **L16**: campo de preço de referência | **Fechada por decisão (T-07)** | Os dados oferecem `low`, `mid`, `market` e `directLow`. O `marketPrice` veio nulo em 1 de 242. Referência: `marketPrice`; nulos ficam NULL (spec.md §4.2) |

---

## 2. PTAX: Banco Central, API OData (RF-02, T-14)

### 2.1 Origem consultada
- Catálogo oficial: <https://dadosabertos.bcb.gov.br>, conjuntos `dolar-americano-usd-todos-os-boletins-diarios` e `taxas-de-cambio-todos-os-boletins-diarios`, com os recursos "Documentação", "API - Endpoint OData" e "Cotação do Dólar por período".
- Serviço: `https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/`, com `$metadata` e a documentação em `https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/documentacao`.

### 2.2 Recursos e parâmetros [F]

| Recurso | Parâmetros (documentação) | Campos retornados |
|---|---|---|
| `CotacaoDolarPeriodo` | `dataInicial`, `dataFinalCotacao`, no padrão **`'MM-DD-AAAA'`** | `cotacaoCompra`, `cotacaoVenda` (R$/US$), `dataHoraCotacao` |
| `CotacaoMoedaPeriodo` | `moeda` (ex.: `'USD'`), `dataInicial`, `dataFinalCotacao` (`'MM-DD-AAAA'`) | `paridadeCompra`, `paridadeVenda`, `cotacaoCompra`, `cotacaoVenda`, `dataHoraCotacao`, **`tipoBoletim`** (Abertura, Intermediário, Fechamento Interbancário ou Fechamento). "São cinco boletins para cada data" (documentação) |

**URL usada pelo coletor** (parâmetros por alias OData, com resposta em JSON):

```
https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)?@moeda='USD'&@dataInicial='{start_us}'&@dataFinalCotacao='{end_us}'&$format=json
```

**Por que `CotacaoMoedaPeriodo` [F, decisão a aprovar]:** ele traz todos os boletins do dia. Verifiquei os 5 dias úteis de 30/11 a 04/12/2026: o boletim **"Fechamento"** é idêntico, em valores e horário, ao retorno de `CotacaoDolarPeriodo`. Assim, a escolha do boletim e de compra ou venda (**L17**) pode ser feita na silver sem recoletar. O envelope é `{"@odata.context", "value": [...]}`.

### 2.3 Comportamentos reais [F]
- **Fim de semana ou feriado:** HTTP 200 com `"value": []` (fixture `ptax_cotacaodolarperiodo_fim_de_semana_*`). Isso atende a CA-02.2: o bruto é gravado como recebido, sem erro e sem valor inventado.
- **Horário de publicação:** o boletim de Fechamento sai perto de 13h10 (horário de Brasília) no `dataHoraCotacao`. Uma coleta de D feita antes disso não terá o fechamento de D. A janela de dias seguintes cobre isso, e a silver remove as duplicatas.

### 2.4 Lacunas
- **L3** (PTAX): **fechada**.
- **L17** (compra ou venda, e qual boletim): **fechada por decisão na T-07**: boletim de Fechamento; venda para preços e compra em D0; compra para liquidação (spec.md §4.2). Todos os boletins continuam gravados.
- **L12** (limites do BCB): não foi encontrada documentação de limites. **Decisão na T-07:** sem limite rígido publicado; uma chamada diária com janela de 7 dias (spec.md §4.2).

---

## 3. CDI: Banco Central, SGS série 12 (RF-03, T-15)

### 3.1 Origem consultada
- Série 12 = CDI: [F] AGENTS.md §1.2 (enunciado do projeto).
- **Padrão da API SGS:** recursos `json_serie-sgs-N` publicados no catálogo <https://dadosabertos.bcb.gov.br> para as séries 1, 11 e 10813, no formato `https://api.bcb.gov.br/dados/serie/bcdata.sgs.N/dados?formato=json&dataInicial=DD/MM/AAAA&dataFinal=DD/MM/AAAA`.
- A **página de metadados da série 12** no SGS (`www3.bcb.gov.br/sgspub/...`) **recusou acesso automatizado (HTTP 403)**. Ela não foi contornada.

### 3.2 Endpoint e contrato [F]

```
https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial={start_br}&dataFinal={end_br}
```

- **Resposta:** uma lista `[{"data": "DD/MM/AAAA", "valor": "0.050788"}, ...]`. O **valor vem como texto**, e só há dias úteis.
- **Janela sem nenhum dia útil:** **HTTP 404** com `{"erro": {"statusCode": 404, "detail": "...SGSNegocioException: Value(s) not found"}}`. O coletor **não grava** e registra "SGS sem dados na janela; tentar de novo depois". Como a janela padrão é de 7 dias, isso só aconteceria com feriados longos.
- **Defasagem:** em 05/12 de madrugada, a janela até 04/12 só trazia até 03/12. O CDI de D sai depois de D. A janela cobre isso.

### 3.3 Lacunas
- **L3** (SGS 12): **fechada** pelo padrão do catálogo e pela resposta real.
- **L18** (unidade e convenção): o valor `0.050788` é compatível com uma taxa **% ao dia**; a página oficial de metadados não pôde ser lida por acesso automatizado. **Decisão na T-07:** % ao dia, acúmulo composto só em dias úteis (spec.md §4.2).

---

## 4. Recomendações para a T-18 (agendamento): adotadas na T-07 (decisão P24)

- Rodar **uma vez por dia, depois de 20:00 UTC (17:00 em Brasília)**, quando o TCGCSV já atualizou e o PTAX de D já tem o Fechamento. Uma sugestão é 18:00 em Brasília, que mantém a data D igual em UTC-3 e em UTC.
- A janela de 7 dias para PTAX e CDI cobre a defasagem de publicação e os fins de semana.

## 5. Fixtures reais (tests/fixtures/real/)

| Arquivo | Conteúdo |
|---|---|
| `tcgcsv_3_24448_products_recorte_2026-12-04.json` | **Recorte** de 5 dos 159 produtos (booster box, Code Card, Mega Hyper Rare, produto sem preço e produto com market nulo). O `totalItems` original foi mantido |
| `tcgcsv_3_24448_prices_recorte_2026-12-04.json` | **Recorte** dos 4 preços desses produtos |
| `ptax_cotacaomoedaperiodo_usd_2026-11-28_a_2026-12-04.json` | Resposta inteira (25 boletins) |
| `ptax_cotacaodolarperiodo_2026-11-28_a_2026-12-04.json` | Resposta inteira (5 dias) |
| `ptax_cotacaodolarperiodo_fim_de_semana_2026-11-28_a_2026-11-29.json` | Resposta inteira (`value` vazio) |
| `sgs12_cdi_2026-11-28_a_2026-12-04.json` | Resposta inteira (4 dias) |
| `sgs12_cdi_404_fim_de_semana_2026-11-28_a_2026-11-29.json` | Corpo do 404 "Value(s) not found" |

Nenhuma fixture contém credenciais, cabeçalhos de requisição ou dados pessoais.
