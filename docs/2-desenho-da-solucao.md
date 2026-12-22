# 2. Desenho da solução

**A IA lê, o código confere e a pessoa decide.** Nenhum preço chega ao sistema só porque a IA disse.

## Fluxo

| Etapa | Quem faz | O que acontece |
|---|---|---|
| 1. Receber | Código | O PDF chega por uma caixa de e-mail ou pasta única. Arquivo repetido é reconhecido e ignorado |
| 2. Ler | Código e **IA** | O código oculta contato e documento do vendedor. A IA recebe as páginas já sem isso e transcreve qualquer layout para um formato fixo: código, produto, variação, preço, correções e condições. Copia o preço como está impresso, sem corrigir |
| 3. Conferir a origem | Código | Procura cada preço de volta no PDF, no produto e na coluna certos. Também aponta preço do PDF que ficou de fora |
| 4. Aplicar regras | Código | Errata, promoção com prazo, fim de linha, preço fora do padrão entre as grades, duplicidade |
| 5. Decidir exceções | **Pessoa** | Vê só o que foi separado, com o motivo, a página e uma sugestão. Aprova, corrige ou pergunta ao fornecedor |
| 6. Carregar | Código | Só libera a carga quando não há decisão em aberto. Guarda o PDF, a leitura e quem aprovou |

O protótipo cobre as etapas 2 a 5. As etapas 1 e 6 dependem do que o discovery mostrar sobre e-mail e sistema.

## Por que a IA fica só na leitura

Ler formatos diferentes é o que não dá para programar um por um: cada fornecedor tem o seu, e o layout muda. Já somar, comparar e aplicar errata são regras. Em código, elas dão sempre o mesmo resultado, podem ser testadas e não custam por uso.

## O que vai para uma pessoa

| Situação | Tratamento |
|---|---|
| Preço fora do padrão (mais de 25% de diferença do esperado pelas outras grades) | Bloqueia. O preço fica vazio até alguém confirmar |
| Preço que a IA leu e não existe no PDF, ou está em outro produto | Bloqueia |
| Preço do PDF que não entrou na planilha | Pede inclusão |
| Página escaneada | Preenche, mas espera o visto. IA e OCR precisam concordar |
| Correção que não bate com nenhum item | Pede aplicação manual |
| Errata, promoção e fim de linha identificados com segurança | Aplica e avisa |

## Riscos e cuidados

- **Confirmar sem olhar.** Se a lista de exceções for longa, a pessoa aprova no automático. Por isso só vai para ela o que precisa de decisão, e eu mediria esse volume todo mês.
- **Dados pessoais e comerciais.** As tabelas vão para um provedor externo de IA, que guarda os dados nos Estados Unidos por até 30 dias. Contatos são ocultados antes do envio. O que falta aprovar com TI, jurídico e encarregado está em [LGPD](4-lgpd.md).
- **IA fora do ar.** O processo manual continua valendo. A planilha é a mesma nos dois casos.
- **Texto malicioso no PDF.** A IA não tem ferramentas nem acesso a sistemas, só devolve dados em formato fixo, e tudo passa pela conferência.

## Do protótipo à rotina

| Frente | Como eu faria |
|---|---|
| Orquestração | n8n, Make ou Power Automate (o que a empresa já usar) vigia a caixa de e-mail, chama este programa por API e avisa a pessoa quando há decisão. O aviso leva só o link, sem dado da tabela |
| Avaliação da IA | Um gabarito por fornecedor. Os testes rodam de novo a cada troca de modelo ou de instrução, e a mudança só entra se o acerto não cair |
| Monitoramento | Cada execução grava uma linha num banco: fornecedor, tempo, custo, exceções, quem decidiu. Um painel consulta por SQL e alerta quando uma leitura falha ou as exceções sobem |
| Custo | US$ 0,31 nesta leitura. Limite mensal na conta e alerta antes dele. Exemplo: 40 tabelas parecidas por mês dariam cerca de US$ 12. O volume real sai do discovery |
| Antes e depois | As mesmas medidas do discovery, todo mês: tempo de trabalho, dias de espera, taxa de erro |
| Treinamento | Cada pessoa resolve uma tabela real comigo ao lado. Acompanho o uso até ninguém precisar voltar ao processo antigo |

Se fizer sentido depois, um agente poderia responder "qual o preço da Grade 3 do Jatobá?" consultando essa base por MCP. Só valeria depois de os preços serem confiáveis, porque um agente rápido sobre dado errado só espalha o erro.

## O que falta para produção

1. Testar com tabelas reais de 5 a 10 fornecedores e medir o acerto por fornecedor.
2. Comparar com a tabela anterior. Pega o erro pequeno que passa pelo padrão entre grades, como 7.490 no lugar de 7.940.
3. Fechar os pontos de LGPD com o encarregado e o jurídico.
4. Ligar a entrada (e-mail) e a saída (sistema).
5. Trocar a aba Conferir por uma tela simples, se o volume justificar.
