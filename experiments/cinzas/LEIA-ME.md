# Jardim das Cinzas — protótipo local

Abra **Testar Jardim das Cinzas.command** na pasta Castlevania. Cada nova execução parte de uma cópia descartável do estado de teste do Laboratório do Ultimate Co-op 1.5. A sala 00 é exclusiva de validação. As salas 01 a 12 formam a área desenhada.

| Ação | Teclado | Controle |
|---|---|---|
| Andar e usar passagem | Setas | Direcional |
| Pular | Z | Botão inferior |
| Sala anterior ou próxima | Q ou E | L1 ou R1 |
| Testar uma das quatro criaturas | 1, 2, 3, 4 | L2 ou R2 |
| Voltar ao corredor de teste | 0 | L1 na sala 01 |
| Ativar ou desativar dano | H | Select |
| Recomeçar a sala | R | Start |
| Encerrar | Esc | Fechar a janela |

Use a direção indicada quando o nome da sala vizinha aparecer no topo. Para subir, chegue perto das correntes e pressione para cima. As passagens internas conservam o HP. Os atalhos iniciam um novo teste com 85 HP. Desligue o dano para atravessar os personagens sem recuo.

## O que está em teste

O jogo desenha as salas com páginas de textura de 4 bits, paletas e blocos de 16 px. A sessão temporária substitui as camadas de uma sala de teste. Os desenhos dos inimigos fazem parte da camada fixa e acompanham entidades de contato do próprio jogo. O motor calcula o dano, a invulnerabilidade e o recuo. As plataformas são atravessáveis por baixo. A troca entre salas é controlada pelo protótipo, com reinício de estado e áudio a cada sala. As colisões de detalhes, o combate dos inimigos, os enigmas, o salvamento, o mapa interno do castelo e as saídas externas ainda não estão integrados. Só há um jogador local.

O protótipo usa a instalação, o disco e o estado de teste já presentes no SSD. O disco e os saves da campanha ficam intactos. A validação usa a mesma base e chama o emulador sem janela.
