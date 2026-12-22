# 4. LGPD nesta automação

Preço de sofá não é dado pessoal. Mas a tabela chega com o contato do vendedor, a conferência registra quem aprovou e o discovery cronometra pessoas. É aí que a LGPD entra.

**Princípio usado:** para ler preço, a IA não precisa saber quem é o vendedor. Então ela não recebe esse dado (necessidade, art. 6º, III).

## Onde há dado pessoal

| Dado | Onde aparece | Tratamento |
|---|---|---|
| Nome, e-mail, telefone e CPF do vendedor | PDF e e-mail do fornecedor | Oculto antes da IA. O original fica só com a Novo Ambiente |
| CNPJ | PDF | Em geral identifica empresa, não pessoa. É oculto porque a IA não precisa dele e, no caso de empresário individual, ele leva a uma pessoa |
| Quem conferiu cada exceção | Aba Conferir | Necessário para a auditoria. Só nome ou login, com acesso restrito |
| Tempo e erro de quem digita | Medição do discovery | Medir o processo, não a pessoa: resultado agregado, sem nome, e explicado à equipe antes |

A tabela de preços também é informação comercial sigilosa. Isso não é LGPD, e sim contrato com o fornecedor, e pede o mesmo cuidado.

## O que o protótipo já faz

- **Oculta antes de enviar.** E-mail, telefone, CPF, CNPJ e nome depois de um rótulo ("Vendedora: ...") saem do texto e recebem tarja na imagem. O PDF original não é enviado. Vale também para página escaneada.
- **Registra sem repetir o dado.** O Resumo mostra "1 e-mail, 1 telefone, 1 CNPJ", nunca o valor.
- **Faz a conferência na própria máquina.** OCR, regras e planilha não enviam nada para fora.
- **Avisa se ocultar demais.** A conferência usa o PDF original: se uma tarja cobrisse um preço, ele apareceria como faltante.
- **Tem teste automático.** Os testes releem com OCR a imagem que vai para a IA e procuram os contatos, inclusive em folha escaneada torta.

**O que ainda passa:** nome solto no texto, sem rótulo, endereço e contato que o OCR não consiga ler. Com tabelas reais, eu revisaria uma amostra do que é enviado antes de ligar a automação.

## Antes de usar com fornecedor real

| Ponto | Situação | Quem decide |
|---|---|---|
| Papéis | A Novo Ambiente é controladora. O provedor de IA é operador e segue as instruções dela (art. 5º, VI e VII; art. 39) | Jurídico |
| Base legal | Minha proposta é legítimo interesse (art. 7º, IX), com o teste de equilíbrio registrado. Execução de contrato (inciso V) não encaixa bem, porque o contrato é com o fornecedor e não com o vendedor | Encarregado |
| Conta de IA | Conta comercial de API em nome da empresa. Conta pessoal tem outras regras de retenção e de uso para treino | TI |
| Transferência internacional | A Anthropic oferece armazenamento só nos Estados Unidos. Se for dado pessoal, a transferência precisa de um mecanismo do art. 33, como as cláusulas-padrão da ANPD (Resolução 19/2024). O contrato padrão de dados da Anthropic cita o GDPR, mas não o Brasil nem a LGPD | Jurídico |
| Retenção no provedor | Até 30 dias na API, com exceções como violação de política e exigência legal. O modelo usado exige essa retenção | TI e jurídico |
| Incidente | Se houver risco ou dano relevante, a comunicação à ANPD e aos titulares é em 3 dias úteis (art. 48; Resolução 15/2024). O contrato da Anthropic prevê avisar o cliente em até 48 horas | Encarregado e TI |
| Registro | Incluir esta automação no registro das operações de tratamento (art. 37) | Encarregado |

Ocultar os dados reduz bastante o peso da transferência internacional, mas não dispensa a análise, porque a ocultação automática pode falhar.

## Prazo de guarda proposto

| O que | Por quanto tempo | Por quê |
|---|---|---|
| PDF original | Enquanto a tabela valer, mais o prazo que o fiscal exigir | Provar o preço combinado |
| Leitura da IA e planilha | O mesmo do PDF | Auditoria |
| Nome de quem conferiu | 12 meses, depois só o total | Auditoria recente e indicadores |
| Imagens enviadas à IA | Não são gravadas em disco | Não há uso depois da leitura |

São pontos de partida para o encarregado ajustar.

## Se o projeto crescer

- **Agente que consulta dados da empresa (MCP ou RAG):** acesso só de leitura, com a permissão de quem pergunta, e registro de cada consulta. Um agente não pode mostrar ao vendedor o que o sistema não mostraria.
- **WhatsApp ou dados de cliente:** muda o risco. Eu refaria a análise e avaliaria com o encarregado um relatório de impacto (art. 38) antes de começar.

## Fontes, consultadas em 22/12/2026

- [LGPD, Lei 13.709/2018](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm)
- [Fim do prazo para as cláusulas-padrão da Resolução CD/ANPD 19/2024 (Mayer Brown)](https://www.mayerbrown.com/pt/insights/publications/2025/08/end-of-grace-period-implementation-of-brazils-standard-contractual-clauses-in-international-transfers-of-personal-data)
- [Comunicação de incidente, Resolução CD/ANPD 15/2024 (Mattos Filho)](https://www.mattosfilho.com.br/unico/regulamento-incidente-seguranca/)
- [Onde os dados ficam (Anthropic)](https://platform.claude.com/docs/en/manage-claude/data-residency)
- [Retenção na API (Anthropic)](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention) e [exceções](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data)
- [Contrato de tratamento de dados (Anthropic)](https://www.anthropic.com/legal/data-processing-addendum)

Este documento é uma proposta técnica para o encarregado e o jurídico validarem, não um parecer.
