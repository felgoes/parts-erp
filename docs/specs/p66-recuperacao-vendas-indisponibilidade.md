# P66 — Recuperação de vendas após indisponibilidade

Status: Entregue em produção em 28/12/2026 no [commit 82c9324](https://github.com/felgoes/parts-erp/commit/82c9324ffa1d6cebac9b3fcb6193a58506f7a2ac).

## Comportamento entregue

- Notificações do Mercado Livre retornam HTTP 200 após persistir conta, tópico e recurso no banco. Redis acelera o processamento; indisponibilidade da fila não perde o recebimento salvo.
- Revisões independentes preservam atualizações recebidas durante o processamento. Uma concessão por recurso impede execução concorrente da mesma entrada. Falhas mantêm pendência e espera crescente, inclusive depois de esgotar tentativas de um job.
- O worker descobre pedidos criados ou alterados ao iniciar e a cada dois minutos, usando o cliente autenticado e o processamento comercial já existente. A caixa de entrada é varrida a cada 15 segundos.
- Descoberta inicial cobre 30 dias. Retomadas usam o marcador persistido com sobreposição de duas horas, janelas diárias e páginas de 50, dentro de 364 dias e da retenção da origem. O cursor só avança depois de persistir todas as páginas; confirmação comercial fica separada por entrada.
- Página inválida, repetida ou incompleta e janela acima de 1000 resultados interrompem o avanço, conservando o trabalho pendente. Esses casos exigem avaliar a cobertura ou reduzir a janela; não representam recuperação concluída.
- O fluxo canônico mantém um pedido, uma fatura e um efeito de estoque em repetições. A data da venda continua vindo da origem e timestamps operacionais usam UTC explícito.

## Verificação

383 testes de backend, 112 de frontend e build de produção aprovados. Casos específicos cobrem fila indisponível, erro de persistência, múltiplas páginas, interrupção, novas revisões, concessão vencida, concorrência entre sessões SQLite e repetição sem duplicar efeitos comerciais. Endpoint real validado com massa isolada de QA e limpeza ao final; publicação oficial com saúde local e HTTPS do site e ERP aprovados.
