"""Oculta contatos e documentos antes de qualquer coisa sair para a IA.

Para ler preço, a IA não precisa saber quem é o vendedor. Então ela não recebe o PDF:
recebe uma imagem e o texto de cada página, já com e-mail, telefone, CPF, CNPJ e nome do
contato cobertos.
O registro guarda só a quantidade ocultada, nunca o valor.
"""
import base64
import io
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pypdfium2 as pdfium
from PIL import ImageDraw

from .leitura import Pagina, Palavra

ESCALA = 2.0
MAIUSCULA = "[A-ZÀ-Ü][A-Za-zÀ-ü]+"
PADROES = {
    "e-mail": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    # o CNPJ pode ter letras nas 12 primeiras posições, e o OCR às vezes cola o rótulo no número
    "CNPJ": re.compile(r"(?:(?<!\w)|(?<=CNPJ))[\dA-Z]{2}\.?[\dA-Z]{3}\.?[\dA-Z]{3}/[\dA-Z]{4}-?\d{2}(?!\d)"),
    "CPF": re.compile(r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)|(?:(?<=CPF)|(?<=CPF )|(?<=CPF: ))\d{11}(?!\d)"),
    "telefone": re.compile(r"(?<!\d)(?:\+?55\s?)?(?:\(\d{2}\)\s?9?\s?\d{4}[-.\s]?\d{4}|\d{2}\s?9?\d{4}-\d{4})(?!\d)"),
    # nome só é reconhecido depois de um rótulo; nome solto no texto passa
    "nome": re.compile(r"(?i:vendedora?|representante|contato|consultora?|gerente|atendente|respons[aá]vel)\s?:\s?"
                       rf"(?P<dado>{MAIUSCULA}(?:\s(?:d[aeo]s?\s)?{MAIUSCULA}){{0,4}})"),
}


@dataclass
class PaginaParaIA:
    numero: int
    imagem_png: str  # base64
    texto: str


def _linhas(palavras: list[Palavra]) -> list[list[Palavra]]:
    linhas: list[list[Palavra]] = []
    for p in sorted(palavras, key=lambda p: (p.y, p.x0)):
        if linhas and abs(linhas[-1][0].y - p.y) <= 0.4 * max(p.altura, linhas[-1][0].altura):
            linhas[-1].append(p)
        else:
            linhas.append([p])
    return [sorted(l, key=lambda p: p.x0) for l in linhas]


def _ocultar_linha(linha: list[Palavra]) -> tuple[str, list[Palavra], Counter]:
    """Devolve o texto sem os dados, as palavras a cobrir na imagem e quantos dados achou."""
    texto, limites = "", []
    for p in linha:
        inicio = len(texto)
        texto += p.texto + " "
        limites.append((inicio, len(texto) - 1, p))
    cobrir, achados, trechos = [], Counter(), []
    for tipo, padrao in PADROES.items():
        for m in padrao.finditer(texto):
            de, ate = m.span("dado" if "dado" in padrao.groupindex else 0)
            if any(de < f and ate > i for i, f, _ in trechos):
                continue
            achados[tipo] += 1
            trechos.append((de, ate, tipo))
            cobrir += [p for i, f, p in limites if i < ate and f > de]
    for i, f, tipo in sorted(trechos, reverse=True):
        texto = f"{texto[:i]}[{tipo} oculto]{texto[f:]}"
    return texto.strip(), cobrir, achados


def preparar(pdf: Path, paginas: list[Pagina]) -> tuple[list[PaginaParaIA], dict[str, int]]:
    documento, saida, total = pdfium.PdfDocument(str(pdf)), [], Counter()
    for pagina in paginas:
        imagem = documento[pagina.numero - 1].render(scale=ESCALA).to_pil().convert("RGB")
        desenho, textos = ImageDraw.Draw(imagem), []
        for linha in _linhas(pagina.palavras):
            texto, cobrir, achados = _ocultar_linha(linha)
            textos.append(texto)
            total += achados
            for p in cobrir:
                topo = p.y_na_folha - 0.8 * p.altura
                base = p.y_na_folha + 0.8 * p.altura
                desenho.rectangle([v * ESCALA for v in (p.x0 - 1, topo, p.x1 + 1, base)], fill="black")
        buffer = io.BytesIO()
        imagem.save(buffer, "PNG", optimize=True)
        saida.append(PaginaParaIA(pagina.numero, base64.standard_b64encode(buffer.getvalue()).decode(), "\n".join(textos)))
    return saida, dict(total)
