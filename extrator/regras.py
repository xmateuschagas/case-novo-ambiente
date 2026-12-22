"""Regras de preço. Nada aqui usa IA: mesma entrada, mesma saída."""
import re
import statistics
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from .leitura import Pagina, conferir_no_pdf, mesma_linha_no_pdf, norm
from .modelos import Tabela

TOLERANCIA = 0.25  # desvio aceito em relação ao padrão entre grades da própria tabela

OK, CONFERIR, BLOQUEADO, SEM_PRECO = "OK", "Conferir", "Bloqueado", "Sem preço"


@dataclass
class Linha:
    codigo: str
    produto: str
    categoria: str
    configuracao: str | None
    acabamento: str
    variacao: str
    medidas: str | None
    pagina: int
    impresso: str | None
    riscado: str | None
    preco: float | None
    status: str = OK
    valido_ate: date | None = None
    preco_depois: float | None = None
    observacoes: list[str] = field(default_factory=list)


@dataclass
class Pendencia:
    tipo: str                 # "Decidir" ou "Ciência"
    item: str
    motivo: str
    sugestao: str
    pagina: int
    linhas: list[Linha]
    pede_valor: bool = False


@dataclass
class Resultado:
    linhas: list[Linha]
    pendencias: list[Pendencia]
    precos_no_pdf: int
    precos_usados: int
    paginas_escaneadas: list[int]


def para_numero(texto: str | None) -> float | None:
    """'1.389,00' -> 1389.0 e '2.350' -> 2350.0 (no Brasil, ponto separa milhar)."""
    if not texto or not re.fullmatch(r"\d{1,3}(\.\d{3})*(,\d{2})?", texto):
        return None
    return float(texto.replace(".", "").replace(",", "."))


