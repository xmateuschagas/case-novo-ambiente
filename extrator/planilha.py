"""Gera a planilha final. A aba Conferir alimenta a aba Preços por fórmula."""
from datetime import datetime, time
from pathlib import Path

import xlsxwriter

from .modelos import Tabela
from .regras import BLOQUEADO, CONFERIR, OK, SEM_PRECO, Resultado

VERDE, CINZA = "#1F4E4A", "#6B6B6B"


def gerar(destino: Path, t: Tabela, r: Resultado, info: dict) -> None:
    wb = xlsxwriter.Workbook(str(destino))
    base = {"font_name": "Arial", "font_size": 10, "valign": "top"}
    f = lambda **k: wb.add_format({**base, **k})
    cab = f(bold=True, font_color="white", bg_color=VERDE, text_wrap=True, valign="vcenter")
    txt, quebra, rec, num = f(), f(text_wrap=True), f(indent=1), f(align="center")
    cab_meio = f(bold=True, font_color="white", bg_color=VERDE, valign="vcenter", align="center")
    cab_dir = f(bold=True, font_color="white", bg_color=VERDE, text_wrap=True, valign="vcenter", align="right")
    din, dat = f(num_format='"R$" #,##0.00'), f(num_format="dd/mm/yyyy", align="left")
    entrada = f(bg_color="#FFF9DB", border=1, border_color="#D9C46A")
    entrada_din = f(bg_color="#FFF9DB", border=1, border_color="#D9C46A", num_format='"R$" #,##0.00')
    negrito, titulo, nota = f(bold=True), f(bold=True, font_size=14, font_color=VERDE), f(font_color=CINZA, text_wrap=True)

    ws, wc, wd, wr = (wb.add_worksheet(n) for n in ("Preços", "Conferir", "Condições", "Resumo"))

    def cabecalho(aba, colunas):
        for i, (nome, largura) in enumerate(colunas):
            aba.set_column(i, i, largura, txt)
            aba.write(0, i, nome, cab_dir if nome.startswith("Preço") else cab_meio if nome in ("Status", "Página") else cab)
        aba.set_row(0, 30)
        aba.freeze_panes(1, 0)

    # ---- Conferir ----
    cabecalho(wc, [("Tipo", 10), ("Item", 42), ("O que aconteceu", 52), ("Sugestão", 44), ("Página", 8),
                   ("Decisão", 14), ("Valor confirmado (R$)", 16), ("Quem conferiu", 18)])
    origem = {}  # linha da tabela -> linha da aba Conferir
    for i, p in enumerate(r.pendencias, start=1):
        wc.set_row(i, 42)
        for j, v in enumerate((p.tipo, p.item, p.motivo, p.sugestao, p.pagina)):
            wc.write(i, j, v, negrito if j == 0 else num if j == 4 else quebra)
        if p.tipo == "Decidir":
            wc.write_blank(i, 5, None, entrada)
            wc.data_validation(i, 5, i, 5, {"validate": "list", "source": ["Aprovado", "Reprovado"]})
            wc.write_blank(i, 6, None, entrada_din if p.pede_valor else txt)
            wc.write_blank(i, 7, None, entrada)
            for l in p.linhas:
                origem.setdefault(id(l), i + 1)
    n = len(r.pendencias) + 2
    wc.merge_range(n, 0, n, 3, "Preencha só as células amarelas. Nas linhas com valor, digite o preço confirmado: "
                   "ele entra sozinho na aba Preços. Linhas 'Ciência' já foram aplicadas.", nota)
    wc.set_row(n, 30)

    # ---- Preços ----
    cabecalho(ws, [("Código", 10), ("Produto", 25), ("Variação", 38), ("Preço (R$)", 15), ("Status", 13),
                   ("Válido até", 12), ("Preço depois (R$)", 15), ("Observação", 62), ("Medidas (cm)", 18),
                   ("Categoria", 28), ("Impresso no PDF", 13), ("Página", 8)])
    for i, l in enumerate(r.linhas, start=1):
        ref = origem.get(id(l))
        for j, v in ((0, l.codigo), (1, l.produto), (2, l.variacao), (8, l.medidas), (9, l.categoria), (10, l.impresso), (11, l.pagina)):
            ws.write(i, j, v, num if j == 11 else rec if j == 8 else txt)
        ws.write(i, 7, "; ".join(l.observacoes), quebra)
        if l.status == BLOQUEADO:
            ws.write_formula(i, 3, f'=IF(ISNUMBER(Conferir!$G${ref}),Conferir!$G${ref},"")', din, "")
            ws.write_formula(i, 4, f'=IF(ISNUMBER(Conferir!$G${ref}),"Confirmado","{BLOQUEADO}")', num, BLOQUEADO)
        else:
            ws.write(i, 3, l.preco, din)
            if l.status == CONFERIR:
                ws.write_formula(i, 4, f'=IF(Conferir!$F${ref}="Aprovado","Confirmado",IF(Conferir!$F${ref}="Reprovado","Reprovado","{CONFERIR}"))', num, CONFERIR)
            else:
                ws.write(i, 4, l.status, num)
        if l.valido_ate:
            ws.write_datetime(i, 5, datetime.combine(l.valido_ate, time()), dat)
        if l.preco_depois:
            ws.write(i, 6, l.preco_depois, din)
    fim = len(r.linhas)
    ws.autofilter(0, 0, fim, 11)
    ws.freeze_panes(1, 3)
    for status, cor in ((BLOQUEADO, "#F8D7DA"), ("Reprovado", "#F8D7DA"), (CONFERIR, "#FFF3CD"), ("Confirmado", "#D9EFE3"), (SEM_PRECO, "#EDEDED")):
        ws.conditional_format(1, 0, fim, 11, {"type": "formula", "criteria": f'=$E2="{status}"', "format": wb.add_format({"bg_color": cor})})

    # ---- Condições ----
    cabecalho(wd, [("Tema", 20), ("Condição", 100), ("Página", 8)])
    for i, c in enumerate(t.condicoes, start=1):
        for j, v in enumerate((c.tema, c.texto, c.pagina)):
            wd.write(i, j, v, num if j == 2 else quebra)

    # ---- Resumo ----
    wr.set_column(0, 0, 38, txt)
    wr.set_column(1, 1, 46, txt)
    wr.write(0, 0, f"{t.fornecedor} · tabela nº {t.numero}", titulo)
    faixa = f"'Preços'!$E$2:$E${fim + 1}"
    conta = lambda s: sum(l.status == s for l in r.linhas)
    abertas = sum(p.tipo == "Decidir" for p in r.pendencias)
    pend = f"Conferir!$A$2:$A${len(r.pendencias) + 1}", f"Conferir!$F$2:$F${len(r.pendencias) + 1}"
    linhas = [
        ("Vigência a partir de", t.vigencia_inicio and "/".join(reversed(t.vigencia_inicio.split("-"))), None),
        ("Substitui a tabela", t.substitui, None),
        (None, None, None),
        ("Linhas na aba Preços", f"=COUNTA('Preços'!$A$2:$A${fim + 1})", fim),
        ("Liberadas sem intervenção", f'=COUNTIF({faixa},"{OK}")', conta(OK)),
        ("Confirmadas por pessoa", f'=COUNTIF({faixa},"Confirmado")', 0),
        ("Esperando conferência", f'=COUNTIF({faixa},"{CONFERIR}")', conta(CONFERIR)),
        ("Bloqueadas", f'=COUNTIF({faixa},"{BLOQUEADO}")', conta(BLOQUEADO)),
        ("Sem preço na tabela", f'=COUNTIF({faixa},"{SEM_PRECO}")', conta(SEM_PRECO)),
        ("Decisões em aberto", f'=COUNTIFS({pend[0]},"Decidir",{pend[1]},"")' if r.pendencias else 0, abertas),
        ("Pronta para carga no sistema?", f'=IF(B12+B10+B9+COUNTIF({faixa},"Reprovado")=0,"Sim","Não")',
         "Não" if abertas else "Sim"),
        (None, None, None),
        ("Preços encontrados no PDF", r.precos_no_pdf, None),
        ("Preços do PDF usados na planilha", r.precos_usados, None),
        ("Páginas escaneadas", ", ".join(map(str, r.paginas_escaneadas)) or "nenhuma", None),
        (None, None, None),
        ("Arquivo lido", info["arquivo"], None),
        ("Impressão digital do arquivo (SHA-256)", info["sha256"][:16], None),
        ("Ocultado antes da IA", "não registrado" if "ocultados" not in info else
         ", ".join(f"{n} {t}" for t, n in info["ocultados"].items()) or "nada encontrado", None),
        ("Modelo de IA", info["modelo"], None),
        ("Data da leitura", info["data"], None),
    ]
    for i, (rotulo, valor, cache) in enumerate(linhas, start=2):
        if rotulo is None:
            continue
        wr.write(i, 0, rotulo, txt)
        esq = f(align="left", bold=rotulo.startswith(("Pronta", "Decisões")))
        if isinstance(valor, str) and valor.startswith("="):
            wr.write_formula(i, 1, valor, esq, cache)
        else:
            wr.write(i, 1, valor, esq)
    wr.write(24, 0, "A contagem de preços do PDF inclui valores riscados e os da errata.", f(font_color=CINZA))

    for aba in (ws, wc, wd, wr):
        aba.hide_gridlines(2)
        aba.set_landscape()
        aba.fit_to_pages(1, 0)
    ws.repeat_rows(0)
    wb.close()
