# Jardim das Cinzas · Elevadores e combates

Abra **Testar Jardim das Cinzas.command** no SSD. O protótipo inicia no Vestíbulo (01) com 85 HP. A campanha e os arquivos de save ficam intactos.

| Ação | Teclado | Controle |
|---|---|---|
| Andar e usar passagens | Setas | Direcional |
| Pular | Z | Botão inferior |
| Atacar | X | Botão esquerdo |
| Abrir o mapa de pausa | Tab | Select |
| Testar outra sala | Q / E | L1 / R1 |
| Alternar dano recebido | H | L2 |
| Reiniciar sala | R | Start |
| Sair | Esc | Fechar janela |

## Três percursos para experimentar

1. **Vestíbulo → Galeria**. Aguarde o disparo e dê um passo para o lado. Pule até a flor e ataque quando ela recuar para morder. A barra superior mostra se houve toque. O HP permanece intacto. Na Galeria, experimente passar sob a ponte e depois voltar por cima.
2. **Poço → Fonte → Pátio**. Na primeira abertura da Galeria, pressione ↑ e repita no poço. Siga à esquerda na Fonte. Suba a escadaria do Pátio andando à esquerda. No alto, salte para a varanda da direita. Pressione ↑ junto às correntes para alcançar o Campanário ou cruze a varanda até a sala 12. A lápide depois da Jardineira abre a volta à sala 02 com ↑.
3. **Campanário → Estufa → Viveiro**. Suba a escadaria à direita, atravesse a Estufa e use ↓ entre as correntes do Portão. Desça novamente no Corredor dos Reflexos. No fundo do Viveiro, ative o espelho com ↑ para abrir a volta à Fonte.

## Testar os encontros

O dano recebido começa ligado. A perda de HP aparece em vermelho no canto direito. Os ataques do jogador já funcionam. Acione o elevador com um toque no direcional junto às correntes. A plataforma termina o trajeto sozinha.

- A Mariposa mira antes do mergulho. Saia da marca e ataque ao pousar.
- O Vigia aquece a lanterna e varre a plataforma. Salte sobre o feixe ou interrompa a preparação.
- Acenda as três árvores com ↑ no tronco. Estão na sala 04 ao nível da água, na varanda da 06 e no patamar central da 11.
- Na sala 12, a Jardineira segue os passos e fica exposta após atacar. Use ↑ sob um dos dois sinos centrais para distraí-la. Com as árvores acesas, o vitral a atordoa quando ela cruza a luz. Ao chegar à metade da vida, ela emenda a varredura com um pilar e chama a rosa de volta.

Este laboratório é solo. A nave fica aberta para testar o chefe diretamente. O mapa acompanha a sessão. Visitas, luzes e atalhos se perdem ao fechar. O teste usa uma cópia temporária do estado do Laboratório e preserva a campanha.


## Treino da Jardineira Cega

No ambiente local de teste, defina `JARDIM_GAME_DIR` com a pasta de dados e estados do Ultimate Co-op e execute `python jardim.py --jardineira`. O treino abre a sala 12 com as três árvores acesas e o dano ao jogador ligado. Use **G** para testar a coroa da fase atual, **H / L2** para alternar o dano, **F / R2** para testar a fúria da primeira vida, **V** para acionar a ressurreição, **R / Start** para reiniciar o duelo e **Esc** para sair. O treino não grava uma partida.

| Sinal | Ataque | Esquiva |
|---|---|---|
| Ela puxa o cajado para trás e surgem brotos perto dos pés | Varredura | Salte. Na segunda fase, saia da marca do pilar ao pousar. |
| Ela levanta o cajado e duas luzes se juntam no chão | Pilar de raízes | Saia da marca. O pilar fica no ponto onde ela ouviu o passo. |
| O cajado fica na horizontal e surge uma fileira de espinhos no ar | Corte de seda | Agache-se até ela passar. Vire-se e ataque na freada. |
| Uma rosa desabrocha diante da mão | Rosa de luto | Pule sobre a flor. Na segunda fase, agache-se quando ela subir e voltar. |

O contato com o corpo tira vida mesmo quando ela está parada ou protegida. A cauda do vestido e o círculo dourado são decorativos. No avanço aéreo, agache-se até ela passar.

- **75% e 25% de vida**. A coroa de espinhos bloqueia os golpes por 64 e 86 quadros, respectivamente. Se a equipe ficar em silêncio desde o início da guarda, ela se ajoelha ao final. Um passo audível marca onde o próximo pilar vai subir. O sino ou a luz do vitral podem quebrar a guarda se estiverem disponíveis.
- **50% da primeira vida**. A fúria dura 60 quadros e não pode ser interrompida. Um golpe que cruza os dois primeiros limites de uma vez inicia a fúria diretamente.

A estrela no peito indica uma abertura para contra-atacar. Fora do círculo dourado é possível acertá-la mesmo durante um ataque. Na partida cooperativa, a Jardineira alterna entre os jogadores que fazem barulho. Quando ela se prepara para atacar, o alvo já está definido.


### Rainha dos Espinhos

A primeira derrota fecha a Jardineira em uma rosa por 126 quadros. O botão é inofensivo e invulnerável. A chefe renasce de vermelho, com dois terços da vida inicial. Só a segunda derrota libera a passagem e a recompensa.

| Castelo normal | Solo | Dupla | Trio |
|---|---:|---:|---:|
| Jardineira | 480 | 1.440 | 2.880 |
| Rainha | 320 | 960 | 1.920 |

A Chuva de Rosas marca três pontos fixos. Saia das marcas e espere a terceira flor atingir o chão para se aproximar. O contato com o corpo continua causando dano, inclusive durante a coroa a 25% da segunda barra.

Use a mesma revisão de desenvolvimento em todos os computadores da sala. A edição anterior desconhece os novos estados e desenhos.

## Contato e segunda vida

Nas cinco alas, o corpo de um inimigo vivo pode tirar HP mesmo entre golpes. O dano fica suspenso no elevador e durante a transformação. No treino do Jardim, H ou L2 alterna o dano de corpo e de ataques juntos.

Cada chefe retorna uma vez, com dois terços do HP da primeira vida, arredondados para baixo. A proporção vale para um, dois ou três jogadores e para os dois castelos. A vitória e a recompensa só contam após a segunda derrota.

| Ala | Segunda forma | Como desviar |
| --- | --- | --- |
| Jardim das Cinzas | Rainha dos Espinhos | Saia das marcas da chuva de rosas. |
| Arquivo das Molduras | Devorador de Telas | Abaixe-se na primeira passagem e salte na volta. |
| Aqueduto dos Afogados | Leviatã Afogado | Saia do centro e volte depois da primeira coluna de água. |
| Aldeia sem Amanhã | Colosso de Bronze | Espere o punho descer para saltar a onda. |
| Observatório do Eclipse | Serafim do Eclipse | Saia da coluna e abaixe-se sob a faixa horizontal. |

No cooperativo, use a mesma versão do aplicativo nos dois computadores. O disco Ultimate 1.5 existente continua válido.
