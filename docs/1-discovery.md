# 1. Discovery: quem entrevistar e o que medir

Prazo proposto: uma semana. Antes das entrevistas, eu acompanharia uma tabela sendo digitada do começo ao fim. O que as pessoas fazem costuma ser diferente do que elas descrevem.

## A primeira pergunta

**O fornecedor consegue mandar a tabela em planilha?** Se os maiores mandarem, parte do problema acaba sem IA e sem custo. Eu faria essa pergunta aos fornecedores de maior volume antes de desenhar qualquer coisa.

## Quem entrevistar

| Quem | O que preciso descobrir |
|---|---|
| Quem digita e confere hoje | Passo a passo real, onde trava, o que confere de cabeça, que erros já viu, o que faz com errata e "sob consulta" |
| Compras | Quantos fornecedores, quem atrasa, quem muda o layout, quem responde rápido a uma dúvida de preço |
| Vendas e loja | O que acontece quando o preço está errado ou atrasado, e como descobrem |
| Financeiro ou precificação | Como o preço de custo vira preço de venda, onde entram IPI, frete, desconto à vista e margem |
| TI ou responsável pelo sistema | Em que formato o sistema aceita carga, quais campos são obrigatórios, como o produto é identificado |
| Encarregado de dados (DPO) ou jurídico | Que dado pode ir para um serviço de IA, por quanto tempo guardar, se há contrato com o provedor |
| Dois fornecedores (um grande, um pequeno) | Como a tabela é feita e se existe uma versão em planilha |
| Gestor da área | Qual resultado justifica o projeto e quem aprova um preço em dúvida |

## O que medir antes de automatizar

| Medida | Como medir | Para que serve |
|---|---|---|
| Volume | Tabelas por mês, fornecedores ativos, preços por tabela | Tamanho do ganho possível |
| Tempo de trabalho | Cronometrar 3 tabelas, separando digitar de conferir | Linha de base para comparar depois |
| Tempo de espera | Dias entre o e-mail do fornecedor e o preço no sistema | Mostra se o gargalo é digitação ou fila |
| Taxa de erro | Sortear 3 tabelas antigas e comparar 100 preços de cada com o sistema | Régua que a solução precisa superar |
| Custo do erro | Pedidos com preço corrigido, margem perdida e retrabalho nos últimos 6 meses | Define quanto vale investir em conferência |
| Formatos | Quantas tabelas têm texto, quantas são escaneadas, quantas mudaram de layout no ano | Diz onde a IA é necessária |
| Exceções | Quantas têm errata, promoção com prazo, "sob consulta", item fora de linha | Define as regras do sistema |

**Medir o processo, não a pessoa.** Antes de cronometrar, eu explicaria à equipe o motivo. O resultado sai agregado e sem nome. Além de ser o correto pela LGPD, é o que faz a pessoa mostrar os erros em vez de escondê-los.

## Como eu decidiria seguir

Ganho mensal = horas economizadas × custo da hora + custo dos erros evitados. Compara-se com o custo mensal de uso e manutenção.

Eu seguiria se as três respostas forem sim:

1. O ganho mensal paga o custo com folga.
2. Existe uma pessoa com nome e horário para decidir as exceções.
3. O sistema aceita carga por planilha ou integração. Sem isso, a digitação só muda de lugar.

## Perguntas que o PDF de exemplo já levantou

- O preço entra no sistema com ou sem os 5% de IPI?
- Tecido do cliente (Grade 1 + 8%) vira uma variação no cadastro ou é calculado na venda?
- Quem volta o preço da banqueta Alecrim para R$ 1.650,00 depois de 31/01/2027?
- Item "sob consulta" fica no cadastro sem preço ou fica de fora?
- Produto que estava na tabela 26 e sumiu da 27 saiu de linha ou foi esquecido?
