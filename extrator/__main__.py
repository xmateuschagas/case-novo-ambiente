"""Uso:
  python -m extrator entrada/tabela.pdf                       lê com IA e gera a planilha
  python -m extrator entrada/tabela.pdf --leitura arq.json    refaz a planilha sem chamar a IA
"""
import argparse
import hashlib
import json
import os
import shutil
from datetime import datetime
from pathlib import Path

from .ia import ler_com_ia
from .leitura import ler_paginas, norm
from .modelos import Tabela
from .planilha import gerar
from .privacidade import preparar
from .regras import aplicar_regras


def main() -> None:
    ap = argparse.ArgumentParser(prog="extrator", description="Tabela de preços em PDF para planilha conferida")
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--motor", choices=["api", "cli"], help="api: SDK da Anthropic. cli: Claude Code. Padrão: api se houver chave")
    ap.add_argument("--leitura", type=Path, help="reaproveita uma leitura já feita pela IA")
    ap.add_argument("--saida", type=Path, default=Path("saida"))
    a = ap.parse_args()

    paginas = ler_paginas(a.pdf)
    sha = hashlib.sha256(a.pdf.read_bytes()).hexdigest()
    if a.leitura:
        leitura = json.loads(a.leitura.read_text())
        if leitura["sha256"] != sha:
            ap.error("essa leitura é de outro PDF")
    else:
        motor = a.motor or ("api" if os.environ.get("ANTHROPIC_API_KEY") or not shutil.which("claude") else "cli")
        para_ia, ocultados = preparar(a.pdf, paginas)
        print("Ocultado antes da IA: " + (", ".join(f"{n} {t}" for t, n in ocultados.items()) or "nada encontrado"))
        print(f"Lendo {a.pdf.name} com IA ({motor})...")
        leitura = {"arquivo": a.pdf.name, "sha256": sha, "data": f"{datetime.now():%d/%m/%Y %H:%M}",
                   "ocultados": ocultados, **ler_com_ia(para_ia, motor)}

    tabela = Tabela.model_validate(leitura["tabela"])
    nome = f"precos_{norm(tabela.fornecedor)}_{norm(tabela.numero or 'sem numero')}"
    a.saida.mkdir(parents=True, exist_ok=True)
    if not a.leitura:
        (a.saida / f"{nome}_leitura_ia.json").write_text(json.dumps(leitura, ensure_ascii=False, indent=1))

    r = aplicar_regras(tabela, paginas)
    destino = a.saida / f"{nome}.xlsx"
    gerar(destino, tabela, r, leitura)

    decidir = [p for p in r.pendencias if p.tipo == "Decidir"]
    print(f"{len(r.linhas)} linhas, {r.precos_usados} de {r.precos_no_pdf} preços do PDF localizados.")
    print(f"{len(decidir)} decisões para uma pessoa:")
    for p in decidir:
        print(f"  - {p.item}: {p.motivo} {p.sugestao}")
    print(f"Planilha: {destino}")


if __name__ == "__main__":
    main()
