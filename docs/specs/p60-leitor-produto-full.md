# P60 — Produto pela etiqueta Full

Status: Entregue em 05/12/2026, commit `9e124e7f52b7fe29b2b67863579f096a9bdf8ba5`, deploy e verificações públicas aprovados.

Leituras de câmera nativa e campo de entrada consultam código Full exato e exibem nome, SKU, foto quando disponível e acesso à ficha. Resultado vem antes dos controles e é trazido à área visível após a leitura. Histórico e comparação ficam recolhidos. Falhas, código desconhecido e múltiplos produtos têm estados próprios; respostas anteriores são descartadas.

A ficha tem campo somente de leitura Código Full e atualização do Mercado Livre. A sincronização respeita SKU de variação, não substitui GTIN e não altera estoque, preços ou anúncios. Paginação usa scroll_id.

Validação: 339 testes backend, 109 frontend, build, estrutura e scan de segredos; HML autenticado desktop e 390 px, leitura exata, identificação e ficha, com massa QA isolada. Produção: importação de 3 códigos, 3 vínculos, nenhum sem produto ou ambíguo; as 3 consultas resolveram produto. APK 1.23 existente carrega o ERP remoto e recebe esta atualização ao reabrir a tela.
