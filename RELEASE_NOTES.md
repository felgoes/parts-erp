## 28/12/2026 — Atualização das integrações e do aplicativo

Componentes internos, autorizações de integração e abertura de documentos aprimorados. APK 1.24 publicado com a assinatura da versão anterior; após atualizar, ative novamente a digital no perfil. [Commit implantado](https://github.com/felgoes/parts-erp/commit/27102942dfb09b74682d35001c791de095902ec6). Testes, HML autenticado, migração e verificações locais e HTTPS do ERP e site aprovados. Instalação e biometria em aparelho real ainda precisam de validação.

## 28/12/2026 — Recuperação de vendas e backup após reconexão

O ERP retoma notificações pendentes e consulta pedidos do Mercado Livre após reiniciar, com reconciliação periódica para recuperar vendas feitas durante indisponibilidades. Reconectar o Google Drive solicita uma cópia automática em segundo plano; a política recorrente continua separada. Callback retorna à seção Backups. [Commit implantado](https://github.com/felgoes/parts-erp/commit/82c9324ffa1d6cebac9b3fcb6193a58506f7a2ac). Testes, HML autenticado, migração e verificações locais e públicas do site e ERP aprovados.

## 17/12/2026 — Vendas e estoque do Mercado Livre Full

Pedidos Full entram nas vendas mesmo com o estoque local zerado. A ficha do produto mostra o disponível no Full ao lado do saldo local, e a remessa permite registrar separação e retorno físico no livro de estoque. [Commit implantado](https://github.com/felgoes/parts-erp/commit/2b093fa630c03b7364f2ed0e18ee3c851733e093)

## 17/12/2026 — Push de perguntas do Mercado Livre

O Parts ERP pode avisar no Android quando chegar uma pergunta de anúncio que ainda precisa de resposta. Controle o alerta na categoria **Perguntas do Mercado Livre**, nas preferências de notificações. [Commit implantado](https://github.com/felgoes/parts-erp/commit/9db29d4c96e963f9b2fe86a231a1d0557fe4794d)

## 14/12/2026 — Manutenção de componentes internos

Componentes internos atualizados e diagnóstico de sincronização aprimorado. API, Nginx e verificações públicas do site e do ERP aprovados. [Commit implantado](https://github.com/felgoes/parts-erp/commit/8db994a2f8b53cdc6841e849934878810c4fbe49)

## 14/12/2026 — Últimas vendas em uma coluna

Na Visão geral, as vendas recentes aparecem uma abaixo da outra no desktop e no celular, com até seis vendas por página. [Commit implantado](https://github.com/felgoes/parts-erp/commit/a5598eef7549b40eaec4694f4114c003042ade31)

## 14/12/2026 — Visão geral sem as métricas do Mercado Livre

A tela inicial carrega o resumo do período sem consultar nem atualizar o bloco de desempenho do Mercado Livre. O filtro, o gráfico, as pendências, as vendas recentes e a composição financeira continuam disponíveis. API, Nginx e verificações HTTPS do ERP e do site aprovados. [Commit implantado](https://github.com/felgoes/parts-erp/commit/3ece8d0099285fa48c847da3e5a322ab0446382c)

## 05/12/2026 — Bruto, descontos e líquido nas vendas

O registro de venda ganhou a composição de valores: bruto, tarifas, frete do vendedor, total descontado e líquido. Listagem e Visão geral exibem bruto e líquido. Valores incompletos ou que exigem conciliação aparecem como “A confirmar”; líquido e dinheiro liberado têm indicações distintas. A consulta pode ser atualizada na própria venda. [Commit implantado](https://github.com/felgoes/parts-erp/commit/ef9ec106ba0577696afc16c585ccdfad6af5926b). Testes, HML em desktop/celular, conferência de composições e totais e verificações locais/públicas aprovados.

## 5 de dezembro de 2026 — leitor integrado no Android

## 05/12/2026 — Produto pela etiqueta Full

O resultado do leitor aparece no topo, com produto, SKU e código Full. A ficha do produto mostra os códigos importados do Mercado Livre e permite atualizá-los, sem alterar o estoque. Histórico e comparação ficam recolhidos. [Commit implantado](https://github.com/felgoes/parts-erp/commit/9e124e7f52b7fe29b2b67863579f096a9bdf8ba5).

- O APK 1.23 lê etiquetas dentro do aplicativo, em tela horizontal, com câmera traseira principal em 1× e foco automático, sem seletores de lente ou zoom. O resultado volta para a mesma tela do ERP. É necessário instalar a atualização do APK, assinada com a mesma chave do 1.22; versões antigas passam a pedir atualização em vez de abrir o navegador. A prévia web também ficou horizontal e prioriza a câmera principal. [Commit implantado · 51d1a0e](https://github.com/felgoes/parts-erp/commit/51d1a0e174733f2c15ef022fb60635b5e70c3ad8). Build Android, 3 testes nativos, 334 de backend, 108 de frontend, HML e saúde local/pública aprovados. Instalação e leitura física no aparelho ainda aguardam validação.

## 5 de dezembro de 2026 — teste de códigos de barras

- O menu Estoque e compras ganhou “Testar código de barras”, também acessível pelo Mercado Livre Full. Leia etiquetas pela câmera ou leitor USB/Bluetooth, veja o conteúdo completo e compare com o código esperado, sem alterar estoque ou envios. No Android instalado, o botão de câmera abre o leitor no navegador do celular. [Commit implantado · d5a0921](https://github.com/felgoes/parts-erp/commit/d5a0921ffee1f174f6f9dccddeeb9e79079274b7). HML em desktop e celular, 334 testes de backend, 105 de frontend, build e verificações locais e públicas aprovados. A leitura de uma etiqueta física no aparelho ainda não foi exercitada.

## 30 de novembro de 2026 — integração financeira Mercado Pago

- O Financeiro agora pode acompanhar, em modo somente leitura, pagamentos da conta Mercado Pago, tarifas, estornos, previsões de liberação e movimentações do relatório financeiro. A conexão usa OAuth, tokens criptografados, webhooks assinados e reconciliação periódica. A tela deixa claro quando a conta ainda não foi autorizada; consulte [a configuração do Mercado Pago](docs/mercado-pago.md). Valores de liberação são previsões, e o extrato depende do processamento assíncrono do Mercado Pago.

## 20 de novembro de 2026 — saldo preservado na importação de catálogo

- A importação de produtos do Mercado Livre atualiza a disponibilidade dos anúncios sem substituir o saldo operacional do ERP. Unidades Full em transferência e movimentos já escriturados são preservados; novos produtos aguardam entrada ou conciliação de estoque. [Commit implantado · d84ce0b](https://github.com/felgoes/parts-erp/commit/d84ce0ba99c06036a744c8ce94374c6b07124772). Testes de regressão, validação local de QA, build e verificações de API, Nginx e HTTPS do site e do ERP aprovados.

## 19 de novembro de 2026 — métricas do Mercado Livre e filtro Hoje

- A Visão geral mantém Este mês como padrão e inclui Hoje no fuso de São Paulo. O gráfico é seguido por Para resolver; Últimas vendas ocupa a largura total com seis pedidos por página. O bloco Mercado Livre apresenta métricas e ranking para o período, com atualização automática e manual, estados de disponibilidade e valores sujeitos à ocultação financeira. Implantado em produção no commit cb61b5a45b000db97cea0bcdce53f8cf5e19fddc; migração, API, Nginx e smokes HTTPS do site e do ERP aprovados.
- Correção da coleta de visitas: cada anúncio agora usa uma consulta individual, dias sem série só viram zero quando o total da origem confere com a soma diária, e a abertura tenta novamente quando a cobertura está parcial. Commit implantado em 19/11/2026: [23660056d1dafde489906ebe0c96fcc840b17b66](https://github.com/felgoes/parts-erp/commit/23660056d1dafde489906ebe0c96fcc840b17b66). API, Nginx e smokes HTTPS do site e do ERP aprovados.

## 13 de novembro de 2026 — estoque Mercado Livre Full

- O ERP ganhou uma área para acompanhar envios, saldo do Full e movimentações. O saldo é conferido a cada 30 minutos e pode ser atualizado por notificações FBM Stock Operations quando o tópico estiver habilitado no Mercado Livre. O estoque local/Flex fica separado. [Commit implantado · 4b68286](https://github.com/felgoes/parts-erp/commit/4b68286417e2d307ea0344aeb13e24677b0604b6)

## 11 de novembro de 2026 — eventos da Biblioteca no site

- A API aceita eventos de visualização de veículo e peça e cópia de referência, com IDs editoriais e origem de navegação permitidos. Implantado em 11/11/2026 no commit `48014a9`; health check do ERP e smoke público do site e do ERP aprovados.

## 8 de novembro de 2026 — emplacamentos no catálogo público

- O site pode mostrar os veículos mais emplacados por segmento com a competência e a fonte. O ERP atualiza a publicação em segundo plano. Implantado em 08/11/2026, com API, ERP e site verificados. [Commit implantado · d6e9562](https://github.com/felgoes/parts-erp/commit/d6e9562fb3ac80ffcb0d6173e35c51074a2f8879)

## 8 de novembro de 2026 — seletor de período da Visão geral

- Na Visão geral do celular, título e filtro de período ficam na mesma linha. O menu de períodos usa o verde do ERP para destacar a seleção e inclui os campos de datas personalizadas. Implantado em 08/11/2026, com API, ERP e site verificados. [Commit implantado · b26059f](https://github.com/felgoes/parts-erp/commit/b26059fe4eb46faa21599baa79c657b816aa9fd7)

## 8 de novembro de 2026 — cabeçalho da Visão geral

- A Visão geral mostra só o título e o filtro de período no cabeçalho da página. No desktop, o filtro fica à direita; no celular, logo abaixo do título. Implantado em 08/11/2026, com API, ERP e site verificados. [Commit implantado · ac2543c](https://github.com/felgoes/parts-erp/commit/ac2543c0d702128ffbb89558ce00e3a6c189bb54)

## 8 de novembro de 2026 — navegação e listas no celular

- Alertas e Assistente passaram para o rodapé. Estoque continua acessível pelo Menu. A marca fica centralizada no cabeçalho, que recolhe na descida e reaparece na subida. Os cartões continuam arredondados com margens menores, e as listas de Vendas, Mercado Livre e demais listas operacionais se ajustam à largura da tela. Implantado em 08/11/2026, com API, ERP e site verificados. [Commit implantado · 1b69f6f](https://github.com/felgoes/parts-erp/commit/1b69f6f88d9bd130619e75c509aa9a567a74907a)

## 8 de novembro de 2026 — contagens animadas na Visão geral

- Ao abrir a Visão geral, a receita líquida, as vendas confirmadas e os totais de pendências contam até o valor real. A contagem respeita a receita oculta e a preferência por movimento reduzido. Implantado em 08/11/2026, com API, ERP e site verificados. [Commit implantado · 26bb3fc](https://github.com/felgoes/parts-erp/commit/26bb3fc4155e5a668cf423c598557c5807d23615)

## 8 de novembro de 2026 — desenho ao abrir a Visão geral e a venda

- Um ponto percorre a curva do gráfico e revela o preenchimento. Na venda, as conexões e os checks concluídos se desenham em sequência. As duas animações recomeçam ao voltar à página e aguardam o conteúdo aparecer na tela. Implantado em 08/11/2026, com API, ERP e site verificados. [Commit implantado · 6b620b2](https://github.com/felgoes/parts-erp/commit/6b620b2c10bd844e9b944c4b191fd25895805153)

## 8 de novembro de 2026 — animações da Visão geral e da entrega

- O gráfico revela a linha e o preenchimento ao entrar na Visão geral. Ao abrir uma venda, as etapas de entrega ficam centralizadas e as concluídas acendem na ordem. O menu lateral do desktop e o menu aberto no celular voltaram ao verde clássico. Implantado em 08/11/2026, com API, ERP e site verificados. [Commit implantado · 66d9f47](https://github.com/felgoes/parts-erp/commit/66d9f47587501e829d75a175ff42d41a9df955dc)

## 8 de novembro de 2026 — registro de venda e gráfico da Visão geral

- O registro reúne itens, entrega, documentos e pós-venda numa página. Em pedidos online, a faixa de andamento entra em sequência com os detalhes; o mapa continua animado ao abrir o rastreio. A Visão geral ganhou um cartão de receita mais compacto e um gráfico separado, cujo traço se desenha a cada abertura. Implantado em 08/11/2026, com API, ERP e site verificados. [Commit implantado · bb7d633](https://github.com/felgoes/parts-erp/commit/bb7d633f01c84519b866ffbc8f31796569d26d60)

## 8 de novembro de 2026 — mapa de entrega e vendas do período

- O pedido online e a aba Entrega da venda mostram um mapa escuro com curvas animadas, última cidade informada e bandeira no destino. O traço pontilhado indica a ligação ilustrativa ao destino. No celular, a marca ficou à esquerda e o Assistente virou ícone ao lado do sino. Últimas vendas agora permite navegar por todas as vendas do período. Implantado em 08/11/2026, com API, ERP, site e mapa verificados. [Commit implantado · 436e886](https://github.com/felgoes/parts-erp/commit/436e886bd8fd39f453964c928243498ecfcd20e5)

## 8 de novembro de 2026 — destaque do menu no celular

- Ao abrir o Menu, só ele fica destacado na faixa inferior. Ao fechar, o destaque volta para a tela atual. Implantado em 08/11/2026, com verificações do ERP e do site aprovadas. [Commit implantado · b06471e](https://github.com/felgoes/parts-erp/commit/b06471e10aebedd4c075567998ded0246a231dba)

## 8 de novembro de 2026 — Visão geral e navegação no celular

- A Visão geral ganhou um gráfico diário interativo, cartões com entrada suave e atalhos para pendências e vendas recentes. No celular, Início, Vendas, Estoque e Menu ficam na faixa inferior. Implantado em 08/11/2026, com a API, o ERP e o site público verificados. [Commit implantado · 27fb0e4](https://github.com/felgoes/parts-erp/commit/27fb0e4fcb00fe1d8c703f1bcacde2d461204b74)

## 7 de novembro de 2026 — navegação, Vendas e Compras

- A Visão geral reúne receita líquida, atalhos para pendências e as duas últimas vendas. Vendas e compras abrem em páginas próprias, com retorno ao contexto da lista. Compras ganhou quatro grupos de status e uma seção para registrar recebimentos. O sino e a central abrem a venda vinculada ao aviso. Implantado em 07/11/2026, com as verificações públicas do ERP e do site aprovadas. [Commit implantado · 200e1be](https://github.com/felgoes/parts-erp/commit/200e1be1eaf057494e341f7ddd9a0639824295d2)

## 7 de novembro de 2026 — listagens responsivas do ERP

- O cartão de Receita líquida voltou ao verde escuro. Vendas recentes e Pedidos do Mercado Livre ganharam registros alinhados e ações de documentos identificadas. Faturas, Produtos, Clientes, Compras e Contas a pagar usam a largura disponível no celular. Implantado em 07/11/2026, com ERP e site respondendo HTTP 200 e arquivos do novo build conferidos. [Commit implantado · 03693c2](https://github.com/felgoes/parts-erp/commit/03693c2b1a72b636531fc9846eccf74ed6e54a58)

## 7 de novembro de 2026 — endereço de destino nos modais

- [Endereço reconhecido no formato atual do Mercado Livre · b7fe138](https://github.com/felgoes/parts-erp/commit/b7fe138414e74ca79ff624efd2af1fd3db2159e): o ERP passa a ler o endereço em destination.shipping_address e a mostrá-lo no resumo inicial das vendas. Implantado em produção em 07/11/2026; ERP e site responderam HTTP 200 com título e bundle esperados.

## 3 de novembro de 2026 — ajustes de alinhamento no celular

- [Marca centralizada e alertas alinhados no celular · e081960](https://github.com/felgoes/parts-erp/commit/e081960bebb917f6482012864b05e0daa65335d4): centralizamos a marca na barra e alinhamos o botão de alertas verticalmente. Implantado em produção em 03/11/2026; ERP e site responderam HTTP 200 com bundles carregados.


- [Atalho “Nova venda” removido da Visão geral · 1619b5b](https://github.com/felgoes/parts-erp/commit/1619b5b599202d555c3fe10ad7a17291c55e7d98): removemos essa ação rápida do painel inicial; a criação de vendas continua em Faturas de venda. Implantado em produção em 03/11/2026; ERP e site responderam HTTP 200 e os bundles carregaram.


- [Perfil do menu móvel alinhado · 72b4627](https://github.com/felgoes/parts-erp/commit/72b4627): no menu aberto, avatar, nome e função ficam organizados no rodapé, sem sobreposição, e a ação de sair permanece separada. Implantado em produção em 03/11/2026; site e ERP responderam HTTP 200 e os bundles carregaram.

- [Correção do recuo lateral no celular · 8d30e92](https://github.com/felgoes/parts-erp/commit/8d30e92): a preferência de navegação recolhida deixa de empurrar a tela principal para a direita quando o app abre em um aparelho estreito. Implantado em produção em 03/11/2026; site e ERP responderam HTTP 200 e os bundles carregaram.

- [Indicadores, filtros e listas responsivos · 77639e5](https://github.com/felgoes/parts-erp/commit/77639e5): corrigimos cortes de texto nos indicadores do painel, alinhamos os filtros de contas a pagar e reorganizamos os títulos em cartões para facilitar a leitura em telas estreitas. O resumo de compras também se ajusta a aparelhos compactos. Implantado em produção em 03/11/2026; site e ERP responderam HTTP 200 e os bundles carregaram.

## 2 de novembro de 2026 — leitura mais clara e anúncios atualizados ao abrir

- [Clareza visual, tipografia aberta e monitoramento de anúncios · f8e17b7](https://github.com/felgoes/parts-erp/commit/f8e17b7a0c753da6c1905dd301800c0f2f9934a5): telas, listas e navegação do ERP ficaram mais claras e compactas em desktop e celular. O app usa Source Sans 3, com licença SIL OFL 1.1. O painel de anúncios atualiza os dados ao ser aberto quando há uma conta do Mercado Livre conectada. Implantado em produção em 02/11/2026; os smoke checks públicos do site e do ERP responderam HTTP 200 e os bundles carregaram.

## 25 de outubro de 2026 — Frota separada entre carros e motos

- [Abas de Carros e Motos na Frota do Brasil · 469fd0c](https://github.com/felgoes/parts-erp/commit/469fd0c): a página Frota do Brasil deixou de misturar todas as categorias e agora abre em Carros, com uma aba própria para Motos e sem a opção “Todos”. Totais, rankings, gráficos, filtros, faixa etária e lista respeitam a aba escolhida. Em setembro de 2026, a base ficou separada em 96.855.529 carros e 39.402.533 motos, preservando Peugeot em Carros e Honda/Yamaha nos rankings de Motos. Como o arquivo oficial RENAVAM não traz o tipo do veículo, a classificação usa regras determinísticas e versionadas sobre a marca/modelo; os registros não reconhecidos como moto permanecem em Carros. A atualização reimportou o snapshot existente uma vez e só publicou os novos dados após validar o total nacional. Implantado em produção em 25/10/2026; site e ERP responderam HTTP 200.

## 25 de outubro de 2026 — Frota do Brasil em uma área própria

- [Frota do Brasil com rankings e filtros interativos · fbab961](https://github.com/felgoes/parts-erp/commit/fbab96186be2ef5729a53536ea5b08860304443b): a seção Análise agora separa os emplacamentos de Carros no Brasil da frota registrada em Frota do Brasil. A nova página apresenta totais, evolução, gráficos interativos por nacionalidade, marca, modelo, faixa etária e ano, filtros combináveis e uma lista paginada por marca/modelo/ano; clicar em um gráfico aplica o recorte e marcas fora do Top 20, como Peugeot, podem ser encontradas na lista completa. A importação mensal do arquivo oficial RENAVAM roda automaticamente, publica o snapshot de forma atômica e avisa por push e banner verde quando há nova competência. A carga inicial de setembro de 2026 foi validada em produção com 22.776.247 linhas, 200.935 agregados, 136.258.062 veículos e 706.850 Peugeot. A publicação corrigiu também a consolidação de nomes com diferença apenas de maiúsculas/minúsculas. Implantado em produção em 25/10/2026; os smoke checks públicos do site e do ERP responderam HTTP 200.

## 24 de outubro de 2026 — todas as marcas no catálogo automotivo

- [Pesquisa completa de marcas em Carros no Brasil · c8423a7](https://github.com/felgoes/parts-erp/commit/c8423a7): o seletor de marca agora usa o catálogo completo da FIPE API BRASIL, não apenas as marcas presentes no Top 20 de emplacamentos. Uma marca fora do ranking, como Peugeot, é reconhecida e mostra suas famílias e versões disponíveis, com aviso explícito de que não há volume publicado naquela competência. O Top 20 continua sendo a única fonte de números de emplacamento, portanto nenhum volume foi estimado. Catálogo e ranking usam cache para preservar a cota gratuita. Implantado em produção em 24/10/2026; site e ERP responderam HTTP 200.

## 24 de outubro de 2026 — rankings automotivos e configurações organizadas

- [Carros no Brasil e configuração única de IA · f0d0d66](https://github.com/felgoes/parts-erp/commit/f0d0d66): a área Análise ganhou a página Carros no Brasil, com Top 20 de emplacamentos da Fenabrave via API gratuita FIPE API BRASIL, rankings de modelos, marcas e nacionalidade, fonte e competência visíveis, atualização em cache e acompanhamento da publicação oficial de frota RENAVAM/SENATRAN. Os estudos novos agora usam o mesmo conector criptografado de IA já configurado para o assistente, sem permitir que a IA altere números ou decisões. Configurações foi dividida em páginas de visão geral, identidade, empresa, fiscal, estudo, importação, documentos, aparência, backups e IA. Implantado em produção em 24/10/2026; site e ERP responderam HTTP 200. A API pública sem chave tem cota de 5 consultas diárias e o ranking de frota só aparece após a importação mensal da publicação oficial.

## 24 de outubro de 2026 — cadastro da empresa e estudos por marca

- [Cadastro empresarial e estudos orientados a mercado · ac18ed9](https://github.com/felgoes/parts-erp/commit/ac18ed96da8f9af0ed4c870ad436025c3b9a9372): Configurações agora reúne os dados fiscais, operacionais, comerciais e de importação da empresa em um perfil versionado. O Cartão CNPJ é lido localmente, com revisão de diferenças e sem persistir o documento; estudos de mercado podem partir apenas da marca ou da nacionalidade, preservam o snapshot das premissas e abrem em páginas próprias de criação, lista e detalhe. A seção Carros no Brasil separa emplacamentos de frota registrada e só publica dados importados de fontes validadas. A busca de fornecedores na China permanece explicitamente indisponível enquanto não houver API licenciada e base fiscal configurada, sem criar fornecedores, preços ou alíquotas. Implantado em produção em 24/10/2026; Cloudflare Tunnel preservado e smoke checks do site e do ERP responderam HTTP 200 com conteúdo e bundles esperados.

## 24 de outubro de 2026 — endereço de destino e rastreio mais legível

- [Endereço de destino e histórico de rastreio agrupado · 490e932](https://github.com/felgoes/parts-erp/commit/490e932a051ebd4c6f4dcb9b139ecf29af839cac): os modais de rastreio das vendas e dos pedidos do Mercado Livre agora mostram o endereço de destino informado pelo Mercado Envios. Atualizações consecutivas do mesmo status aparecem em uma única etapa, com a contagem de alterações e os substatus disponíveis ao expandir. O modal continua acessível quando o Mercado Livre está temporariamente indisponível. Implantado em produção em 24/10/2026; os smoke checks públicos do site e do ERP responderam HTTP 200.

## 24 de outubro de 2026 — sensor BYD com aplicações e fotos no catálogo

- [Compatibilidade do sensor BYD e imagens do catálogo · 88986c0](https://github.com/felgoes/parts-erp/commit/88986c0c0885874119023726dcd7c2efa9e2f12b): o Sensor de Estacionamento BYD preto agora apresenta 13 aplicações veiculares no ERP e na ficha pública, com faixas de ano para os modelos compatíveis e orientação para confirmar a versão pelo VIN ou código original. A listagem mantém o preço de R$ 119,90 e as três fotos, corrige o roteamento das imagens pelo proxy e versão as URLs locais para evitar cache antigo. Implantado em produção em 24/10/2026; os smoke checks públicos do site e do ERP responderam HTTP 200.

## 23 de outubro de 2026 — estudos de mercado para autopeças

- [Estudos de mercado para autopeças · 1c2e84e](https://github.com/felgoes/parts-erp/commit/1c2e84e4607e60e9c91752c1ecb1d8e8e5b9d56c): pesquisa anúncios comparáveis do Mercado Livre considerando OEM e aplicação veicular; mostra compatibilidade, faixa de preços, estoque, vendas, custo e margens com as premissas visíveis. Os estudos ficam no histórico e podem iniciar um rascunho de compra. Implantado em produção em 23/10/2026; os smoke checks públicos do site e do ERP responderam HTTP 200, incluindo os bundles JavaScript. A integração Mercado Livre precisa estar conectada para consultar anúncios.

# Notas de atualização — Parts ERP

## 21 de outubro de 2026 — substatus de despacho na fila de envios

- [Pacotes em lista de despacho deixam a fila de vendas a enviar · 4743651](https://github.com/felgoes/parts-erp/commit/47436519cd2d420aa1f204b0254435b9d4cf1ff3): o ERP reconhece `in_pickup_list` e `authorized_by_carrier` como etapas posteriores à preparação, apresenta os substatus em português e não mantém esses pacotes na fila de despacho. Implantado em produção em 21/10/2026; os smoke checks públicos do site e do ERP responderam HTTP 200.
- [Histórico do pacote evita retorno à fila de despacho · a5de7f6](https://github.com/felgoes/parts-erp/commit/a5de7f64bc172e4b1a9c6abd3c3f0d208be8a401): a Visão geral e as filas de venda agora consideram o avanço já registrado no histórico, mesmo se o substatus atual voltar a Pronto para envio. Implantado em produção em 21/10/2026; os smoke checks públicos do site e do ERP responderam HTTP 200.

## 20 de outubro de 2026 — rastreio sem alertas repetidos e exclusão individual

- [Marcos de despacho e entrega com histórico mais limpo · 81e89f4](https://github.com/felgoes/parts-erp/commit/81e89f4): para pedidos do Mercado Livre, atualizações normais durante o transporte deixam de gerar alertas repetidos. O ERP avisa no início do despacho e na entrega/finalização; cancelamentos, atrasos, devoluções e não entregas continuam exigindo atenção. O mapeamento segue os [status oficiais de envios](https://developers.mercadolivre.com.br/pt_br/registre-o-seu-aplicativo/gerenciamento-de-envios) e [status de pedidos e rastreamento](https://developers.mercadolivre.com.br/pt_br/gerenciamento-de-vendas/status-de-pedidos-rastreamento).
- A central e o menu de alertas permitem excluir uma notificação para o próprio usuário. A notificação original continua preservada para os demais usuários e integrações, incluindo backups.

## 20 de outubro de 2026 — alertas de pedidos do Mercado Livre consolidados

- [Dois marcos por venda e eventos importantes preservados · d5d87b6](https://github.com/felgoes/parts-erp/commit/d5d87b67ab7bad7433a9318a6070c50fb18b9dc8): cada pedido gera “Venda confirmada” uma vez e “Pronto para envio” somente quando NF-e e etiqueta estão disponíveis, com atalhos para abrir o pedido e os documentos. Repetições do webhook não duplicam os marcos; cancelamentos, reclamações, problemas no envio, backups e alertas de sistema continuam separados.

## 20 de outubro de 2026 — cartão financeiro sem linhas decorativas

- [Fundo contínuo no resumo financeiro · 17eb46e](https://github.com/felgoes/parts-erp/commit/17eb46e): removemos as linhas horizontais quase invisíveis que apareciam como recortes no fundo verde do cartão. O visual agora fica uniforme sem alterar os valores, o olho ou o acesso à análise.

## 20 de outubro de 2026 — resumo financeiro com valores ocultáveis

- [Ocultação persistente dos valores do resumo financeiro · 51615ea](https://github.com/felgoes/parts-erp/commit/51615ea): o cartão de Resumo financeiro ganhou um olho ao lado de “Abrir análise” para esconder ou mostrar os valores. A escolha fica salva por usuário e continua valendo depois de sair e entrar novamente no ERP.

## 20 de outubro de 2026 — aplicações veiculares dos anúncios

- [Compatibilidades reais do Mercado Livre no catálogo · 12d2638](https://github.com/felgoes/parts-erp/commit/12d2638): a sincronização agora lê a lista de veículos compatíveis do anúncio e grava marca, modelo, ano, motor e versão no produto. A busca pública também encontra peças por essa aplicação, como “Tiggo 3X 1.0”.
- A carga inicial preencheu 77 aplicações no bico injetor, 23 na bobina, 15 no kit de membrana e 89 no sensor de temperatura, mantendo as aplicações vinculadas aos anúncios de origem.

## 20 de outubro de 2026 — galerias completas dos anúncios

- [Fotos dos anúncios dentro do produto · b566105](https://github.com/felgoes/parts-erp/commit/b566105): as sincronizações do Mercado Livre agora levam todas as fotos do anúncio para a galeria do produto no ERP, preservando as imagens enviadas diretamente ao cadastro. A atualização também encontrou 21 fotos nos quatro anúncios existentes e as vinculou aos produtos sem duplicar registros. Fotos enviadas pelo ERP deixam de ser reduzidas para 1600 px e mantêm as dimensões originais dentro do limite de segurança de 25 megapixels.

## 20 de outubro de 2026 — listagem de estoque restaurada

- [Produtos voltam a aparecer em Produtos e estoque · a09407e](https://github.com/felgoes/parts-erp/commit/a09407e61eca8c7559441323047635299ded26d7): a API recusava a resposta quando peças importadas tinham os atributos técnicos gravados no formato antigo, e a tela ficava vazia sem mostrar o erro. O formato foi normalizado para todos os registros existentes e os novos cadastros passaram a usar somente o formato atual. Nenhum produto ou saldo foi removido; os cinco itens de produção foram conferidos após o deploy, com as chamadas de estoque respondendo HTTP 200.

## 18 de outubro de 2026 — catálogo público apenas com produtos

- [Filtro de peças no catálogo · d873612](https://github.com/felgoes/parts-erp/commit/d873612bb15cd8f18398336a90ebf559090e527e): o site passa a mostrar somente itens ativos classificados como produtos. Itens de almoxarifado continuam disponíveis no ERP, mas não aparecem no catálogo público.

## 18 de outubro de 2026 — listagem de vendas mais limpa

- [XML fora das vendas recentes da Visão geral · 12c2cce](https://github.com/felgoes/parts-erp/commit/12c2cce): a coluna Documentos da listagem de vendas recentes deixou de exibir o link de XML. A nota em PDF continua disponível na listagem, e o XML segue acessível no detalhe da venda.

- [XML fora da listagem de vendas · d756f6c](https://github.com/felgoes/parts-erp/commit/d756f6c): a coluna Documentos deixou de mostrar o link de XML. A nota em PDF e a etiqueta de envio continuam disponíveis na listagem, e o XML segue acessível no detalhe da venda.

## 18 de outubro de 2026 — Visão geral mais direta

- [Visão geral sem ações rápidas · 21ff4df](https://github.com/felgoes/parts-erp/commit/21ff4df): o bloco de atalhos laterais saiu da Visão geral, e a lista de vendas recentes agora ocupa toda a largura disponível. As mesmas ações continuam acessíveis pelo menu principal.

## 18 de outubro de 2026 — identidade visual Parts ERP

- [Identidade no aplicativo Android e acabamento das telas internas · ec0803a](https://github.com/felgoes/parts-erp/commit/ec0803a): o aplicativo passou a usar o novo "P" de estrada no launcher quadrado, redondo e adaptativo, na abertura e nas notificações. A splash agora usa a cor primária e aparece também no sistema de splash do Android atual; a versão foi para 1.22 (versionCode 23), com a mesma assinatura dos APKs anteriores. No web, o visualizador de documentos, a prévia de identidade em Configurações e os últimos destaques internos foram alinhados à mesma paleta. O ícone e a splash do iOS também foram atualizados. O APK está disponível no [Drive](https://drive.google.com/file/d/1kqKzzWCilp6sJrGKAJen3ZkJslJ6J2bS/view); a instalação sobre a versão anterior ainda depende de um aparelho conectado.

- [Nova identidade visual no login e no ERP · 4155471](https://github.com/felgoes/parts-erp/commit/4155471): o login, o menu, a barra do celular e os atalhos do sistema passaram a usar o símbolo "P" de estrada, a paleta verde do kit e a tipografia Inter carregada pelo próprio ERP. O favicon e os ícones de instalação também foram atualizados, e o tema escuro ganhou contraste consistente nos atalhos de período. Todos os textos e mensagens continuam iguais, a identidade personalizada por empresa segue prevalecendo e o catálogo público mantém a marca Goes Auto Parts. A mudança web já chega ao aplicativo sem novo APK.

## 18 de outubro de 2026 — assistente de IA no ERP

- [Assistente abre sem acionar o teclado · c5f1a1d](https://github.com/felgoes/parts-erp/commit/c5f1a1d): clicar no botão do assistente agora apenas abre o chat. O campo de mensagem deixou de receber foco automático, evitando que o teclado do celular cubra a conversa antes de a pessoa escolher escrever.

- [Cabeçalho móvel sem sobreposição · ccd5365](https://github.com/felgoes/parts-erp/commit/ccd5365): em celulares mais estreitos, o nome Parts ERP encostava no botão de alertas porque a marca era posicionada por cima da barra. O cabeçalho agora reserva uma coluna fixa para o sino, mantém afastamento entre os elementos e trunca a marca com segurança quando necessário, inclusive em telas de 320 px.

- [Visão geral mais compacta no desktop · f63eb8d](https://github.com/felgoes/parts-erp/commit/f63eb8d): em telas amplas, os cinco indicadores passam a ocupar uma única linha e perdem a altura excessiva que empurrava as vendas recentes para fora da primeira tela. A alteração vale apenas para o desktop largo; tablet e celular mantêm a composição confortável para toque.

- [Receita líquida nas vendas do Mercado Livre · fe4677a](https://github.com/felgoes/parts-erp/commit/fe4677a): o faturamento do período deixou de somar apenas o valor bruto das vendas. Para pedidos do Mercado Livre, o ERP agora desconta a tarifa real informada em cada item e o frete efetivamente atribuído ao vendedor, usando os valores do pedido e do envio em vez de uma porcentagem fixa. O painel mostra receita bruta, comissões, frete e receita líquida, com aviso quando alguma venda ainda aguarda a sincronização do custo final. O Financeiro usa a mesma base líquida.

- [Central de alertas redesenhada · e0073e8](https://github.com/felgoes/parts-erp/commit/e0073e8): o sino do topo virou um controle “Alertas” com o estado da fila e um painel conectado ao botão. O painel mantém cabeçalho e rodapé visíveis, diferencia vendas, pedidos, fiscal, backup e sistema, destaca o que é novo e trata corretamente os estados vazio, carregando e com vários itens. Também fecha ao clicar fora ou pressionar Esc e devolve o foco ao botão.

- [Logo retorna para a visão geral · 76174ad](https://github.com/felgoes/parts-erp/commit/76174ad): o logo Parts ERP, tanto na barra lateral quanto no topo do celular, agora funciona como atalho para a página inicial. O clique fecha o menu móvel e o link também funciona pelo teclado.

- [Indicadores da visão geral refinados · 392efdd](https://github.com/felgoes/parts-erp/commit/392efdd): o faturamento ganhou um cartão próprio, com mais presença e acesso direto à análise financeira, enquanto vendas, envios, produtos e estoque passaram a aparecer em cartões independentes. A composição agora tem hierarquia e respiro, mantém os atalhos para cada área e destaca pendências em tons discretos no desktop e no celular.

- [Menu lateral reorganizado e mais confortável no celular · df023ec](https://github.com/felgoes/parts-erp/commit/df023ec): os atalhos agora seguem o fluxo de trabalho — vendas e clientes, estoque e compras, financeiro, análise e administração — com ícones consistentes e uma área ativa mais clara. No celular, o menu abre mais largo, cada item tem 48 px de altura para facilitar o toque, há um botão explícito para fechar e as configurações levam o submenu para a área visível. O sino e o assistente deixam de aparecer por cima do menu aberto.

- [Vendas a enviar e indicadores renovados · 3194481](https://github.com/felgoes/parts-erp/commit/3194481): a visão geral agora mostra quantas vendas estão aguardando despacho, com atenção pela fila logística: entram os pedidos prontos para envio e ficam de fora cancelamentos e pedidos já coletados, despachados, em trânsito ou concluídos. O conjunto de indicadores ganhou um desenho mais compacto em uma única faixa, com ícones, estados de atenção e leitura confortável no desktop e no celular; cada cartão abre a área correspondente.

- [Layout do aplicativo em estoque e integrações · 90c6513](https://github.com/felgoes/parts-erp/commit/90c6513): nas telas estreitas do celular, a lista de produtos espremia e encobria valores e ações, enquanto Integrações ultrapassava a largura da tela e deixava campos e botões cortados. A lista virou um cartão legível, com detalhe e ajuste em uma linha própria; os formulários de integração passaram a usar uma coluna, com os botões se acomodando abaixo dos campos. O atalho do assistente ficou compacto no mobile e a página reserva espaço para que ele não esconda o último controle. No desktop, a disposição continua a mesma. A correção chega ao aplicativo sem reinstalar o APK.

- [Chat do aplicativo acompanha o teclado · a1a5ca0](https://github.com/felgoes/parts-erp/commit/a1a5ca0): no aplicativo Android, abrir o teclado para escrever ao assistente deixava a caixa de texto atrás do teclado. O painel usa a área visível real do WebView, mas o WebView do Capacitor consumia os insets do sistema e ignorava o teclado; por isso a correção final aplica o inset do IME diretamente no `MainActivity`, mantendo o campo e o botão de envio acima do teclado no Android 15. O APK 1.21 (versionCode 22), com a mesma assinatura dos anteriores, está no Drive da conta Goes Auto Parts: [PartsERP-1.21-teclado-native.apk](https://drive.google.com/file/d/19VwxnpGsXYmDQryTcRdDvCjdqGAz6P6V/view).

- [Consultas operacionais e listagens legíveis no assistente · e9020d4](https://github.com/felgoes/parts-erp/commit/e9020d4): o assistente passou a responder o dia a dia da operação: resumo de vendas de hoje e do mês, pedidos prontos para envio, erros fiscais, produtos abaixo do mínimo e contas vencidas; lista contas a pagar com saldo e atraso; busca clientes com o total comprado e contato mascarado; mostra movimentações de estoque; e abre o detalhe de uma venda com itens, documentos, envio, etiqueta e estado fiscal. As respostas com tabela deixaram de aparecer como texto cru: a tabela vira cartões empilhados com rótulo e valor, legíveis no painel estreito e no celular, e o filtro de "abaixo do mínimo" agora traz somente os produtos nessa condição.

- [Assistente lista estoque e vendas sem exigir identificador · fe0df74](https://github.com/felgoes/parts-erp/commit/fe0df74): perguntas abertas como "quanto há de cada produto?" e "tem alguma venda para enviar?" passaram a consultar a lista do ERP em vez de pedir um nome, SKU ou número de venda. A consulta de estoque mostra os produtos ativos e avisa quando há mais itens do que o limite exibido; a lista de vendas mostra os pedidos recentes com status do pedido, envio, etiqueta e fiscal, e aceita o filtro de pedidos prontos para envio.

- [Assistente de IA no ERP · 83794f6](https://github.com/felgoes/parts-erp/commit/83794f6): o administrador agora tem um botão flutuante que abre um chat em qualquer tela autenticada. A configuração fica em Integrações, é compartilhada entre administradores e aceita DeepSeek, OpenAI, Google Gemini e Anthropic Claude, com modelo e chave escolhidos pela tela — a chave fica protegida no servidor e não volta para a interface. O chat consulta produtos e estoque, compras, vendas e o estado fiscal registrado no ERP; para investigar uma venda sem nota, usa somente documentos, estados e logs locais, separando fatos de hipóteses e informando quando a evidência é insuficiente. Criar produto, criar compra e ajustar estoque passam por uma prévia com os dados e consequências e só executam depois da confirmação explícita do administrador; repetir a confirmação não duplica a operação. Cada administrador vê apenas as próprias conversas, que podem ser retomadas, excluídas e cujo histórico não é apagado por idade. O orçamento mensal em dólar mostra o consumo estimado, avisa a partir de 80% e bloqueia novas solicitações ao atingir o limite; sem preço ou uso confiável, o chat fica bloqueado em vez de informar custo zero. O restante do ERP continua funcionando sem a IA. Observação: a validação com chaves reais dos provedores será feita pelo operador em produção, conforme decidido; os testes automatizados e o HML usaram provedor simulado.

## 16 de outubro de 2026 — entregas confirmadas em PRD

- [Data do documento em formato brasileiro na importação · 4e9716d](https://github.com/felgoes/parts-erp/commit/4e9716d): a "Data do documento" da revisão era texto livre e recebia o valor cru da leitura (`2026-09-25`), que aparecia com traço na tela e ia assim para o histórico da compra. Agora o campo é de data, mostra `25/09/2026` (com calendário) e entende o que o leitor devolveu em ISO, `25/09/2026` ou `25.09.26`; a nota da importação passa a gravar a data no formato brasileiro.

- [Material da despesa importada deixa de ser descartado · cabd5c1](https://github.com/felgoes/parts-erp/commit/cabd5c1): ao importar um documento como despesa, a linha só virava material da compra se estivesse marcada como "Controlado no estoque" **e** já vinculada a um produto do almoxarifado — quem marcava só a caixa perdia a linha em silêncio, a despesa nascia sem material e nada chegava ao estoque. Agora basta marcar como controlado: a despesa fica aguardando recebimento com o material e o recebimento credita o almoxarifado pelo custo da linha, criando o produto na hora se ainda não existir.

- [Título do gasto na despesa da empresa · 1ec6d3e](https://github.com/felgoes/parts-erp/commit/1ec6d3e): a despesa era identificada só pela categoria ("Serviços", "Impostos e taxas"), então depois de lançada não dava para saber o que foi aquele gasto — só as compras de peça tinham descrição no item. Agora o lançamento que não é compra de estoque tem "Descrição do gasto" (ex.: "Certificado digital A1", "Imposto do mês"), no cadastro da despesa e na revisão da importação de documento lançada como despesa. O título acompanha o registro na lista de compras, no painel de detalhe e em contas a pagar, onde antes só apareciam fornecedor e categoria. É opcional: despesa sem título continua válida e segue mostrando a categoria.

- [Contas a pagar volta a abrir · d1ebe42](https://github.com/felgoes/parts-erp/commit/d1ebe42): a tela de contas a pagar estava respondendo "Not Found" em tudo — lista, relatório, exportação e baixa. Quando as rotas foram divididas por assunto, o caminho ficou com o prefixo repetido (`/payables/payables`) e a tela, que chama `/payables`, não encontrava nada. O caminho voltou ao normal e passou a existir um teste que olha o contrato publicado (nenhuma rota pode repetir segmento no caminho). Achado ao conferir o título do gasto: a tela abriu com "Not Found" e o log da API confirmou o 404.

- [Copiar e excluir a partir do detalhe da compra · 8d45390](https://github.com/felgoes/parts-erp/commit/8d45390): no painel de detalhe da compra, "Copiar compra" (no cabeçalho) e "Excluir compra" (no resumo lateral) não faziam nada — o painel pedia a ação e a tela não recebia o pedido. Agora copiar abre o cadastro já preenchido com os dados da compra e excluir abre a confirmação com a lista do que será apagado junto (itens, títulos a pagar e histórico), buscando a compra completa antes de mostrar.

- [Cadastro de compra: despesa da empresa formatada · 1e77710](https://github.com/felgoes/parts-erp/commit/1e77710): com "Despesa da empresa" selecionada (categoria "Serviços", por exemplo), a parte da despesa aparecia desmontada — o título "Dados do gasto" ficava ao lado dos campos, "Materiais controlados no almoxarifado" encostava no texto de apoio e os campos da linha de material saíam espremidos em colunas estreitas. A grade de campos estava sendo aplicada na seção inteira em vez do bloco de campos. Agora a seção usa o estilo de seção compartilhado, a linha de material usa a mesma grade da linha de peça e o campo a mais da despesa (unidade antes da quantidade) ganhou largura própria. Só apresentação: nada de cálculo ou fluxo mudou.

- [Tela do aplicativo: puxar para atualizar, retomada e aviso de conexão · 7e50cd4](https://github.com/felgoes/parts-erp/commit/7e50cd4): no aplicativo, arrastar a tela para baixo não recarregava nada e a lista podia continuar mostrando número velho depois que o Android mandava o aplicativo para segundo plano. Agora puxar a tela para baixo (com a tela no topo) recarrega os dados da tela atual sem recarregar a página — filtro aplicado, posição da rolagem e o que está digitado continuam onde estavam — e trazer o aplicativo de volta para a frente recarrega os dados e reabre a atualização automática, mesmo quando o Android não avisa que a tela voltou. Se o servidor parar de responder, aparece uma faixa discreta com a hora da última atualização e o botão "tentar agora", que sai sozinha quando a conexão volta. A recarga automática espera enquanto existe documento lido na revisão da importação ou formulário alterado e não salvo.

- [Backup que avisa quando falha, guarda cópia no servidor e não insiste a cada minuto · 835d511](https://github.com/felgoes/parts-erp/commit/835d511): o backup automático vinha falhando desde 15/10 e ninguém era avisado — o ERP gravava o erro, mas a tela continuava mostrando a data do último backup concluído como se estivesse tudo em dia. Agora a falha chega como aviso para administrador e gerente (notificação no aplicativo e faixa dentro do ERP), com o motivo explicado em português — "a autorização do Google expirou, reconecte a conta", por exemplo — e um botão para reconectar. Além do aviso, toda execução passa a guardar uma cópia do banco no próprio servidor antes de tentar o Drive, então o dia tem backup mesmo com o Google fora do ar, e a limpeza por retenção vale para essas cópias e para os arquivos que os deploys deixam. A tela de backups mostra último sucesso, última tentativa e próximo previsto, com estado em português (em dia, atrasado, falhou), o lugar onde as cópias ficam e a orientação de manter a conta do Google Cloud fora do modo de teste. A conexão passa a ser conferida no momento em que é conectada e, depois de uma falha, o ERP tenta de novo em intervalo controlado em vez de bater no provedor a cada minuto. Observação: a reconexão da conta Google em produção é uma ação do operador.

- [Acabamento do backup no mesmo dia · 86ab819](https://github.com/felgoes/parts-erp/commit/86ab819): a data do último backup concluído das instalações que já existiam é preservada na virada (`31c8218`), recuperada do histórico de avisos quando o campo novo estava vazio (`5ab6616`); o aviso de atraso passou a mostrar também o último motivo registrado e a limpeza por retenção das cópias locais deixou de depender de o Drive responder (`86ab819`).

- [Cópia local do backup no lugar certo, com a validade valendo para toda a pasta · 2e2e0cc](https://github.com/felgoes/parts-erp/commit/2e2e0cc): as cópias do backup estavam sendo gravadas em `backend/data/backups` porque a rotina herdava o diretório de trabalho do servidor, enquanto os pacotes do deploy ficavam em `data/backups` — a limpeza de validade olhava para uma pasta e os arquivos do deploy viviam em outra (`9ad0d9b`). Agora cópia e limpeza acontecem na mesma pasta, e a janela de retenção vale para todo o conteúdo dela, inclusive os snapshots manuais que antes escapavam da regra (`2e2e0cc`). Nada é removido dentro do prazo: a limpeza acompanha a validade configurada e roda também quando o Google Drive está fora do ar.

## 12 de outubro de 2026 — entregas confirmadas em PRD

- [Detalhe da compra cabe na tela · f4990e7](https://github.com/felgoes/parts-erp/commit/f4990e7): o painel de detalhe da compra abria com barra de rolagem horizontal quando o nome do fornecedor era longo, e o resumo lateral ficava cortado na direita — os valores (quantidade de itens, unidades, valor acordado) sumiam atrás da barra. A coluna do resumo e os cartões do detalhe passaram a se ajustar à largura disponível, com o texto quebrando dentro do cartão em vez de empurrar o painel. O resumo aparece inteiro em qualquer largura de janela, do monitor grande ao celular, e o preço unitário da peça segue com o valor completo na ponta direita da linha.

- [Formatação dos modais de compra · 47b60aa](https://github.com/felgoes/parts-erp/commit/47b60aa): ao separar a tela de compras em componentes, parte do estilo ficou para trás — as etapas da compra viravam uma lista simples, o resumo e o histórico apareciam sem os cartões, a composição de custo da peça saía colada e a confirmação de exclusão perdia a formatação. Os estilos foram reunidos nas folhas compartilhadas e chegaram também os campos que nunca tinham formatação própria (observações, campos de despesa, observação de recebimento, dica de custo da cotação e linhas candidatas da importação). Só apresentação: nada de cálculo ou fluxo mudou.

- [Documento que fecha deixa de ser bloqueado na importação · 6f597fc](https://github.com/felgoes/parts-erp/commit/6f597fc): numa nota em que o fornecedor imprime o unitário arredondado (R$ 6,43) mas cobra o total exato da linha (R$ 128,42), a revisão recalculava 20 × 6,43 = 128,60 e acusava R$ 0,18 de diferença — bloqueando a importação de um documento que fecha. Agora o total impresso na linha manda no fechamento, e a conferência soma as taxas extras na linha de fechamento (que antes mostrava a diferença da própria taxa). Na mesma passada, o leiaute da revisão ficou legível: campos em grade com espaço constante, valores em reais aparecendo por inteiro durante a conferência (R$ 12.345,67 cabe), o total da linha alinhado à direita como leitura e o vínculo do produto em faixa própria.

- [Testes de compras e de importação divididos por assunto · 7d6fabf](https://github.com/felgoes/parts-erp/commit/7d6fabf): os arquivos de teste das compras (28 cenários) e da importação de documento (18 cenários) foram separados por assunto — recebimento, exclusão, rascunho, cotação, leitura de rótulos e confirmação da importação. Nenhum cenário mudou: é só organização, para achar e alterar um teste ficar mais direto.

- [Serviços de integração e telas divididos por assunto · a795b47](https://github.com/felgoes/parts-erp/commit/a795b47): a publicação de anúncios (Mercado Livre e Shopee), o pós-venda de devoluções e os estudos de mercado foram separados em partes menores, assim como as rotas de integração (Mercado Livre de um lado, Shopee do outro) e quatro folhas de estilo (financeiro, monitoramento, configurações e faturas). Sem mudança de comportamento: mesmas telas, mesmas rotas e os mesmos anúncios publicados.

- [Taxas extras na compra: pagamento, processamento e juros · 0ab48e9](https://github.com/felgoes/parts-erp/commit/0ab48e9): quando o fornecedor cobra uma taxa por fora do valor das peças (a taxa de processamento de pagamento, por exemplo), ela agora tem onde ser lançada — na cotação e na revisão do documento importado, com o texto de apoio explicando o que entra ali. A taxa soma no total e é rateada entre as peças junto com o frete, então o custo de cada peça passa a ser o que você realmente pagou por ela, e o título a pagar nasce pelo valor que saiu do caixa. A revisão da importação mostra o fechamento completo (itens + frete + impostos + taxas extras − desconto = total) e o detalhe da compra mostra a taxa na composição de cada peça. Ao ler um documento, o sistema reconhece os rótulos de taxa em português e inglês — "taxa de pagamento" deixa de ser confundida com imposto — e, quando não há rótulo mas o valor pago é maior que o total do pedido, a diferença aparece como sugestão para conferir, com um botão para usá-la; nada é aplicado sem a sua conferência.

- [Sincronização do Mercado Livre dividida · b217cf3](https://github.com/felgoes/parts-erp/commit/b217cf3): a rotina que conversa com o Mercado Livre (1.022 linhas) foi separada em cinco partes — leitura do pedido e dados de apoio, pedidos, documentos fiscais e automação, envio e etiquetas, e catálogo e estoque. Sem mudança de comportamento: os mesmos pedidos, notas e etiquetas são sincronizados.

- [Rotas de contas a pagar divididas · daaefd0](https://github.com/felgoes/parts-erp/commit/daaefd0): a rota de contas a pagar do servidor (726 linhas) foi separada em leitura (lista, relatório e exportação), ações (detalhe, ajuste e pagamentos) e as contas de data e faixa de atraso que as duas usam. Sem mudança de comportamento.

- [Modelos do ERP divididos por área · a9663c4](https://github.com/felgoes/parts-erp/commit/a9663c4): a lista de tabelas do sistema saiu de um arquivo de 753 linhas para arquivos por área (usuários e dispositivos, catálogo, vendas e estoque, compras e títulos, marketplaces com pós-venda e os tipos de situação), mantendo a mesma lista de importação para o resto do sistema. Sem mudança de comportamento.

- [Folhas de estilo grandes divididas · 5d010eb](https://github.com/felgoes/parts-erp/commit/5d010eb): os arquivos de estilo mais longos (global, compras, estudos de mercado, layout, catálogo, painel, produtos e marketplaces) passaram a ser carregados em partes, na mesma ordem e com o mesmo resultado na tela. Manutenção: cada pedaço de estilo fica no tamanho em que dá para ler de uma vez.

- [Leitura de documento e contratos da API divididos · 2ec139b](https://github.com/felgoes/parts-erp/commit/2ec139b): a leitura de documento de compra (1.213 linhas) foi separada em perfis e rótulos, dinheiro e datas, colunas e DANFE, itens, OCR e constantes; os contratos da API (1.174 linhas) foram separados por assunto (usuários, produtos, compras e títulos, clientes, faturas e pós-venda, estudos, painel, marketplaces e telemetria). Sem mudança de comportamento — a mesma leitura de documento e os mesmos campos de resposta.

- [Detalhe da compra separado da tela · c34b14d](https://github.com/felgoes/parts-erp/commit/c34b14d): a tela de compras terminou de ser dividida — o painel de detalhe (rascunho, itens e recebimento, cotações, resumo lateral, histórico e título a pagar) virou componentes próprios com o estado em serviços separados. A tela saiu de 2.019 para 393 linhas de código e de 2.075 para 276 linhas de template, ficando dentro do teto que o projeto usa para manter o código legível. Nada muda para quem usa: conferido abrindo uma compra, registrando recebimento e copiando o pedido.

- [Tela de compras dividida em partes menores · 6dabecd](https://github.com/felgoes/parts-erp/commit/6dabecd): a revisão da importação de documento, o cadastro de nova compra (inclusive copiar um pedido) e a confirmação de exclusão saíram de dentro do arquivo da tela e viraram componentes próprios, com o estilo compartilhado em um arquivo comum. Nada muda para quem usa: as telas ficaram do mesmo jeito, e a exclusão e a cópia — que podiam aparecer atrás do painel da compra — agora ficam sempre na frente. É manutenção: deixa a tela de compras bem menor e mais rápida de alterar.

- [Modelos e contratos do ERP divididos por assunto · f322882](https://github.com/felgoes/parts-erp/commit/f322882): as peças comuns dos modelos (identificador, marca de tempo, hora UTC) e os eventos de telemetria ganharam arquivos próprios, e os contratos da cotação de compra saíram do arquivo compartilhado de contratos. Sem mudança de comportamento.

- [Organização interna da área de compras na API · d2f050e](https://github.com/felgoes/parts-erp/commit/d2f050e): a rota de compras do servidor (1.725 linhas) foi separada por assunto — criação, itens e anexos, cotações, recebimento, ciclo de vida, contas a pagar e importação de documento — mantendo exatamente as mesmas rotas públicas. Sem mudança de comportamento.

- [Organização interna da área de compras no ERP · 226e635](https://github.com/felgoes/parts-erp/commit/226e635): a revisão de importação de documento ficou com o modelo e as contas de fechamento em um arquivo próprio (com testes), em vez de misturados às 2 mil linhas da tela de compras. Sem mudança de comportamento — é manutenção: fica mais rápido e mais seguro alterar qualquer ponto da conferência.

- [Limite de tentativas no login, com liberação pela tela de Usuários · 66a0ab5](https://github.com/felgoes/parts-erp/commit/66a0ab5): repetir senha errada passou a ter limite. Muitas falhas vindas do mesmo lugar barram temporariamente aquele acesso (a janela é de 5 minutos) e falhas na mesma conta apenas acrescentam uma pequena espera antes de checar a senha — quem sabe a senha continua entrando, e não existe bloqueio de conta. A tela de login avisa, com o tempo restante, quando o acesso está temporariamente barrado, e a tela de Usuários ganhou o cartão "Tentativas de login bloqueadas", onde o administrador vê o que está barrado e devolve o acesso com um clique, por origem ou por e-mail.

- [Número de fatura deixa de repetir · 5e87257](https://github.com/felgoes/parts-erp/commit/5e87257): a sequência de faturas (VEN-AAAA-NNNNNN) passou a continuar do maior número já usado. Duas faturas criadas no mesmo instante deixam de disputar o mesmo número — a segunda recebe o número seguinte — e apagar uma fatura não devolve mais o número dela para a próxima.

- [Leitura do XML da nota fiscal mais restrita · 31598c3](https://github.com/felgoes/parts-erp/commit/31598c3): a leitura do XML da NF-e na importação de compras passou a usar um leitor que recusa declarações externas ao documento antes de interpretar qualquer conteúdo, e o trecho ganhou módulo e testes próprios. Sem mudança na conferência: os mesmos campos e itens continuam sendo lidos.

- [Organização interna dos serviços da API do ERP · cb7c360](https://github.com/felgoes/parts-erp/commit/cb7c360): os serviços que o sistema usa para falar com a API foram separados por área (compras, produtos, faturas, financeiro, clientes, usuários, integrações e outras), mantendo a mesma lista de operações para as telas. Sem mudança de comportamento.

## 11 de outubro de 2026 — entregas confirmadas em PRD

- [Organização interna dos tipos do ERP · 0a9d864](https://github.com/felgoes/parts-erp/commit/0a9d864): a lista de tipos compartilhados do sistema foi dividida por área (compras, produtos, faturas, financeiro, catálogo, notificações e outras), deixando a manutenção mais direta. Sem mudança de comportamento.

- [Lista de compras filtra e pagina no servidor · de3c0c8](https://github.com/felgoes/parts-erp/commit/de3c0c8): buscar, trocar a etapa e mudar o período passaram a ser feitos no servidor, e a lista agora traz só a página que está na tela — não o acervo inteiro. Numa loja com 500 compras, a tela deixa de baixar cerca de 770 KB e passa a baixar cerca de 38 KB. Os cartões de resumo continuam mostrando o período escolhido.

- [Lista de compras mais leve · 7c233fb](https://github.com/felgoes/parts-erp/commit/7c233fb): a lista de compras passou a trafegar só o que ela mostra de cada peça — descrição, quantidade e recebido — em vez dos valores de custo, frete, impostos e desconto, que ficam na tela de detalhe. A resposta ficou 43% menor desde o início deste trabalho, o que deixa a tela mais rápida em lojas com muitas compras.

- [Venda e baixa de estoque à prova de clique duplo · f9018b5](https://github.com/felgoes/parts-erp/commit/f9018b5): confirmar ou cancelar a mesma fatura duas vezes ao mesmo tempo, ou receber a mesma notificação de pedido repetida, deixa de arriscar erro — a baixa de estoque e a confirmação acontecem uma única vez. É manutenção de confiabilidade, sem mudança de comportamento na operação normal.

- [Robustez das notificações dos marketplaces · 9275133](https://github.com/felgoes/parts-erp/commit/9275133): as notificações de pedido dos marketplaces passaram a ter limites de tamanho e de frequência e a ignorar repetições, para que um volume anormal não atrapalhe a sincronização das vendas. Também ficou registrado em código que o processamento nunca confia no conteúdo da notificação: ele sempre relê o pedido na plataforma.

- [Base de código no padrão do projeto · 55feda7](https://github.com/felgoes/parts-erp/commit/55feda7): o código passou a seguir a formatação que o repositório já declara (100 colunas, aspas simples) e o lint ficou limpo, de ponta a ponta. Sem mudança de comportamento — é manutenção: fica mais rápido e mais seguro revisar e alterar qualquer tela.

- [Telas de compras mais leves · df4b199](https://github.com/felgoes/parts-erp/commit/df4b199): a lista de compras passou a carregar só o que ela mostra — histórico, anexos e títulos a pagar são buscados no momento de abrir a compra, que passa a exibir sempre o estado atual. Internamente, os templates das telas saíram de dentro do código e viraram arquivos próprios, e os formulários de importação ganharam tipos nomeados: a manutenção fica mais simples, menor e mais segura.

## 11 de outubro de 2026 — entregas confirmadas em PRD

- [Compra importada entra como compra já feita · 25a365e](https://github.com/felgoes/parts-erp/commit/25a365e): ao confirmar a revisão de um documento, a compra nasce com a cotação do documento aceita, o pedido registrado e o título a pagar criado (à vista, vencimento em 30 dias corridos da data do documento), pronta para receber — sem cadastrar uma cotação manual só para destravar. A revisão mostra o custo final por peça, com base, frete, impostos e desconto rateados, e o fechamento `itens + frete + impostos − descontos = total`; a confirmação é bloqueada, com o motivo na tela, quando a soma não fecha, quando frete e impostos superam o total, quando o desconto passa do valor da linha e quando falta SKU ou produto na linha.

- [Recebimento e datas no detalhe da compra · 25a365e](https://github.com/felgoes/parts-erp/commit/25a365e): o resumo da compra não soma mais texto no lugar de números — o que travava a tela e impedia registrar o recebimento — e o vencimento do título aparece como a data combinada, sem pular um dia na conversão de fuso.

## 10 de outubro de 2026 — entregas confirmadas em PRD

- [Conferência da importação recalcula e explica o bloqueio · 28049d4](https://github.com/felgoes/parts-erp/commit/28049d4): ao corrigir total, frete, impostos, desconto ou qualquer item, a conferência recalcula na hora (com a comparação contra o subtotal do documento); quando o botão de confirmar está bloqueado, a revisão lista o motivo — produto sem vínculo, cotação ausente, valor inválido ou desconto maior que a linha — em vez de deixar você sem saber o que falta.

- [Escolher produto existente na importação · 1a17fbb](https://github.com/felgoes/parts-erp/commit/1a17fbb): cada item da revisão da importação tem, além da busca por nome/SKU/código de barras, um seletor com os produtos do catálogo — vincule com um clique e remova quando precisar.

- [Importação de documento: escolha do lançamento, já pago e linhas candidatas · 8b07f1c](https://github.com/felgoes/parts-erp/commit/8b07f1c): na revisão você escolhe se o documento entra como peças para estoque (padrão) ou como despesa da empresa, com categoria e valor total; marcando "já pago no checkout", a compra nasce com o título a pagar baixado, com a data e a forma de pagamento informadas; e quando nenhum item é reconhecido, a revisão lista linhas candidatas do documento para virar item com um clique.

- [Recibo em imagem e vínculo por SKU · d8f3bd1](https://github.com/felgoes/parts-erp/commit/d8f3bd1): o recibo fotografado do AliExpress passa a ser lido com o item, mantendo o texto de embalagem ("10PCS") na descrição e a quantidade comprada correta; quando a quantidade é deduzida, a revisão indica isso; e item cujo SKU ou código de barras bate exatamente com um produto do catálogo já entra vinculado, visível e removível.

- [Origem do dado, anexo na mesma operação e NF-e XML · d9db8f1](https://github.com/felgoes/parts-erp/commit/d9db8f1): a revisão da importação mostra de onde veio cada valor (documento, XML da NF-e ou OCR com a qualidade lida) em vez de porcentagens fixas; a compra importada é criada e anexada na mesma operação, então falha no anexo não deixa compra sem documento; e a NF-e XML passa a registrar CNPJ do emitente, série e número em campos próprios.

- [Leitura de recibo por coluna (Alibaba e DANFE) · bec502c](https://github.com/felgoes/parts-erp/commit/bec502c): os itens de recibos com colunas agora são lidos — descrição (inclusive em duas linhas), quantidade, valor unitário e total da linha, com código do produto e unidade; a DANFE passa a entregar chave de acesso, número, série, emitente, CNPJ, data de emissão, valor dos produtos, frete, desconto e total da nota.

- [Importação de documento: moeda, cotação, valor pago e conferência · 6e117ad](https://github.com/felgoes/parts-erp/commit/6e117ad): a revisão mostra a moeda lida e exige a cotação quando o recibo não é em reais, aproveitando a taxa que o próprio documento informa; o valor pago ganha campo próprio com a diferença destacada (na amostra Alibaba, a taxa de R$ 9,31 aparece em separado); a conferência fecha itens + frete + impostos − descontos − total, sem alarme falso quando os números batem; documento repetido é bloqueado por chave de acesso ou número do pedido com origem; datas em vários formatos e o texto lido ficam disponíveis na revisão.

- [Excluir compra pelos três pontos · 24983c7](https://github.com/felgoes/parts-erp/commit/24983c7): a ação agora está no menu de cada pedido e no detalhe, com confirmação mostrando número, fornecedor, valor e o que será apagado; a exclusão remove itens, cotações, anexos, histórico e título a pagar, devolve o estoque recebido por movimento de estorno e fica registrada na auditoria. Bloqueia quando há pagamento ao fornecedor ou quando o estorno deixaria saldo negativo, explicando o caminho correto.

- [Título a pagar parcelado pela condição combinada · 701bef8](https://github.com/felgoes/parts-erp/commit/701bef8): escolha à vista, 30 dias, 30/60, 30/60/90 ou uma condição própria na cotação e na despesa; o título a pagar nasce na aprovação já parcelado, com vencimento e valor por parcela, baixa parcela a parcela e mudança de condição recalculando apenas o que está em aberto.

- [Compras sem valor: o preço entra pela cotação · 35610c1](https://github.com/felgoes/parts-erp/commit/35610c1): a compra de peças nasce só com peças e quantidades; custo, frete, impostos e desconto entram na cotação do fornecedor e aparecem na peça somente para leitura depois da escolha.

- [Cotação com total e preço unitário em tempo real · 35610c1](https://github.com/felgoes/parts-erp/commit/35610c1): digite o total que o fornecedor passou e veja o preço de cada peça — ou o contrário; a sobra de centavos fica visível e a cotação escolhida fica travada para edição.

- [Digitação de valores sem quebra · 35610c1](https://github.com/felgoes/parts-erp/commit/35610c1): valor sempre no formato completo em reais, com vírgula, ponto de milhar e R$ intocáveis; digitar acrescenta dígito, apagar remove o último e colar um valor copiado da nota continua funcionando.

- [Contas a pagar como módulo · 2e5a0f7](https://github.com/felgoes/parts-erp/commit/2e5a0f7): nova área com todos os títulos de compras e despesas — resumo de em aberto, vencido e pago no período, aging por faixa de atraso, baixa parcial com histórico de cada pagamento, conciliação, filtros, relatório por fornecedor e por mês e exportação em CSV.

- [Edição do pedido de compra simplificada · bbb6fe9](https://github.com/felgoes/parts-erp/commit/bbb6fe9): edite fornecedor, previsão, observações, número do pedido e data do documento no rascunho, inclua ou remova peças (SKU pode ficar para depois), aplique desconto por linha, cadastre o fornecedor no próprio fluxo, veja o valor total com paginação na lista, exclua rascunhos em lote e acompanhe previsões vencidas.

- [Compras: exclusão e cancelamento seguros · 6527b74](https://github.com/felgoes/parts-erp/commit/6527b74): exclua pedidos em rascunho com registro de auditoria, cancele com motivo escolhendo o que fazer com o material já recebido, encerre o saldo pendente, receba tudo de uma vez e acompanhe o título a pagar gerado pela compra ou despesa — com baixa e estorno no cancelamento.

- [HML local em um comando · a7812dc](https://github.com/felgoes/parts-erp/commit/a7812dc): rotina de desenvolvimento que sobe API, ERP e login de QA com um comando e encerra tudo depois, sem tocar em serviços de outras sessões.

- [Digitação de valores em reais · 1ea5591](https://github.com/felgoes/parts-erp/commit/1ea5591): digite, corrija e cole valores em reais sem o cursor pular; a máscara pt-BR é aplicada ao sair do campo e valores com mais de duas casas decimais ficam sinalizados para correção.

- [Vínculo de produtos nos itens importados · 0ec83fe](https://github.com/felgoes/parts-erp/commit/0ec83fe): associe cada linha importada a um produto existente ou cadastre uma nova peça; descontos e valores seguem na compra revisada.
- [Custos por item nas compras · 0987cd8](https://github.com/felgoes/parts-erp/commit/0987cd8): campos monetários mais legíveis nos modais de compra, com valores completos e edição em coluna em telas estreitas.

A versão web é identificada pelo commit implantado. Cada entrada aponta para os commits correspondentes no GitHub. O histórico anterior foi reconstruído pelos commits disponíveis; as datas abaixo são datas dos commits e não afirmam uma data de publicação em produção quando ela não foi registrada.

## 9 de outubro de 2026 — entregas confirmadas em PRD

- [Instruções públicas de infraestrutura generalizadas · 7e08f44](https://github.com/felgoes/parts-erp/commit/7e08f44): referências específicas foram removidas dos documentos públicos, mantendo as instruções de operação e o wrapper de deploy.
- [Perfis de documentos AliExpress e Alibaba · bd7f1f4](https://github.com/felgoes/parts-erp/commit/bd7f1f4): reconhece os campos dos recibos enviados e mantém DANFE sem marca de marketplace para revisão manual.
- [Máscara de valores em reais · 6b90755](https://github.com/felgoes/parts-erp/commit/6b90755): campos monetários padronizados em reais, com validação de até duas casas decimais.
- [Recebimento de materiais de despesas · 747227f](https://github.com/felgoes/parts-erp/commit/747227f): registre recebimentos parciais ou totais e acompanhe saldo e histórico no almoxarifado.
- [Importação de compras por documento · 76948be](https://github.com/felgoes/parts-erp/commit/76948be): extraia dados de recibos para revisão antes de criar uma compra.

## Histórico reconstruído pelos commits

### 8 de outubro de 2026

- [Sessão persistente e notificações · 3d70ed1](https://github.com/felgoes/parts-erp/commit/3d70ed1): mantenha a sessão ativa no aplicativo e acompanhe o estado das notificações push.
- [Preferências de notificações · b05c9b8](https://github.com/felgoes/parts-erp/commit/b05c9b8): consulte o histórico e ajuste alertas por categoria.
- [Rastreio do Mercado Livre · a1b4b5b](https://github.com/felgoes/parts-erp/commit/a1b4b5b): horários de rastreio usam a data informada pela plataforma.
- [Documentos no Android · 9e85a1c](https://github.com/felgoes/parts-erp/commit/9e85a1c): abra documentos fiscais no navegador do aparelho.

### 7 de outubro de 2026

- [Etapas da venda · 39ca031](https://github.com/felgoes/parts-erp/commit/39ca031): acompanhe o pedido desde a aprovação até o envio e a entrega.
- [Backups no Google Drive · dc67e81](https://github.com/felgoes/parts-erp/commit/dc67e81): configure cópias automáticas e receba avisos de conclusão.
- [Webhooks e sincronização · bcc350d](https://github.com/felgoes/parts-erp/commit/bcc350d): processamento com tentativas e acompanhamento de pedidos do marketplace.
- [Aplicativo Android · eea4e5b](https://github.com/felgoes/parts-erp/commit/eea4e5b): distribuição de APKs com versões identificadas.

### 6 de outubro de 2026

- [Despesas e anexos · c45059e](https://github.com/felgoes/parts-erp/commit/c45059e): registre gastos operacionais e mantenha seus documentos junto à compra.
- [Cotações e custos · ede549f](https://github.com/felgoes/parts-erp/commit/ede549f): distribua frete, impostos e descontos pelos itens da compra e compare fornecedores.
- [Alertas de vendas · 609527f](https://github.com/felgoes/parts-erp/commit/609527f): receba notificações de vendas do marketplace no celular.
- [Acesso biométrico · 5ef50ea](https://github.com/felgoes/parts-erp/commit/5ef50ea): entre no aplicativo Android com biometria.

### 4 de outubro de 2026

- [Compras e indicadores de estoque · 6d1a47e](https://github.com/felgoes/parts-erp/commit/6d1a47e): organize compras e acompanhe indicadores financeiros do estoque.
- [Rastreio de vendas · 6a2a9a8](https://github.com/felgoes/parts-erp/commit/6a2a9a8): consulte eventos e documentos da venda em uma tela de detalhes.
- [Catálogo público · 2da4d58](https://github.com/felgoes/parts-erp/commit/2da4d58): apresente peças e anúncios em uma página pública.
- [Monitoramento · 3023fa9](https://github.com/felgoes/parts-erp/commit/3023fa9): acompanhe a disponibilidade da API, do banco e do catálogo.

### 3 de outubro de 2026

- [Sincronização inicial do Mercado Livre · 8a8b6bb](https://github.com/felgoes/parts-erp/commit/8a8b6bb): importe pedidos existentes e relacione anúncios ao estoque pelo SKU.
- [Gestão de usuários · 6003889](https://github.com/felgoes/parts-erp/commit/6003889): administradores podem atualizar os dados de acesso.

### 2 de outubro de 2026

- [Integração com Mercado Livre e Shopee · f30dd82](https://github.com/felgoes/parts-erp/commit/f30dd82): sincronize vendas e documentos recebidos pelas plataformas.
- [Aplicativo móvel · df75f80](https://github.com/felgoes/parts-erp/commit/df75f80): base Android e iOS para acessar o ERP.

### 26 de setembro de 2026

- [Primeira versão do Parts ERP · 202f1f1](https://github.com/felgoes/parts-erp/commit/202f1f1): cadastro de produtos, estoque, clientes e faturas.

## Próximas entregas

Após cada publicação em produção, esta página recebe uma nota curta com a data confirmada do deploy e o link do commit implantado.
