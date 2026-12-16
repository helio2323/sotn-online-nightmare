# SOTN Online Nightmare · Beta v0.1

**Cinco novas áreas separam a Biblioteca da escada de Richter.** Em Nightmare Edition, o livreiro vende a chave para o Jardim das Cinzas. Para abrir as portas azuis, você precisa encontrar a Jardineira Cega e recuperar a Joia da Abertura. As próximas relíquias também estão nas mãos dos chefes.

[**Baixar a Beta v0.1**](https://vmi2988659.contaboserver.net/nightmare/) · [Explorar o atlas](https://vmi2988659.contaboserver.net/nightmare/beta-v0.1/Atlas-Jogavel.html) · [Ver o bestiário](https://vmi2988659.contaboserver.net/nightmare/beta-v0.1-r7/Bestiario-Nightmare.html) · [Ver a rota das cinco chaves](#as-novas-áreas-da-nightmare-edition)

![Arte de abertura da Nightmare Edition](launcher/assets/nightmare/eclipse.png)

## Instalação

No Windows, a **r16** oferece instalação automática e manual. A automática já vem selecionada. Os instaladores incluem o ícone da lua vermelha e permitem criar um atalho **Nightmare Edition** na Mesa ou na área de trabalho. No Linux, o arquivo baixado é um script. O ambiente gráfico escolhe o ícone desse tipo de arquivo.

| Sistema | Instalador interativo | Como abrir |
| --- | --- | --- |
| Windows 10 ou 11 x64 | [Nightmare-Windows.exe](https://s3.viralshortsai.com.br/sotn-nightmare/beta-v0.1-r16/Nightmare-Windows.exe) | Abra a r16, escolha a pasta e clique em **Avançar**. |
| macOS 13 ou posterior · Apple Silicon | [Nightmare-Mac.zip](https://s3.viralshortsai.com.br/sotn-nightmare/beta-v0.1-r16/Nightmare-Mac.zip) | Descompacte e abra **Instalar Nightmare**. |
| Linux x64 | [Nightmare-Linux.sh](https://s3.viralshortsai.com.br/sotn-nightmare/beta-v0.1-r16/Nightmare-Linux.sh) | Na pasta do arquivo, execute `sh Nightmare-Linux.sh`. Com Zenity há uma janela. Sem ele, use o terminal. |

O instalador baixa o pacote pela internet e confere o SHA-256 antes de executá-lo. Em uma atualização, feche o jogo e selecione a pasta anterior do **Nightmare**. Os saves ficam em `data/`. Mantenha uma cópia de segurança durante a beta. Os instaladores ainda não têm assinatura comercial. [Conferir os hashes dos instaladores](installer/nightmare/online/SHA256SUMS.txt).

### Atualizar pelo jogo

**Jogo 0.1.21 · Instalador r16.** Atualizem os dois jogos antes de criar a sala. Confiram **Nightmare 0.1.21** ou **Atualizado · 0.1.21** no rodapé do menu.

A versão 0.1.21 corrige um travamento ao reproduzir ações do parceiro. Ao continuar um castelo do Ultimate, o convidado carrega seu personagem na sala de salvamento do anfitrião, mesmo que seu último save tenha ficado em outra sala.

**Cooperativo online** abre com a VPS selecionada. Atualizem os dois jogos. O código da sala continua sendo o convite.

- **Continuar juntos** — Quem criou a partida escolhe **Criar ou continuar sala** e o castelo salvo. O outro jogador escolhe **Reentrar**. Se o código mudou, selecione **Entrar na sala** e digite o código novo.
- **Voltar depois de cair** — Com a sala ativa, a VPS reserva a vaga por três minutos. Volte pelo mesmo perfil para recuperar o personagem salvo. A chegada acompanha a posição do parceiro quando a sala permite. O jogo aguarda o fim de transições e de confrontos com chefes para fazer uma nova aproximação.
- **Rota alternativa** — Sem resposta inicial da VPS por quatro segundos, o jogo tenta P2P. Se apenas um dos dois ficar esperando, selecionem **Conexao P2P** nos dois jogos antes de recriar a sala. Para voltar, selecionem **Conexao VPS** nos dois.

A qualidade depende da distância até a VPS. [Como trocar o servidor do lobby](server/README.md).

**Se você já joga na r15.1 ou anterior**, termine a instalação em andamento, feche o jogo e instale a r16 uma vez na mesma pasta. Mantenha a instalação e os saves.

A partir da **0.1.16**, o próprio Nightmare verifica a versão ao abrir. O aviso aparece no menu principal e mostra a versão, o tamanho do download e as novidades. O jogo volta a consultar o canal a cada 15 minutos no menu. Você pode continuar jogando se estiver sem conexão.

- **Atualizar agora** baixa e verifica o pacote do seu sistema, fecha o jogo, atualiza o programa e abre o jogo novamente. Seus discos e castelos permanecem na instalação.
- **Mais tarde** adia o aviso para a próxima vez que você abrir o jogo.
- **Pular versão** silencia apenas essa versão. Para consultar quando quiser, use **Opções → Help → Buscar atualização** no menu principal.

A assinatura do canal de versões e o SHA-256 do pacote são verificados antes da troca. Se houver uma falha, consulte `data/nightmare-update.log` e `data/launcher.log`.

### Preparar o Ultimate 1.5 para jogar online

**Nightmare Edition é o padrão de novos castelos.** Cada castelo mantém o disco e as regras com que foi criado.

**Continuar na 0.1.18** abre o último save da sala de descanso. Antes do primeiro save, saia pelo menu para gravar o histórico. Na volta, o jogo procura o ponto jogável mais recente em uma sala do castelo original, inclusive em partidas de versões anteriores. Se ainda não houve jogo, a campanha começa com as escolhas do castelo que você criou. Em **Carregar castelo**, escolha uma partida mais antiga para retomá-la.

O jogo reconhece o mesmo disco Ultimate 1.5 mesmo quando o identificador local mudou na instalação. A recuperação mantém o histórico intacto. Para registrar o progresso da equipe de forma permanente, salve numa sala de descanso.

#### Windows r16

Escolha a pasta, reserve 6 GB livres e clique em **Avançar**.

- **Instalação automática** · Clique em **Baixar e instalar**. O assistente aproveita os discos válidos que encontrar no PC e baixa os que faltam pelo Google Drive. Se o Drive falhar, o instalador tenta completar aquele arquivo pela VPS. O próximo disco começa pelo Drive.
- **Instalação manual** · Clique em **Baixar no Drive** ao lado de cada disco que falta. O navegador pode pedir confirmação. Reserve até 2,14 GB extras para os dois arquivos `.bin` e a ISO. Deixe os arquivos em **Downloads**, arraste-os para a janela ou use **Abrir pasta Importar**. Se aparecer **Arquivo incorreto**, substitua o disco indicado. Quando os três mostrarem **Validado**, clique em **Instalar**.

Nos dois modos, o assistente baixa o aplicativo (103 MB) da VPS e obtém a ferramenta de montagem. Em seguida, confere os arquivos, monta o Ultimate 1.5 e ativa a Nightmare Edition. Aguarde **Jogar agora**. A conversão de músicas e vozes pode levar alguns minutos mesmo após o download.

Se o download parar nas duas fontes, clique em **Retomar instalação** na mesma pasta. Para mudar de método, clique em **Voltar**. O botão **Ver registro** abre `data/nightmare-setup.log` com o progresso e a origem de cada download.

#### Arquivos para Mac e Linux r16

No Mac e no Linux, deixe as três imagens em **Downloads** antes de instalar. Em todos os sistemas, o assistente valida os arquivos, monta o disco no próprio computador e confere o SHA-256. Quando já existe um Ultimate compatível, ele é reutilizado.

| Jogo | Edição para a montagem automática | Arquivo |
| --- | --- | --- |
| Symphony of the Night | PlayStation EUA · SLUS-00067 | Faixa 1 em `.bin` |
| Dracula X | Saturn Japão · T-9527G (2M) | Faixa 1 em `.bin` |
| The Dracula X Chronicles | PSP EUA · ULUS-10277 | `.iso` |

A verificação manual no Windows usa BIN e ISO. Para importar ZIP sem senha, use a instalação automática ou os instaladores de Mac e Linux. Em **Downloads**, use nomes de ZIP que contenham Castlevania, Dracula, SOTN ou Akumajou. Na pasta **Importar** dentro da instalação, o nome do ZIP é livre. O assistente mantém os arquivos originais onde estavam. No Linux, tenha `curl`, `sha256sum` ou `shasum` e `unzip` ou `bsdtar`.

**No Mac e no Linux, se algum arquivo faltar**, coloque a cópia correspondente na pasta **Importar** dentro da instalação e abra o jogo. A preparação pendente continua automaticamente. O comando **Versões e mods → Preparar Ultimate 1.5** também permite repetir a verificação com o jogo aberto.

**Quem cria a sala** inicia um castelo novo em Story, confere **SOTN Ultimate 1.5** e **Nightmare Edition** e confirma **Start**. **Quem entra** usa **Cooperativo online → Join** com o código do anfitrião.

### Como acompanhar a preparação

A primeira montagem pode levar vários minutos. O launcher mostra o progresso estimado, a etapa e o tempo decorrido. No Windows, o instalador online também acompanha a montagem. A conversão de sons e músicas pode demorar mesmo sem mudança de percentual.

Abra `data/nightmare-setup.log` na pasta escolhida para instalar. Cada tentativa registra o horário, as etapas, o espaço livre e o resultado. As linhas “aguardando atualização” indicam que o monitor continua ativo. Uma nova contagem ou etapa confirma avanço da montagem. Ao final, procure `resultado=ready`. Se houver falha, guarde as últimas 15 linhas antes de tentar de novo. Revise os caminhos pessoais antes de compartilhar o trecho.

### Música do menu

O menu toca **Vampire Killer Remix 1**, tema do Underground Garden. Ao configurar o disco de Saturn, o jogo prepara a introdução e o trecho que se repete em `data/art/`. Sem essa faixa, o menu usa **Prayer**. Em Opções, use **Menu music** e **Menu volume** para desligar ou ajustar a música. As trilhas das fases continuam iguais.

### Aviso do macOS

O aplicativo ainda não tem assinatura Developer ID nem notarização da Apple. Compare o resultado de `shasum -a 256 ~/Downloads/Nightmare-Mac.zip` com o [SHA-256 deste repositório](installer/nightmare/online/SHA256SUMS.txt). Se você conhece e confia na origem, siga as [orientações da Apple](https://support.apple.com/pt-br/102445) em **Ajustes do Sistema → Privacidade e Segurança → Abrir Mesmo Assim** para esse aplicativo. Não desative o Gatekeeper.

### Começando a campanha

1. Abra **Jogar SOTN Nightmare** e crie um castelo novo.
2. O jogo seleciona **Nightmare Edition** com as novas áreas e a dificuldade ajustada. **Normal Version** mantém a progressão original.
3. Para jogar online, usem a mesma versão, o mesmo preset e a mesma edição. A chave de 500 de ouro vale para o grupo inteiro.
4. Compre a **Chave Jardim** do livreiro por 500 G. Na Entrada, sob as cortinas vermelhas do corredor dos lobos, salte para a primeira plataforma e depois para a varanda à direita. Dois pulos simples bastam. O piso continua livre. Também há um acesso pela estante ao lado do livreiro.
5. A fechadura fica vermelha enquanto falta o requisito e verde-água quando o caminho está livre. **Pouse, solte o direcional e ande até atravessar a porta.** Em grupo, fiquem próximos na mesma sala. Quem vir **Você guia o grupo** faz a travessia. Para voltar, caminhe para fora pela borda indicada no mapa. No castelo invertido os lados de saída se invertem.

Partidas anteriores conservam as regras com que foram criadas. A revisão 16 da Beta v0.1 é identificada como `0.1.16` no jogo.

### Pular a luta com Drácula

Na criação de um castelo **Nightmare Edition**, vá até **Prologo**, logo abaixo de **Edition**. Use ← ou → para escolher **Pular** e confirme na linha **Start**. A escolha do anfitrião vale para o grupo. Use a mesma versão em todos os computadores.

- **Pular** leva o grupo até a entrada do castelo. A transição usa o mesmo critério do retorno ao co-op, com vida cheia e sem bônus de velocidade.
- **Jogar** mantém a batalha. Nesse modo, **Start** no controle ou **Enter** no teclado durante a preparação pula somente o vídeo.

Se o nome ficou em branco, escolha o nome na tela do jogo e confirme com **Start**. A opção de pular continua valendo. Partidas salvas não mudam.

## As novas áreas da Nightmare Edition

São **44 salas e 104 telas adicionais em cada castelo**, com rotas próprias na versão invertida. No castelo normal, os cinco encontros abaixo fazem parte da campanha. Os chefes surpresa nos corredores podem ser evitados.

Nas cinco áreas novas, **Vampire Killer (Remix 1)** acompanha a exploração. **Festival of Servants** toca durante as duas fases de cada chefe. Após a vitória, volta **Vampire Killer**, inclusive ao revisitar a arena. Ao sair da área, você volta a ouvir a música do castelo.

Na **revisão 8**, o grupo encontra uma chave onde antes recebia cada poder. A primeira custa 500 G. Para pegar as outras, encoste na chave dourada depois de vencer o chefe anterior. A chave vale para a equipe e fica registrada no castelo. O poder só chega ao vencer o chefe da área aberta pela chave.

| Área | O que fazer | Chefe e recompensa |
| --- | --- | --- |
| [Jardim das Cinzas](https://vmi2988659.contaboserver.net/nightmare/beta-v0.1/Atlas-Jogavel.html#0-1-0) | Use a Chave Jardim na varanda dos lobos ou na estante do livreiro. Acenda as árvores 04, 06 e 11. A vitória libera o atalho do Laboratório após a Morte. Durante a luta, use os sinos e a luz do vitral. | **Jardineira Cega** · Joia da Abertura |
| [Arquivo das Molduras](https://vmi2988659.contaboserver.net/nightmare/beta-v0.1/Atlas-Jogavel.html#0-13-0) | Com a Joia, pegue a **Chave do Arquivo** no pedestal da Leap Stone na Torre de Menagem. Suba pelos degraus à direita ou volte às estantes da Biblioteca. A vitória libera o atalho da Torre do Relógio. Ative as estantes e atravesse a pintura entre presente e passado. | **Restaurador** · Salto duplo e Lente de Prata |
| [Aqueduto dos Afogados](https://vmi2988659.contaboserver.net/nightmare/beta-v0.1/Atlas-Jogavel.html#0-21-0) | Após o Restaurador, vença o Minotauro e o Lobisomem no Coliseu. Pegue a **Chave do Aqueduto** no lugar da Forma de Névoa. Suba pela corrente ou volte à rampa das Cavernas. A vitória libera o atalho da Muralha. Abra as válvulas para levantar as pontes até o porto. | **Barqueiro de Chumbo** · Forma de Névoa e Contrapeso |
| [Aldeia sem Amanhã](https://vmi2988659.contaboserver.net/nightmare/beta-v0.1/Atlas-Jogavel.html#0-29-0) | Atravesse a grade da Biblioteca em névoa. Pegue a **Chave da Aldeia** no lugar da Alma de Morcego e suba à porta à esquerda. Na sala 19 do Arquivo, salte para o peitoril do retrato e caminhe à esquerda. A cada 90 segundos o relógio chama você de volta à praça. As memórias resgatadas permanecem. | **Carrilhoneiro** · Alma de Morcego e Carta de Lisa |
| [Observatório do Eclipse](https://vmi2988659.contaboserver.net/nightmare/beta-v0.1/Atlas-Jogavel.html#0-37-0) | Voe até o alto da Torre de Menagem e pegue a **Chave do Eclipse** no lugar do Poder da Névoa, à esquerda. Volte ao pilar acima da patrulha. Volte à forma humana e suba até a porta à direita. Alinhe os três anéis e suba à cúpula. | **Astrônomo Cego** · Poder da Névoa (duração prolongada) e acesso à escada de Richter |

Nas correntes, toque **↑** ou **↓** para chamar o elevador. É possível recuar antes de cada chefe. A vitória no Observatório libera o caminho até Richter. Os Óculos Sagrados continuam necessários para salvá-lo.

## Dificuldade cooperativa

| Atributo | Solo | Dupla | Trio |
| --- | ---: | ---: | ---: |
| Vida dos inimigos comuns | 1× | 2× | 3× |
| Vida dos chefes | 1× | 3× | 6× |
| Ataque antes da defesa | 1× | 1,5× | 2× |

Há patrulhas diferentes e reforços nas arenas conforme o grupo. A esfera que controla Richter conserva os valores originais. O bestiário permite comparar os atributos, assistir aos ataques em câmera lenta e examinar os sprites de 15 inimigos e 5 chefes nos dois castelos.

### Novidades da revisão 8

A revisão 12 do instalador Windows mantém a campanha da revisão 8. Todos na sala devem usar o mesmo disco Ultimate 1.5. Quem já preparou o Ultimate 1.5 pode atualizar na mesma pasta.

A revisão 8 acrescenta as cinco chaves, portas em patamares e a opção de pular o prólogo de Drácula em castelos novos. Para testar a sequência desde o começo, crie um novo castelo em **Story**.

Encostar no corpo de um inimigo das cinco alas tira HP. Cada chefe volta uma vez com dois terços da vida inicial do grupo. A primeira queda dá tempo para se reposicionar. A recompensa chega após a segunda derrota. Veja [as cinco transformações e como desviar](experiments/cinzas/LEIA-ME.md#contato-e-segunda-vida).

## Estado da beta

A campanha foi testada por trechos, com sessões locais para até três jogadores. Parte dos testes cooperativos usa vida elevada para conferir as recompensas.

O [teste da r16 no Windows](https://github.com/helio2323/sotn-online-nightmare/actions/runs/49645275891) verificou instalação, reinstalação e atualização do jogo em uma cópia descartável. A verificação rejeitou um aviso adulterado. A troca preservou o save de teste e solicitou a reabertura sem baixar os discos.

Os dois modos da r15.1 chegaram a **Jogar agora** em instalações limpas no Windows Server 2022. O [teste automático](https://github.com/helio2323/sotn-online-nightmare/actions/runs/49638631845) baixou os três discos pelo Google Drive. O [teste manual](https://github.com/helio2323/sotn-online-nightmare/actions/runs/49638636919) usou arquivos locais, recusou uma ISO de PSP corrompida e identificou a substituição. Ambos verificaram o Ultimate 1.5, o atalho e um castelo Nightmare novo. Dois jogadores simulados pularam o prólogo e se moveram na Entrada.

Ainda faltam uma campanha completa pela internet e a validação com controles físicos no Windows 10 ou 11. Ao relatar uma falha, inclua a versão, o sistema, a sala e o número de jogadores.

## Projeto e créditos

Projeto de fãs baseado em [SOTN Co-op](https://github.com/tucker-bower/sotn-coop) e [SOTN Ultimate](https://github.com/renanbianchi/sotn-ultimate). Sem afiliação com a Konami. *Castlevania* e *Symphony of the Night* pertencem aos respectivos titulares.

[Documentação e créditos do projeto original](README-UPSTREAM.md) · [Instalador](installer/nightmare/README.md) · [Áreas e ferramentas](experiments/cinzas/README.md) · [Licença AGPL v3](LICENSE) · [Licenças de terceiros](NOTICE)
