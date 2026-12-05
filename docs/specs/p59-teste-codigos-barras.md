# P59 — Teste de códigos de barras

Status: Correção web implantada em 05/12/2026 no commit `51d1a0e174733f2c15ef022fb60635b5e70c3ad8`; APK 1.23 (versionCode 24) gerado e publicado. Instalação sobre o APK existente e leitura física da etiqueta ainda pendentes, sem aparelho conectado por ADB.

## Uso

Menu → Estoque e compras → Testar código de barras, ou atalho no Full. A rota autenticada é `/barcode-test`.

No APK 1.23, “Ler etiqueta” abre uma tela nativa do próprio aplicativo, obrigatoriamente horizontal. Usa CameraX com a câmera principal traseira em 1×, autofoco contínuo e medição automática no centro. Não abre navegador, app de câmera ou controles manuais de lente e zoom. Uma moldura horizontal indica onde posicionar o código. Dois quadros iguais confirmam a leitura antes de retornar o texto e formato ao ERP. A câmera é liberada ao ler, voltar ou colocar o aplicativo em segundo plano.

A permissão de câmera é solicitada ao iniciar a leitura. Negação e câmera indisponível têm mensagens de recuperação. O modelo ML Kit está incluído no APK; não depende de baixar um modelo para iniciar. São aceitos Code 128, Code 39/93, EAN, UPC, ITF e Codabar.

APKs antigos pedem a atualização 1.23; o leitor não sai para navegador. No acesso web, a prévia tem proporção horizontal 2,35:1 sem barras laterais, prioriza câmera traseira principal, pede foco contínuo e usa zoom normal quando essas capacidades existem.

O leitor externo USB/Bluetooth com Enter e a digitação continuam disponíveis. O texto preserva zeros iniciais, pode ser comparado exatamente com o esperado e mantém até 10 resultados somente na memória da tela. O teste não altera estoque, produtos ou envios e não certifica aceitação da etiqueta pelo Full.

## Artefato e verificações

APK 1.23, pacote `br.com.goesautoparts.erp`, versionCode 24, release sem debug. Assinatura v2 verificada e certificado idêntico ao APK 1.22 de referência, permitindo atualização sem trocar a identidade. SHA-256: `f86fad304c87ebe7778016ab79103a410f57f11a692af36d4dde47daa73669b7`.

Passaram build Android e 3 testes JUnit da confirmação entre quadros; 334 testes de backend e 108 de frontend; build web e scan de segredos. Testes frontend cobrem retorno nativo, cancelamento ao sair, resultado atrasado, APK antigo e seleção da câmera principal. HML autenticado revisado em desktop e 390 px, com entrada, comparação e erro de câmera ausente. Essas verificações não comprovam o foco ou a leitura física no celular.

Deploy pelo wrapper privado com API/Nginx e HTML/bundles HTTPS de ERP e site aprovados. Chunk do leitor publicado idêntico ao build validado. Publicação do APK pelo wrapper privado, com manifesto remoto e hash conferidos. A fila privada mantém o aceite físico pendente.
