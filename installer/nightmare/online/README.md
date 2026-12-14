# Instaladores online da Nightmare Edition

| Arquivo | Função |
| --- | --- |
| `index.html` | Página pública de download, servida em `/nightmare/`. |
| `build.py` | Confere os pacotes locais e gera os três assistentes com o endereço, tamanho e SHA-256 fixados. |
| `main.swift` | Janela do macOS, escolha da pasta, progresso e abertura do launcher. |
| `download.sh` | Download por HTTPS, interface Zenity ou terminal no Linux e integração com o instalador local de macOS e Linux. |
| `windows.c` | Interface Win32, download WinHTTP e conferência SHA-256 antes da execução do instalador completo. |

## Gerar os assistentes

Use um Mac Apple Silicon com Python 3.11 ou posterior, Swift e LLVM-MinGW no PATH. Prepare uma pasta com o ZIP do Mac, o ZIP do Linux e o executável completo de Windows produzido por `build_windows_setup.py`. Inclua `SHA256SUMS.txt` com os três hashes calculados na máquina de compilação confiável. O endereço HTTPS deve apontar para essa mesma versão no servidor.

```sh
python3 installer/nightmare/online/build.py "$PACOTES" "$URL_HTTPS_DA_VERSAO" "$CLIENTES"
cd "$CLIENTES"
shasum -a 256 Nightmare-* > SHA256SUMS.txt
```

A opção `--shell-only` gera apenas os scripts Unix. O arquivo intermediário `download-mac.sh` fica dentro do aplicativo na distribuição. Não o publique como instalador independente. A assinatura local do aplicativo permite verificar o pacote no Mac de compilação. Ela não substitui a assinatura Developer ID nem a notarização.

## Publicar uma versão

Mantenha os pacotes completos em um caminho imutável. Publique somente os três assistentes, o arquivo de hashes e os guias na pasta indicada em `index.html`. A Beta v0.1 usa `beta-v0.1/` para os clientes e `0.1.0-local9/` para os pacotes. Cada versão nova precisa de novos links, hashes e identificação na interface.

Gere o bestiário, o atlas e a jornada como descrito em [cinzas](../../../experiments/cinzas/README.md). A capa fica em `launcher/assets/nightmare/eclipse.png`. O servidor só precisa servir arquivos estáticos por HTTPS. Não inclua imagens de discos, credenciais ou dados de jogadores.

## Ícones e atalhos da revisão 2

A revisão 2 mantém os pacotes de jogo da Beta v0.1. Só os assistentes ficam em `beta-v0.1-r2/`. Use os hashes de [SHA256SUMS.txt](SHA256SUMS.txt) para verificar os downloads públicos dessa compilação. Uma nova compilação pode gerar outros hashes.

| Arquivo | Função |
| --- | --- |
| `Nightmare.png` e `linux.png` | Emblema original e sua versão compacta para Linux. |
| `icons.sh` | Gera ICNS e ICO com sips, iconutil e Node.js. |
| `mac_bundle.py` | Monta o instalador e assina primeiro o aplicativo de jogo aninhado. |
| `game.swift` | Executa o launcher instalado ao lado do aplicativo. |
| `shortcuts.swift` | Instala o aplicativo e cria um alias opcional no Finder. |

Para uma distribuição notarizada, compile com um certificado **Developer ID Application** em `NIGHTMARE_DEVELOPER_ID`. Use o [processo de notarização da Apple](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) e valide o resultado antes de publicar. A assinatura local de desenvolvimento não substitui essa etapa.
