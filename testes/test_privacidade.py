"""O que sai para a IA não pode ter contato nem documento. Não chamam a IA."""
import base64
import copy
import io
import json

import numpy as np
import openpyxl
import pytest
from PIL import Image, ImageDraw, ImageFont
from rapidocr_onnxruntime import RapidOCR

from extrator.ia import _conteudo
from extrator.leitura import ler_paginas
from extrator.privacidade import preparar

from test_extrator import PDF, RAIZ, bruto, paginas, precos, rodar  # noqa: F401

DO_EXEMPLO = ["comercial@oficinamodelo", "0000-0000", "00.000.000/0001-00"]
FICTICIOS = ["maria.teste@fabrica.example", "98765-4321", "3333 4444", "123.456.789-09", "12.ABC.345/01DE-35", "Maria Teste"]
LINHAS = [
    "Tabela de preços da Fábrica Exemplo",
    "Vendedora: Maria Teste da Silva",
    "maria.teste@fabrica.example  Celular (11) 98765-4321",
    "Loja (11) 3333 4444",
    "CPF 123.456.789-09",
    "CNPJ 12.ABC.345/01DE-35",
    "EXE-01 Cadeira Exemplo 1.234,00 2.345,00",
]


def ler_imagem(b64):
    imagem = Image.open(io.BytesIO(base64.b64decode(b64)))
    achado, _ = RapidOCR()(np.array(imagem))
    return " ".join(t for _, t, _ in achado or [])


@pytest.fixture(scope="session")
def exemplo(paginas):  # noqa: F811
    return preparar(PDF, paginas)


def test_exemplo_sai_sem_contato(exemplo):
    para_ia, ocultados = exemplo
    assert ocultados == {"e-mail": 1, "telefone": 1, "CNPJ": 1}
    blocos = _conteudo(para_ia)
    assert {b["type"] for b in blocos} == {"image", "text"}  # o PDF original não vai junto
    texto = " ".join(b["text"] for b in blocos if b["type"] == "text")
    na_imagem = ler_imagem(para_ia[0].imagem_png)
    assert "Atendimento" in na_imagem  # o OCR leu a página; só não achou os dados
    for dado in DO_EXEMPLO:
        assert dado not in texto and dado not in na_imagem


def test_nenhum_preco_e_coberto(exemplo, bruto):  # noqa: F811
    textos = {p.numero: p.texto for p in exemplo[0]}
    for _, x in precos(bruto):
        assert any(x["impresso"] in t for t in textos.values()), x


def test_saida_guarda_quantidade_e_nao_o_dado():
    leitura = next((RAIZ / "saida").glob("*_leitura_ia.json")).read_text()
    planilha = openpyxl.load_workbook(next((RAIZ / "saida").glob("*.xlsx")))
    celulas = " ".join(str(c.value) for aba in planilha for linha in aba for c in linha if c.value)
    assert json.loads(leitura)["ocultados"]["e-mail"] == 1
    for dado in DO_EXEMPLO:
        assert dado not in leitura and dado not in celulas


@pytest.mark.parametrize("inclinacao", [0, 1.2])
def test_pagina_escaneada_tambem_sai_sem_contato(tmp_path, inclinacao):
    folha = Image.new("RGB", (1240, 1754), "white")
    caneta, fonte = ImageDraw.Draw(folha), ImageFont.load_default(size=34)
    for i, linha in enumerate(LINHAS):
        caneta.text((90, 200 + 110 * i), linha, fill="black", font=fonte)
    pdf = tmp_path / "escaneada.pdf"
    folha.rotate(inclinacao, fillcolor="white", resample=Image.BICUBIC).save(pdf, resolution=150)

    (pagina,), ocultados = preparar(pdf, ler_paginas(pdf))
    na_imagem = ler_imagem(pagina.imagem_png)
    assert ocultados == {"e-mail": 1, "telefone": 2, "CPF": 1, "CNPJ": 1, "nome": 1}
    for dado in FICTICIOS:
        assert dado not in pagina.texto and dado not in na_imagem, dado
    assert "1.234,00" in pagina.texto and "1.234,00" in na_imagem


def test_preco_coberto_por_engano_vira_pendencia(bruto, paginas):  # noqa: F811
    """A conferência usa o PDF original: se a tarja esconder um preço da IA, a falta aparece."""
    falso = copy.deepcopy(bruto)
    _, x = precos(falso)[0]
    x["impresso"], x["situacao"] = None, "nao_disponivel"
    r, _ = rodar(falso, paginas)
    assert any("não entrou na planilha" in p.motivo for p in r.pendencias)
