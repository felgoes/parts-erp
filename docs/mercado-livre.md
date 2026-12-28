# Integração com Mercado Livre

## Fluxo

1. Um administrador inicia o OAuth pelo ERP.
2. Access e refresh tokens são armazenados criptografados.
3. O Mercado Livre envia uma notificação de pedido.
4. A API valida o formato e coloca a sincronização na fila Redis.
5. O worker consulta o pedido diretamente na API oficial.
6. O SKU do item é associado ao produto local.
7. Quando o pagamento está aprovado, o ERP cria/confirma uma fatura e baixa o estoque.
8. Quando a NF-e estiver autorizada, o worker consulta a nota por `order_id`, baixa XML/DANFE e os vincula à fatura.

Todas as operações usam IDs externos únicos e chaves de idempotência. Uma notificação repetida não gera outra venda nem outra baixa.

## Configuração do webhook

Cadastre a URL pública `https://erp.goesautoparts.com.br/api/v1/integrations/mercadolivre/webhook` no painel de desenvolvedores do Mercado Livre e habilite `orders_v2`, `shipments` e `invoices`. O tópico `shipments` carrega as mudanças de despacho, entrega e devolução; sem ele, essas mudanças só aparecem quando outra sincronização do pedido acontece.

Para estoque Full, habilite também **FBM Stock Operations** (`fbm_stock_operations`) na mesma
aplicação. O evento identifica a movimentação; o ERP consulta o saldo atual do inventário no
Mercado Livre e atualiza apenas o espelho do Full. A conferência automática a cada 30 minutos
recupera eventos não recebidos. As notificações de vendas continuam em `orders_v2`.

O host público `erp.goesautoparts.com.br` encaminha `/api/` para a API do ERP. A rota `/api/v1/integrations/mercadolivre/notifications` também é aceita para cadastros existentes.

## Decisões e limites

- A importação de catálogo atualiza a disponibilidade de cada anúncio, sem substituir o saldo do produto no ERP. O saldo operacional continua sendo escriturado pelos movimentos de estoque; unidades Full em transferência não desaparecem quando o disponível do anúncio muda. Novos produtos importados começam sem saldo até a entrada ou conciliação de estoque.

- O ERP não calcula tributos nem emite NF-e.
- A emissão continua no Faturador do Mercado Livre.
- O download fiscal depende da conta estar habilitada no Faturador e de a nota estar autorizada.
- Pedidos com SKU ausente ou desconhecido são importados com erro de conciliação e não baixam estoque silenciosamente.
- O acesso a dados reais exige credenciais e consentimento de uma conta vendedora.

## Endpoints oficiais usados

- OAuth: `/oauth/token`
- Identidade: `/users/me`
- Pedido: `/orders/{order_id}`
- Nota por venda: `/users/{seller_id}/invoices/orders/{order_id}`
- Documento fiscal: caminho `xml_location` ou `danfe_location` retornado pela consulta de nota

Documentação oficial: [gestão e consulta de notas fiscais](https://developers.mercadolivre.com.br/pt_br/obtendo-nota-fiscal), [pedidos](https://developers.mercadolivre.com.br/pt_br/gerenciamento-de-vendas) e [dados de faturação](https://developers.mercadolivre.com.br/pt_br/faturamento).


### Recuperação após indisponibilidade

As notificações do Mercado Livre são confirmadas com HTTP 200 depois de gravadas
no banco. Redis acelera a execução; se a fila estiver indisponível, o worker retoma
os recebimentos salvos. Uma atualização que chegar durante o processamento mantém
uma revisão pendente. Falhas usam espera crescente e não são descartadas ao atingir
o limite de tentativas de um job.

Ao iniciar e a cada dois minutos, o worker procura pedidos criados ou alterados
na API oficial. A primeira execução verifica 30 dias; as próximas usam o progresso
persistido, com sobreposição de duas horas e janelas diárias paginadas. A descoberta
só avança depois de persistir a janela inteira. A conclusão comercial é confirmada
separadamente pela caixa de entrada, reutilizando o fluxo de pedido/fatura/estoque.
A busca respeita a retenção da origem (até 12 meses); retomadas se limitam a 364 dias.
Uma página incompleta, inconsistente ou janela acima de 1000 resultados conserva a
pendência, sem marcar cobertura concluída.
