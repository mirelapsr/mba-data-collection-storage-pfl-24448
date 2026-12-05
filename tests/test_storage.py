"""Cliente S3 a partir da configuração (preparação da T-17), sem rede."""

from conftest import FAKE_ACCESS, FAKE_SECRET
from pfl.storage import FALLBACK_REGION, make_s3_client


def test_cliente_usa_endpoint_estilo_e_regiao_da_configuracao(settings):
    client = make_s3_client(settings)  # criar o cliente não faz chamadas de rede
    assert client.meta.endpoint_url == "http://rustfs.invalid:9000"
    assert client.meta.region_name == FALLBACK_REGION
    assert client.meta.config.s3["addressing_style"] == "path"


def test_cliente_nao_expoe_credenciais_em_repr(settings):
    client = make_s3_client(settings)
    text = repr(client) + str(client.meta.config)
    assert FAKE_ACCESS not in text
    assert FAKE_SECRET not in text
