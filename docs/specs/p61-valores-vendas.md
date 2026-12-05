# P61 — Valores das vendas

Status: Entregue em 05/12/2026, commit `ef9ec106ba0577696afc16c585ccdfad6af5926b`, deploy e verificações locais/públicas aprovados.

O registro de venda apresenta bruto, tarifa, envio pago pelo vendedor, total descontado e líquido. Desconto no produto já aplicado ao preço e reembolso são informativos, sem nova dedução automática. Vendas e vendas recentes da Visão geral mostram bruto e líquido por registro; o painel mostra ambos no mesmo período.

Os cálculos usam Decimal no backend. A tarifa por unidade é multiplicada pela quantidade, sem somar novamente a tarifa do pagamento. O frete vem de senders[].cost do vendedor identificado. O total original gross_price já inclui todas as unidades. A liberação de dinheiro só é afirmada quando a plataforma informa o estado explicitamente; uma data passada não comprova disponibilidade.

Valor ausente, moeda divergente, estorno, divergência entre pedido/fatura ou envio compartilhado sem alocação confirmada deixam o líquido como “A confirmar”. Não há rateio presumido. O painel também não apresenta o total parcial como líquido confirmado. Vendas canceladas não compõem os totais de vendas confirmadas. O líquido da operação não representa lucro nem saldo disponível.

“Atualizar valores” consulta pedido e custos do envio na plataforma e atualiza somente os metadados financeiros; não cria venda, movimentação de estoque, pagamento ou estorno.

Validação: 355 testes backend, 111 frontend, build de produção, estrutura e scan de segredos; HML autenticado desktop e 390 px, registros completo/pendente, listagem e painel, com massa QA isolada removida. Conferência de composições e agregados em produção aprovada após atualização dos dados da plataforma; API/Nginx e HTTPS do site e ERP aprovados.

Fontes: [Pedidos](https://developers.mercadolivre.com.br/pt_br/gerenciamento-de-vendas), [provisões e cálculo](https://developers.mercadolivre.com.br/pt_br/gerenciamento-de-vendas/provisoes), [custos de envio](https://developers.mercadolivre.com.br/devcenter/gerenciamento-de-envios).
