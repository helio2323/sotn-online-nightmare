# Lobby do Nightmare

O anfitrião continua sendo a referência para o castelo. A VPS associa cada participante a uma vaga e encaminha datagramas entre os participantes ativos. Ela não executa o emulador nem grava os saves. Use uma região com baixa latência para o grupo.

| Arquivo | Função |
|---|---|
| `lobby.py` | Salas e roteamento UDP em memória |
| `install.sh` | Instalação no Linux com systemd e UFW |
| `nightmare-lobby.service` | Serviço isolado com usuário dinâmico e limites |

## Trocar de VPS

1. Use um Linux com Python 3.11+, systemd e ufw. Copie `server/` e `link/lobby_wire.py` mantendo a estrutura. Na raiz, execute `sudo sh server/install.sh`. Se o provedor filtrar portas, permita UDP 47882 de entrada. O serviço escuta IPv4. O instalador reinicia o serviço caso já exista.
2. Confira `systemctl status nightmare-lobby` e `journalctl -u nightmare-lobby -f`. Teste dois clientes com `NIGHTMARE_LOBBY=nome-da-nova-vps:47882` no ambiente dos dois. Crie a sala, jogue, saia e reentre. Compare o ping e os movimentos dos dois personagens.
3. No computador de publicação, assine o canal com `installer/nightmare/online/sign_channel.py`, os mesmos ZIPs da versão ativa, as notas e `--lobby nome-da-nova-vps:47882`. Confira a assinatura e publique o arquivo `channel.json` em main. Mantenha a chave privada apenas no computador de publicação. Não precisa recompilar os clientes 0.1.20 ou posteriores.
4. A consulta assinada ao abrir o jogo atualiza o endereço até para quem já está na versão atual. Aguarde a consulta antes de entrar no online. A variável de ambiente tem prioridade. Uma sala já aberta usa o endereço inicial. Para trocar sem interromper partidas, mantenha a VPS anterior até as salas ficarem vazias. Para reverter, assine de novo com o endereço anterior.
5. Depois da migração, no servidor antigo, use `sudo systemctl disable --now nightmare-lobby` e `sudo ufw delete allow proto udp from 0.0.0.0/0 to any port 47882`. O serviço de downloads é independente.

A cada 30 segundos o log registra apenas contadores agregados. As vagas inativas deixam de receber dados após oito segundos sem confirmação e ficam reservadas até três minutos após o último contato. O retorno do anfitrião exige reabrir o mesmo castelo. Se ambos saírem, os arquivos locais mantêm o progresso.

O protocolo valida a origem por desafio UDP antes de alocar uma vaga e limita tráfego por IP. Os clientes autenticam os dados do jogo com uma chave derivada do código compartilhado. Não há criptografia do conteúdo. Compartilhe o código somente com os participantes.
