# P59 — Teste de códigos de barras

Status: Entregue em produção em 05/12/2026 no commit `d5a0921ffee1f174f6f9dccddeeb9e79079274b7`.

## Acesso e comportamento

Menu → Estoque e compras → Testar código de barras, ou pelo atalho no cabeçalho de Mercado Livre Full. Rota autenticada: `/barcode-test`.

- Câmera traseira preferencial; Code 128, Code 39/93, EAN, UPC, ITF e Codabar. Inicia somente por ação do usuário e para ao ler, cancelar, ocultar ou sair da tela.
- No APK instalado, que não declara permissão de câmera, o botão abre esta página no navegador do celular pelo plugin existente; pode ser necessário entrar no ERP no navegador. Não exige atualização do APK para acessar o atalho.
- Campo para leitor USB/Bluetooth com sufixo Enter ou entrada manual, identificados separadamente da câmera.
- Conteúdo tratado como texto, preservando zeros iniciais; comparação exata opcional com o código esperado.
- Até 10 leituras na memória da tela, sem gravação no servidor, com ação para limpar.
- Não altera produtos, estoque ou envios. Ler o código não certifica aceitação da etiqueta pelo Full.
- Mensagens para câmera ausente, bloqueada ou ocupada. Movimento breve no resultado, respeitando movimento reduzido.

## Validação

HML autenticado com conta QA, desktop e viewport móvel de 390 px: menu e atalho no Full, Enter, zeros e letras, comparação igual/diferente, histórico, limpeza e erro de câmera ausente. Aprovados 334 testes de backend, 105 de frontend, build e scan de segredos.

Teste automatizado decodifica fixture Code 128 gerada independentemente por ReportLab. Também cobre liberação da câmera, permissão concluída após sair, erro na prévia e abertura do navegador no aplicativo. O ambiente de QA não possui câmera física; enquadrar uma etiqueta real no celular não foi exercitado.

Deploy pelo wrapper oficial, com API/Nginx locais e HTML/bundles HTTPS do site e ERP aprovados. Chunk do leitor em produção: HTTP 200 e hash idêntico ao build validado, usando curl como o smoke oficial (a requisição por urllib recebeu 403).
