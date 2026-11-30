# Mercado Pago no Parts ERP

A integração é somente de leitura e consulta a conta Mercado Pago autorizada pelo administrador.

## Configuração

1. Crie ou selecione uma aplicação no painel de desenvolvedores do Mercado Pago e habilite OAuth para pagamentos.
2. Em **Configurações → Integrações → Mercado Pago**, copie a URL de retorno exibida e cadastre-a na aplicação. Em produção, ela deve ser `https://erp.goesautoparts.com.br/api/v1/integrations/mercadopago/callback`.
3. Cadastre o evento de webhook **payment** na aplicação para `https://erp.goesautoparts.com.br/api/v1/webhooks/mercadopago`. Copie a chave de assinatura gerada para o campo **Chave secreta do webhook** no ERP.
4. Informe Client ID e Client secret no ERP, salve e use **Conectar conta**. O Mercado Pago abrirá a tela oficial para você autorizar a conta. O token de acesso fica criptografado no servidor e não é exibido de volta.

Nunca coloque Client secret, token ou chave do webhook em chamado, documento versionado, captura de tela ou repositório.

## O que aparece

- Pagamentos encontrados na API: situação, meio de pagamento, valor bruto, valor líquido, tarifa, estorno e data prevista de liberação, conforme disponibilidade no Mercado Pago.
- Previsão agrupada por data de liberação.
- Extrato de liberações: créditos, débitos, saques e saldo disponível reportados pelo Mercado Pago, depois que o relatório assíncrono é processado.
- Último horário de sincronização. Webhooks atualizam mudanças de pagamentos; uma reconciliação periódica corrige eventos perdidos.

A tela atualiza a consulta a cada minuto. Pagamentos são conciliados periodicamente; isso não significa atualização instantânea do saldo bancário. Relatórios de liberações são assíncronos, então saldo e movimentações do extrato podem aparecer depois. Valores futuros são previsões do Mercado Pago, não confirmação de crédito na conta bancária. A API pode limitar tipos de movimentação ou histórico disponível.

A integração não cria cobranças, não movimenta dinheiro e não substitui conciliação contábil.
