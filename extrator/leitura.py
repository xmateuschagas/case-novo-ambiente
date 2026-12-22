"""Leitura do PDF sem IA: palavras com posição, para conferir o que a IA devolveu.

Página com texto usa o próprio texto do PDF. Página escaneada usa OCR local.
"""
import re
import statistics
import unicodedata
from dataclasses import dataclass
from functools import cached_property, lru_cache
from pathlib import Path

import pdfplumber

PRECO = re.compile(r"^\d{1,3}(?:\.\d{3})+(?:,\d{2})?$|^\d{1,3},\d{2}$")
ESCALA_OCR = 2.5


@dataclass
class Palavra:
    texto: str
    x0: float
    x1: float
    y: float       # centro vertical, já sem a inclinação da folha
    altura: float
    y_folha: float | None = None  # centro vertical na imagem original, quando a folha está torta

    @property
    def y_na_folha(self) -> float:
        return self.y if self.y_folha is None else self.y_folha

    @property
    def eh_preco(self) -> bool:
        return bool(PRECO.match(self.texto))


@dataclass
class Pagina:
    numero: int
    escaneada: bool
    palavras: list[Palavra]

    @property
    def precos(self) -> list[str]:
        return [p.texto for p in self.palavras if p.eh_preco]

    @cached_property
    def frases(self) -> list[Palavra]:
        return _frases(self.palavras)


@lru_cache(maxsize=None)
def norm(texto: str) -> str:
    """Compara textos sem acento, espaço, pontuação ou maiúscula."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", sem_acento.lower())


def _limpar(texto: str) -> str:
    texto = texto.replace("R$", "").strip()
    return texto.rstrip(".;:") if re.match(r"^\d", texto) else texto


def _palavras_ocr(caminho: Path, indice: int) -> list[Palavra]:
    import numpy as np
    import pypdfium2 as pdfium
    from rapidocr_onnxruntime import RapidOCR

    pdf = pdfium.PdfDocument(str(caminho))
    imagem = np.array(pdf[indice].render(scale=ESCALA_OCR).to_pil().convert("RGB"))
    achados, _ = RapidOCR()(imagem)
    if not achados:
        return []
    # A folha pode ter sido escaneada torta: mede a inclinação nas caixas mais largas e corrige.
    largas = sorted(achados, key=lambda a: a[0][1][0] - a[0][0][0], reverse=True)[:6]
    inclinacao = statistics.median((c[1][1] - c[0][1]) / (c[1][0] - c[0][0]) for c, _, _ in largas)
    palavras = []
    for caixa, texto, _ in achados:
        x0, x1 = caixa[0][0], caixa[1][0]
        y_folha = sum(ponto[1] for ponto in caixa) / 4
        y = y_folha - inclinacao * (x0 + x1) / 2
        altura = caixa[3][1] - caixa[0][1]
        palavras.append(Palavra(_limpar(texto), *(v / ESCALA_OCR for v in (x0, x1, y, altura, y_folha))))
    return palavras


def ler_paginas(caminho: Path) -> list[Pagina]:
    paginas = []
    with pdfplumber.open(caminho) as pdf:
        for i, pagina in enumerate(pdf.pages):
            escaneada = len(pagina.chars) < 20
            if escaneada:
                palavras = _palavras_ocr(caminho, i)
            else:
                palavras = [
                    Palavra(_limpar(p["text"]), p["x0"], p["x1"], (p["top"] + p["bottom"]) / 2, p["height"])
                    for p in pagina.extract_words()
                ]
            paginas.append(Pagina(i + 1, escaneada, [p for p in palavras if p.texto]))
    return paginas


# ---------- conferência pela posição na página ----------

def _mesma_linha(a: Palavra, b: Palavra) -> bool:
    return abs(a.y - b.y) <= 0.6 * max(a.altura, b.altura)


def _frases(palavras: list[Palavra]) -> list[Palavra]:
    """Junta palavras vizinhas da mesma linha: 'Grade' + '2' vira 'Grade 2'."""
    frases: list[Palavra] = []
    for p in sorted(palavras, key=lambda p: (round(p.y), p.x0)):
        u = frases[-1] if frases else None
        if u and _mesma_linha(u, p) and 0 <= p.x0 - u.x1 <= 0.45 * p.altura:
            frases[-1] = Palavra(f"{u.texto} {p.texto}", u.x0, p.x1, u.y, u.altura)
        else:
            frases.append(p)
    return frases


def _codigo_do_preco(preco: Palavra, palavras: list[Palavra], codigos: set[str]) -> str | None:
    """Código à esquerda ou acima do preço, na coluna mais próxima dele."""
    candidatos = [
        p for p in palavras
        if norm(p.texto) in codigos and p.x0 <= preco.x0 and (p.y <= preco.y or _mesma_linha(p, preco))
    ]
    if not candidatos:
        return None
    coluna = max(p.x0 for p in candidatos)
    return norm(max((p for p in candidatos if coluna - p.x0 < 15), key=lambda p: p.y).texto)


def _acabamento_confere(preco: Palavra, pagina: Pagina, acabamento: str, conhecidos: set[str], riscado: str | None) -> bool:
    alvo = norm(acabamento)
    # 1) rótulo à esquerda, na mesma linha, depois do preço anterior
    esquerda = sorted((p for p in pagina.palavras if p.x1 <= preco.x0 + 1 and _mesma_linha(p, preco)), key=lambda p: p.x0)
    trecho = ""
    for p in esquerda:
        if p.eh_preco and p.texto != riscado:
            trecho = ""
        elif not p.eh_preco:
            trecho += norm(p.texto)
    if trecho.endswith(alvo):
        return True
    # 2) cabeçalho acima, na mesma coluna
    acima = [
        f for f in pagina.frases
        if f.y < preco.y and f.x0 < preco.x1 and f.x1 > preco.x0 and norm(f.texto) in conhecidos
    ]
    return bool(acima) and norm(max(acima, key=lambda f: f.y).texto) == alvo


def conferir_no_pdf(pagina: Pagina, codigo: str, acabamento: str, impresso: str, riscado: str | None,
                    codigos: set[str], acabamentos: set[str]) -> str:
    """'ok', 'posicao' (o valor existe, mas não nesse produto/variação) ou 'ausente'."""
    ocorrencias = [p for p in pagina.palavras if p.texto == impresso]
    if not ocorrencias:
        return "ausente"
    for p in ocorrencias:
        if _codigo_do_preco(p, pagina.palavras, codigos) == norm(codigo) and \
                _acabamento_confere(p, pagina, acabamento, acabamentos, riscado):
            return "ok"
    return "posicao"


def mesma_linha_no_pdf(pagina: Pagina, codigo: str, valor: str) -> bool:
    return any(
        norm(c.texto) == norm(codigo) and _mesma_linha(c, v)
        for v in pagina.palavras if v.texto == valor for c in pagina.palavras
    )
