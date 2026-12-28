# P68 — Backup após reconexão com o Google Drive

Status: Entregue em produção em 28/12/2026 no [commit 82c9324](https://github.com/felgoes/parts-erp/commit/82c9324ffa1d6cebac9b3fcb6193a58506f7a2ac).

## Comportamento entregue

Uma autorização válida, com acesso ao Drive confirmado, grava uma solicitação de backup no banco. O worker faz a cópia e o envio em segundo plano em até um minuto em condições normais. O callback retorna diretamente à seção Backups e reutiliza o access token recebido, eliminando uma renovação redundante.

A solicitação sobrevive ao reinício e não repete depois do sucesso. Reconectar solicita uma cópia mesmo com a política recorrente desligada; as próximas execuções obedecem à política salva. Falha de validação preserva a conexão anterior e não cria uma solicitação prematura. A trava de arquivo impede sobreposição entre execução manual e automática no mesmo servidor.

Falhas transitórias mantêm intervalo de 30 minutos. Depois de quatro tentativas, o ERP sonda o acesso sem criar novas cópias; ao confirmar o retorno do Google, solicita uma cópia. Autorização revogada continua exigindo reconexão.

## Verificação

Testes sintéticos de OAuth, validação recusada, reaproveitamento de token, solicitação persistida, reinício, política desligada, espera entre tentativas, quarta tentativa, deduplicação após sucesso e trava de execução aprovados. Aviso conferido no HML autenticado. Suite completa: 383 testes de backend, 112 de frontend e build aprovados; implantação oficial com verificações públicas e uma cópia da conexão restabelecida concluída em produção.
