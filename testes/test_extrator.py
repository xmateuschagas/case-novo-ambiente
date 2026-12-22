"""Rodam sobre a leitura real da IA, salva em saida/. Não chamam a IA."""
import copy
import csv
import json
from pathlib import Path

import pytest

from extrator.leitura import ler_paginas, norm
from extrator.modelos import Tabela
from extrator.regras import BLOQUEADO, SEM_PRECO, aplicar_regras, para_numero

RAIZ = Path(__file__).parent.parent
PDF = RAIZ / "entrada/Case_IA_Tabela_de_Precos_Exemplo.pdf"


@pytest.fixture(scope="session")
def paginas():
    return ler_paginas(PDF)


@pytest.fixture(scope="session")
def bruto():
    return json.loads(next((RAIZ / "saida").glob("*_leitura_ia.json")).read_text())["tabela"]


def rodar(bruto, paginas):
    r = aplicar_regras(Tabela.model_validate(bruto), paginas)
    return r, {(l.codigo, norm(l.acabamento)): l for l in r.linhas}


def precos(bruto):
    return [(p, x) for p in bruto["produtos"] for x in p["precos"] if x["impresso"]]


def test_confere_com_o_gabarito(bruto, paginas):
    _, linhas = rodar(bruto, paginas)
    gabarito = list(csv.DictReader((RAIZ / "testes/gabarito.csv").open(), delimiter=";"))
    assert len(linhas) == len(gabarito) == 104
    for g in gabarito:
        l = linhas[(g["codigo"], norm(g["acabamento"]))]
        assert (l.impresso or "") == g["impresso"] and l.pagina == int(g["pagina"]), g
        if g["esperado"] == "BLOQUEADO":
            assert l.status == BLOQUEADO and l.preco is None
        elif g["esperado"] == "SEM PRECO":
            assert l.status == SEM_PRECO and l.preco is None
        else:
            assert l.preco == float(g["esperado"]), g


def test_armadilhas_do_pdf(bruto, paginas):
    r, l = rodar(bruto, paginas)
    assert "13.890,00" in next(p for p in r.pendencias if "JAT-02" in p.item).sugestao
    assert l["CAM-01", "couro"].preco == 7940                      # errata
    promo = l["ALE-65", "freijo"]
    assert (promo.preco, str(promo.valido_ate), promo.preco_depois) == (1390, "2027-01-31", 1650)
    assert str(l["QUA-45", "travertino"].valido_ate) == "2027-03-31"
    assert l["IPE-03", "grade1"].produto == "Sofá Ipê"             # nome vem da página anterior
    assert r.precos_no_pdf == r.precos_usados == 103
    assert sum(p.tipo == "Decidir" for p in r.pendencias) == 2


@pytest.mark.parametrize("texto,valor", [("1.389,00", 1389), ("2.350", 2350), ("980,50", 980.5), ("12.950,00", 12950), ("1,389.00", None), ("abc", None)])
def test_numero_brasileiro(texto, valor):
    assert para_numero(texto) == valor


# ---------- e se a IA errar? ----------

def test_todo_preco_alterado_e_bloqueado(bruto, paginas):
    """Troca o primeiro dígito de cada um dos preços, um por vez."""
    for i in range(len(precos(bruto))):
        falso = copy.deepcopy(bruto)
        p, x = precos(falso)[i]
        x["impresso"] = str(int(x["impresso"][0]) % 9 + 1) + x["impresso"][1:]
        _, l = rodar(falso, paginas)
        assert l[p["codigo"], norm(x["acabamento"])].status == BLOQUEADO, (p["codigo"], x)


def test_todo_par_trocado_e_bloqueado(bruto, paginas):
    """Troca cada preço com o seguinte, inclusive entre produtos diferentes."""
    total = len(precos(bruto))
    for i in range(total - 1):
        falso = copy.deepcopy(bruto)
        (pa, a), (pb, b) = precos(falso)[i], precos(falso)[i + 1]
        if a["impresso"] == b["impresso"]:
            continue
        a["impresso"], b["impresso"] = b["impresso"], a["impresso"]
        _, l = rodar(falso, paginas)
        assert BLOQUEADO in {l[pa["codigo"], norm(a["acabamento"])].status, l[pb["codigo"], norm(b["acabamento"])].status}, (pa["codigo"], a, b)


def test_produto_esquecido_aparece_na_conferencia(bruto, paginas):
    for i in range(len(bruto["produtos"])):
        falso = copy.deepcopy(bruto)
        sumiu = falso["produtos"].pop(i)
        r, _ = rodar(falso, paginas)
        faltas = sum("não entrou na planilha" in p.motivo for p in r.pendencias)
        assert faltas >= 1, sumiu["codigo"]


def test_ia_que_conserta_o_preco_sozinha_e_barrada(bruto, paginas):
    falso = copy.deepcopy(bruto)
    next(x for p, x in precos(falso) if x["impresso"] == "1.389,00")["impresso"] = "13.890,00"
    _, l = rodar(falso, paginas)
    assert l["JAT-02", "grade2"].status == BLOQUEADO


def test_errata_inventada_nao_e_aplicada(bruto, paginas):
    falso = copy.deepcopy(bruto)
    falso["correcoes"][0]["valor"] = "5.000,00"
    r, l = rodar(falso, paginas)
    assert l["CAM-01", "couro"].preco == 7490
    assert any(p.tipo == "Decidir" and "CAM-01" in p.item for p in r.pendencias)
