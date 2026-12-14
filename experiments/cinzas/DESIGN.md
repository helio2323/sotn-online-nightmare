# Jardim das Cinzas · Revisão de percurso

## O que foi medido

No corredor plano do Ultimate Co-op, andando para a direita a partir do repouso, segurar o pulo por 3, 12 e 35 quadros deu saltos de 17, 50 e 72 px de altura. Na volta à mesma altura, o alcance foi 34, 63 e 94 px. Saltos em altura diferente têm outro alcance. Reservei subidas de 48 e 64 px para acessar as galerias. A rota inferior mantém uma passagem ampla.

Na versão anterior, 54 das 67 plataformas de mão única tinham até 80 px. O novo desenho usa 12 trechos desse tipo, 9 patamares maciços e 8 lances inclinados. A escada usa planos de colisão diagonais do jogo. Os degraus de pedra e latão são a indicação visual.

Para comparar com o castelo normal, examinei os blocos de colisão de 15 áreas da cópia americana de PS1 disponível localmente. A amostra tem 277 layouts distintos por endereço dentro de cada área com pelo menos uma superfície detectável. Destes, 96 são mais largos do que altos e 51 são mais altos do que largos. Em 58 encontrei o tipo de bloco 0xE7, usado nas bases atravessáveis do protótipo. A leitura ignora elementos dinâmicos, variantes de colisão e outras versões. Esses totais descrevem a amostra, não o número oficial de salas.

## Decisões de desenho

A equipe original descreve como o acesso a uma sala mudou quando uma plataforma móvel deu lugar a uma exigência de salto duplo. Mantive a subida principal acessível com o movimento atual e reservei os saltos de precisão para as rotas opcionais. [Entrevista com os desenvolvedores de Symphony of the Night, 1997](https://shmuplations.com/symphony/).

A Team Cherry descreve protótipos rápidos de circulação e o cuidado com lugares próximos que exigem desvios longos. As duas voltas do Jardim agora se abrem depois da exploração. A nave devolve o jogador à galeria, e o viveiro devolve à fonte. Os 11 segmentos originais formavam uma árvore. Os 13 atuais formam dois circuitos independentes. [Entrevista da PC Gamer sobre o mapa de Hollow Knight](https://www.pcgamer.com/how-to-design-a-great-metroidvania-map/).

O ritmo alterna entre avanço livre, escolha de altura e pausa. Na sala 02 o Lírio ocupa o chão e o Vigia está no alto. Na sala 08, a posição das ameaças muda. As salas 05, 10 e 12 preservam linhas de visão compridas. O desenho usa a medição do movimento e a legibilidade das rotas como critérios de teste. [Métricas de movimento](https://book.leveldesignbook.com/process/blockout/metrics) e [circulação](https://book.leveldesignbook.com/process/layout/flow) em The Level Design Book.

## Lírio Voraz

A planta recua por 27 quadros antes da mordida. À distância ergue a cabeça e prepara o disparo por 40 quadros. A semente percorre um arco em até 48 quadros e mira a posição registrada ao preparar o ataque. Um golpe ativo durante a preparação atordoa a planta por 56 quadros. O teste permite alternar o dano recebido, e cada inimigo pode ser derrotado.

## Verificação

O percurso automatizado usa o controle do emulador sem carregar salas diretamente. Verifica as 26 travessias direcionadas, o desembarque nas varandas e os 85 HP a cada quadro. O teste de ataques cobre mordida, interrupção, semente e esquiva. Esses testes deixam para o jogador avaliar ritmo, conforto de aterrissagem e leitura visual.

## Combate e navegação

Os valores abaixo são HP / ATQ antes da defesa. O ensaio local usa uma pessoa. Os fatores para grupo estão cobertos por teste de cálculo.

| Inimigo | Solo | Dupla | Trio |
|---|---|---|---|
| Lírio | 32 / 10 | 64 / 15 | 96 / 20 |
| Mariposa | 44 / 12 | 88 / 18 | 132 / 24 |
| Vigia | 78 / 15 | 156 / 23 | 234 / 30 |
| Jardineira | 480 / 22 | 1440 / 33 | 2880 / 44 |

O elevador usa uma curva de partida e frenagem e mantém os sensores de apoio durante o trajeto. A sala de destino continua usando a colisão do jogo. Os 26 sentidos de passagem fazem parte de percurso.py. O teste confrontos.py mede o contato com os golpes e força o limiar da segunda fase para verificar a transição.
