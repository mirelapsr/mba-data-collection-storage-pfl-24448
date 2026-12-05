"""Teste de fumaça da T-08: o pacote instala e importa."""

import pfl


def test_pacote_importa_com_identificacao_da_colecao():
    assert pfl.__version__
    assert pfl.GROUP_ID == 24448
    assert pfl.SET_CODE == "PFL"
