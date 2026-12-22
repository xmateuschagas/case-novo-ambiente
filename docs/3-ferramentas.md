# 3. Ferramentas usadas

| Ferramenta | Para quê |
|---|---|
| Claude Opus 5.6 (Anthropic) | Leitura: transcreve as 5 páginas, inclusive a escaneada, para um formato fixo. Recebe imagem e texto já sem contatos |
| Python 3.10 | Todo o resto do protótipo |
| pdfplumber | Texto do PDF com a posição de cada palavra, para conferir o que a IA leu |
| RapidOCR | Segunda leitura da página escaneada, sem IA generativa e sem enviar dados para fora. Nos testes, confere se a tarja cobriu os contatos |
| pypdfium2 e Pillow | Imagem de cada página, com tarja sobre e-mail, telefone, CPF, CNPJ e nome do vendedor |
| Pydantic | Formato fixo que a resposta da IA precisa seguir |
| XlsxWriter | Planilha final, com fórmulas ligando a aba Conferir à aba Preços |
| pytest | Testes, incluindo erros injetados de propósito |
| Claude Code | Assistente de programação que usei no código, nos testes e nos textos |

**Uso da IA nesta leitura:** cerca de 50 segundos e US$ 0,31 para as 5 páginas (valor informado pelo Claude Code). As conferências e a planilha rodam localmente, sem custo por uso.