def reais(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _data(texto: str | None) -> date | None:
    return date.fromisoformat(texto) if texto else None


def _nome(l: Linha) -> str:
    return f"{l.produto} ({l.codigo}), {l.variacao}"


def _montar_linhas(t: Tabela) -> list[Linha]:
    codigos_por_produto = Counter(norm(p.produto) for p in t.produtos)
    linhas = []
    for p in t.produtos:
        config = p.configuracao if p.configuracao and norm(p.configuracao) != "unica" else None
        if not config and codigos_por_produto[norm(p.produto)] > 1 and p.medidas:
            config = f"{p.medidas} cm"  # o que diferencia os códigos é o tamanho
        for x in p.precos:
            linhas.append(Linha(
                codigo=p.codigo, produto=p.produto, categoria=p.categoria, configuracao=config,
                acabamento=x.acabamento, variacao=" · ".join(filter(None, [config, x.acabamento])),
                medidas=p.medidas, pagina=p.pagina, impresso=x.impresso, riscado=x.riscado,
                preco=para_numero(x.impresso), valido_ate=_data(x.promocao_ate),
                status=OK if x.situacao == "preco" else SEM_PRECO,
                observacoes=[] if x.situacao == "preco" else
                ["Sob consulta" if x.situacao == "sob_consulta" else "Não oferecido nesta variação"],
            ))
    return linhas


def _bloquear(l: Linha, motivo: str, sugestao: str, pend: list[Pendencia]) -> None:
    if l.status == BLOQUEADO:
        return
    l.status, l.preco = BLOQUEADO, None
    l.observacoes.append(motivo)
    pend.append(Pendencia("Decidir", _nome(l), motivo, sugestao, l.pagina, [l], pede_valor=True))


def _conferir_origem(t: Tabela, linhas: list[Linha], paginas: dict[int, Pagina], pend: list[Pendencia]) -> tuple[int, int]:
    """Cada preço da IA precisa existir no PDF, no lugar certo, e nenhum preço do PDF pode sobrar."""
    codigos = {norm(p.codigo) for p in t.produtos}
    for l in linhas:
        if l.status == SEM_PRECO:
            continue
        pagina = paginas.get(l.pagina)
        nomes = {norm(x.acabamento) for p in t.produtos if p.pagina == l.pagina for x in p.precos}
        achado = conferir_no_pdf(pagina, l.codigo, l.acabamento, l.impresso or "", l.riscado, codigos, nomes) if pagina else "ausente"
        if l.preco is None or achado == "ausente":
            _bloquear(l, f"A IA leu '{l.impresso}', mas esse valor não foi encontrado na página {l.pagina}.",
                      "Abrir o PDF e digitar o valor correto.", pend)
        elif achado == "posicao":
            _bloquear(l, f"O valor {l.impresso} existe na página {l.pagina}, mas em outro produto ou variação.",
                      "Abrir o PDF e conferir a linha e a coluna.", pend)

    usados = Counter((l.pagina, v) for l in linhas for v in (l.impresso, l.riscado) if v)
    usados += Counter((c.pagina, c.valor) for c in t.correcoes if c.valor)
    no_pdf = Counter((n, v) for n, pg in paginas.items() for v in pg.precos)
    for (n, valor), vezes in (no_pdf - usados).items():
        pend.append(Pendencia("Decidir", f"Preço {valor} na página {n}", f"Está no PDF e não entrou na planilha ({vezes}x).",
                              "Abrir o PDF e incluir a linha que falta, se for um preço.", n, []))
    return sum(no_pdf.values()), sum((no_pdf & usados).values())


def _duplicadas(linhas: list[Linha], pend: list[Pendencia]) -> None:
    vezes = Counter((norm(l.codigo), norm(l.variacao)) for l in linhas)
    for l in linhas:
        if vezes[(norm(l.codigo), norm(l.variacao))] > 1:
            _bloquear(l, "Mesmo código e variação aparecem mais de uma vez.", "Escolher qual linha vale.", pend)


def _aplicar_correcoes(t: Tabela, linhas: list[Linha], paginas: dict[int, Pagina], pend: list[Pendencia]) -> None:
    for c in t.correcoes:
        alvos = [l for l in linhas if norm(l.codigo) == norm(c.codigo) and (not c.acabamento or norm(l.acabamento) == norm(c.acabamento))]
        valor, data = para_numero(c.valor), _data(c.data)
        confirmado = c.valor is None or (c.pagina in paginas and mesma_linha_no_pdf(paginas[c.pagina], c.codigo, c.valor))
        manual = Pendencia("Decidir", f"Correção de {c.codigo}", c.texto, "Aplicar a correção à mão.", c.pagina, [])

        if not alvos or not confirmado or (c.valor and len(alvos) != 1) or any(l.status == BLOQUEADO for l in alvos):
            pend.append(manual)
        elif c.tipo == "preco_corrigido" and valor:
            l = alvos[0]
            l.observacoes.append(f"Errata da página {c.pagina}: vale {reais(valor)}, e não {l.impresso}")
            pend.append(Pendencia("Ciência", _nome(l), c.texto, f"Já aplicado: {reais(valor)} no lugar de {l.impresso}.", c.pagina, [l]))
            l.preco, l.status = valor, OK  # vale também para item que estava 'sob consulta'
        elif c.tipo == "fim_de_linha" and data:
            for l in alvos:
                l.valido_ate = data
                l.observacoes.append(f"Sai de linha em {data:%d/%m/%Y}")
            pend.append(Pendencia("Ciência", _nome(alvos[0]), c.texto, "Já registrado em 'Válido até'.", c.pagina, alvos))
        elif c.tipo == "preco_futuro" and valor and data:
            l = alvos[0]
            if (l.valido_ate and l.valido_ate != data) or (l.riscado and para_numero(l.riscado) != valor):
                pend.append(manual)
                continue
            l.valido_ate, l.preco_depois = data, valor
            l.observacoes.append(f"Promoção até {data:%d/%m/%Y}; depois, {reais(valor)}")
            pend.append(Pendencia("Ciência", _nome(l), c.texto, "Já registrado em 'Válido até' e 'Preço depois'.", c.pagina, [l]))
        else:
            pend.append(manual)
    for l in linhas:  # promoção sem o preço seguinte na errata: usa o valor riscado
        if l.riscado and l.valido_ate and l.preco_depois is None:
            l.preco_depois = para_numero(l.riscado)


def _hipotese(preco: float, esperado: float) -> str:
    for fator, texto in ((10, "um dígito a menos"), (0.1, "um dígito a mais")):
        if abs(preco * fator / esperado - 1) < 0.10:
            return f"Hipótese: {texto}; {reais(preco * fator)} seguiria o padrão. Confirmar com o fornecedor."
    return "Confirmar com o fornecedor."


def _fora_do_padrao(t: Tabela, linhas: list[Linha], pend: list[Pendencia]) -> None:
    """Compara cada preço com o padrão entre grades da própria tabela."""
    grades = [norm(g) for g in t.grades]
    por_codigo: dict[str, dict[str, Linha]] = {}
    for l in linhas:
        if l.preco:
            por_codigo.setdefault(l.codigo, {})[norm(l.acabamento)] = l

    com_grades = {c: d for c, d in por_codigo.items() if len(set(d) & set(grades)) >= 3}
    razao = {}
    for g in grades:
        valores = [d[g].preco / d[grades[0]].preco for d in com_grades.values() if g in d and grades[0] in d]
        if valores:
            razao[g] = statistics.median(valores)

    for codigo, d in por_codigo.items():
        precos = {a: l.preco for a, l in d.items()}
        if codigo in com_grades:
            anterior = None
            for g in (g for g in grades if g in d and g in razao):
                esperado = statistics.median(precos[h] * razao[g] / razao[h] for h in precos if h != g and h in razao)
                if abs(precos[g] / esperado - 1) > TOLERANCIA:
                    _bloquear(d[g], f"{d[g].impresso} foge do padrão: pelas outras grades do mesmo item, o esperado é perto de {reais(round(esperado, -1))}.",
                              _hipotese(precos[g], esperado), pend)
                    continue
                if anterior and precos[g] < precos[anterior]:
                    _bloquear(d[g], f"{d[g].acabamento} está mais barata que {d[anterior].acabamento}.", "Confirmar com o fornecedor.", pend)
                    continue
                anterior = g
        elif len(precos) >= 3:
            for a, l in d.items():
                esperado = statistics.median(v for b, v in precos.items() if b != a)
                if not 0.5 <= precos[a] / esperado <= 2:
                    _bloquear(l, f"{l.impresso} está muito longe das outras variações do mesmo código.", _hipotese(precos[a], esperado), pend)


def _paginas_escaneadas(linhas: list[Linha], paginas: dict[int, Pagina], pend: list[Pendencia]) -> list[int]:
    escaneadas = [n for n, p in paginas.items() if p.escaneada]
    for n in escaneadas:
        alvo = [l for l in linhas if l.pagina == n and l.status == OK]
        for l in alvo:
            l.status = CONFERIR
            l.observacoes.append("Página escaneada: IA e OCR leram o mesmo valor")
        pend.append(Pendencia("Decidir", f"Página {n} inteira ({len(alvo)} preços)",
                              "A página é uma imagem. A IA e o OCR leram os mesmos valores, mas não há texto no PDF para confirmar.",
                              "Comparar os preços com a página e aprovar.", n, alvo))
    return escaneadas


def aplicar_regras(t: Tabela, lista: list[Pagina]) -> Resultado:
    paginas = {p.numero: p for p in lista}
    linhas, pend = _montar_linhas(t), []
    no_pdf, usados = _conferir_origem(t, linhas, paginas, pend)
    _duplicadas(linhas, pend)
    _aplicar_correcoes(t, linhas, paginas, pend)
    _fora_do_padrao(t, linhas, pend)
    escaneadas = _paginas_escaneadas(linhas, paginas, pend)
    if t.total_paginas != len(lista):
        pend.append(Pendencia("Decidir", "Páginas", f"O PDF tem {len(lista)} páginas e a tabela informa {t.total_paginas}.",
                              "Pedir o arquivo completo ao fornecedor.", len(lista), []))
    for l in linhas:
        if l.impresso and l.preco and "," not in l.impresso:
            l.observacoes.append(f"Impresso sem centavos ({l.impresso}); lido como {reais(l.preco)}")
    pend.sort(key=lambda p: p.tipo != "Decidir")
    return Resultado(linhas, pend, no_pdf, usados, escaneadas)
