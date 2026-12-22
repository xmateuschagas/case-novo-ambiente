# Tabela de preços em PDF para planilha conferida

Protótipo do case de Analista de IA e Automação de Processos da Novo Ambiente.

**A IA lê, o código confere e a pessoa decide.** O programa recebe o PDF do fornecedor e gera uma planilha com produto, variação e preço. O que é duvidoso fica separado, com motivo e página.

## Resultado no PDF de exemplo

| | |
|---|---|
| Linhas geradas (código × variação) | 104 |
| Liberadas sem intervenção | 93 |
| Sem preço na própria tabela (traço ou "sob consulta") | 4 |
| Esperando uma pessoa | 7 linhas, em **2 decisões** |

As duas decisões:

1. **Sofá Jatobá 3 lugares, Grade 2.** O PDF diz R$ 1.389,00, menos que a Grade 1 (R$ 12.950,00). Parece faltar um dígito (R$ 13.890,00), mas o programa não corrige sozinho: bloqueia e pede confirmação ao fornecedor.
2. **Página 5.** É uma imagem escaneada. IA e OCR leram os mesmos 6 preços, e falta o visto de uma pessoa.

Resolvido sem intervenção: errata da poltrona Cambará, promoção com prazo da banqueta Alecrim, fim de linha do Travertino, preço sem centavos (`2.350`), sofá Ipê dividido entre duas páginas e página em duas colunas.

Planilha: [`saida/precos_oficinamodelomoveis_27.xlsx`](saida/precos_oficinamodelomoveis_27.xlsx)

## Dados pessoais

Antes de chamar a IA, o programa oculta e-mail, telefone, CPF, CNPJ e nome do vendedor, no texto e na imagem. O PDF original não é enviado. Neste arquivo foram 1 e-mail, 1 telefone e 1 CNPJ. O que falta aprovar antes de usar com fornecedor real está em [LGPD](docs/4-lgpd.md).

## Como rodar

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Sem IA, reaproveitando a leitura já salva (não precisa de chave):

```bash
.venv/bin/python -m extrator entrada/Case_IA_Tabela_de_Precos_Exemplo.pdf --leitura saida/precos_oficinamodelomoveis_27_leitura_ia.json
```

Com IA, do zero:

```bash
.venv/bin/python -m extrator entrada/Case_IA_Tabela_de_Precos_Exemplo.pdf
```

A leitura com IA usa a API da Anthropic (`ant auth login` ou a variável `ANTHROPIC_API_KEY`; [instalação do `ant`](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)) ou, com `--motor cli`, o Claude Code já logado na máquina.

## Como funciona

| Arquivo | Papel |
|---|---|
| `extrator/modelos.py` | Formato fixo que a IA precisa devolver |
| `extrator/privacidade.py` | Oculta contatos e documentos antes do envio. Sem IA |
| `extrator/ia.py` | Instruções e chamada da IA |
| `extrator/leitura.py` | Lê o PDF sem IA (texto ou OCR) e procura cada preço no lugar certo |
| `extrator/regras.py` | Errata, promoção, preço fora do padrão, duplicidade. Sem IA |
| `extrator/planilha.py` | Planilha com as abas Preços, Conferir, Condições e Resumo |

Na aba **Conferir**, a pessoa preenche as células amarelas. O valor confirmado entra sozinho na aba Preços, e o Resumo passa a mostrar "Pronta para carga: Sim".

## Testes

```bash
.venv/bin/python -m pytest -q testes
```

Os testes comparam as 104 linhas com um gabarito e simulam falhas da IA: cada um dos 100 preços alterado, 98 pares de preços vizinhos trocados, cada um dos 24 códigos esquecido. Todas as falhas simuladas foram barradas.

Também releem com OCR a imagem que vai para a IA e procuram os contatos, inclusive em folha escaneada torta, e confirmam que nenhum preço foi coberto.

## Limites conhecidos

- Testado com um único PDF. Ele tem três layouts (grade, cartões em duas colunas e página escaneada), mas isso não garante o mesmo resultado com outros fornecedores.
- A leitura principal foi feita pelo Claude Code. O caminho pela API foi testado só com um servidor simulado.
- Um erro de digitação pequeno do próprio fornecedor (7.490 no lugar de 7.940) não é percebido sem errata. Comparar com a tabela anterior resolveria.
- A ocultação não pega nome solto sem rótulo, endereço nem contato que o OCR não consiga ler. Com tabelas reais, é preciso revisar uma amostra do que é enviado.
- A conferência de posição espera código do produto à esquerda ou acima do preço. Fora disso, o preço é bloqueado para uma pessoa olhar.

## Documentos

- [Apresentação (PDF)](apresentacao.pdf)
- [Discovery](docs/1-discovery.md)
- [Desenho da solução](docs/2-desenho-da-solucao.md)
- [Ferramentas](docs/3-ferramentas.md)
- [LGPD](docs/4-lgpd.md)
