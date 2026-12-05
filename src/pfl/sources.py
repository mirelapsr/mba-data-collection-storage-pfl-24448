"""Endereços e contratos das fontes CONFIRMADOS na T-12 (2026-12-05).

Cada constante cita a origem oficial consultada; detalhes em docs/fontes.md.
Os valores podem ser sobrescritos pelas variáveis `*_URL_TEMPLATE` do ambiente.
"""

from __future__ import annotations

# TCGCSV. Origem: https://tcgcsv.com/docs ("Products Collection" e "Market Prices
# Collection", URL Scheme https://tcgcsv.com/tcgplayer/{categoryId}/{groupId}/...).
# categoryId 3 = Pokemon: https://tcgcsv.com/ e resposta real de /tcgplayer/3/groups,
# em que groupId 24448 = "ME02: Phantasmal Flames", abbreviation "PFL".
TCGCSV_POKEMON_CATEGORY_ID = 3
TCGCSV_PRODUCTS_URL_TEMPLATE = "https://tcgcsv.com/tcgplayer/3/{group_id}/products"
TCGCSV_PRICES_URL_TEMPLATE = "https://tcgcsv.com/tcgplayer/3/{group_id}/prices"
# Regras de uso (https://tcgcsv.com/docs, "Usage Guidelines"): User-Agent próprio,
# ~100 ms entre requisições, uma sincronização a cada 24 h (atualização ~20:00 UTC).
TCGCSV_MIN_INTERVAL_SECONDS = 0.25

# PTAX. Origem: catálogo https://dadosabertos.bcb.gov.br (conjuntos
# "dolar-americano-usd-todos-os-boletins-diarios" e "taxas-de-cambio-todos-os-boletins-
# diarios"), $metadata e documentação do serviço
# https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/ e .../documentacao.
# Parâmetros dataInicial e dataFinalCotacao no padrão 'MM-DD-AAAA' (documentação).
# Recurso escolhido: CotacaoMoedaPeriodo com moeda USD, que traz os 5 boletins do dia
# (Abertura, 3 Intermediários, Fechamento) com tipoBoletim. Assim a escolha do boletim
# (L17) é feita na silver sem recoletar. Verificado em 2026-12-05: o boletim
# "Fechamento" é idêntico ao retorno de CotacaoDolarPeriodo para os mesmos dias.
PTAX_URL_TEMPLATE = (
    "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
    "CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,"
    "dataFinalCotacao=@dataFinalCotacao)"
    "?@moeda='USD'&@dataInicial='{start_us}'&@dataFinalCotacao='{end_us}'&$format=json"
)

# CDI = SGS série 12 (AGENTS.md §1.2). Padrão de URL da API SGS conforme os recursos
# "json_serie-sgs-N" publicados no catálogo https://dadosabertos.bcb.gov.br (ex.: séries
# 1, 11 e 10813): https://api.bcb.gov.br/dados/serie/bcdata.sgs.N/dados?formato=json&
# dataInicial=DD/MM/AAAA&dataFinal=DD/MM/AAAA. A página de metadados da série 12 no
# SGS recusou acesso automatizado (403); a unidade continua [L] L18.
CDI_URL_TEMPLATE = (
    "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados"
    "?formato=json&dataInicial={start_br}&dataFinal={end_br}"
)
