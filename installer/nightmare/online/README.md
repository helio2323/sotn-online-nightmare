# Instaladores online da Nightmare Edition

| Arquivo | Função |
| --- | --- |
| `index.html` | Página pública de download, servida em `/nightmare/`. |
| `build.py` | Confere os pacotes locais e gera os três assistentes com o endereço, tamanho e SHA-256 fixados. |
| `main.swift` | Janela do macOS, escolha da pasta, progresso e abertura do launcher. |
| `download.sh` | Download por HTTPS, interface Zenity ou terminal no Linux e integração com o instalador local de macOS e Linux. |
| `windows_discs.h` | Detecção local e verificação SHA-256 dos arquivos do Drive em segundo plano. |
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

Mantenha os pacotes completos em um caminho imutável. Publique somente os três assistentes, o arquivo de hashes e os guias na pasta indicada em `index.html`. Windows r13 usa o bucket `sotn-nightmare` do MinIO com `beta-v0.1-r13/` e `0.1.0-local18/`. A revisão 8 de Mac e Linux usa `beta-v0.1-r8/` para os clientes e `0.1.0-local15/` para os pacotes. O bestiário permanece em `beta-v0.1-r7/` e o atlas em `beta-v0.1/`. Cada versão nova precisa de novos links, hashes e identificação na interface.

Gere o bestiário, o atlas e a jornada como descrito em [cinzas](../../../experiments/cinzas/README.md). A capa fica em `launcher/assets/nightmare/eclipse.png`. O servidor só precisa servir arquivos estáticos por HTTPS. Não inclua imagens de discos, credenciais ou dados de jogadores.

## Ícones e atalhos da revisão 2

A revisão 2 mantém os pacotes de jogo da Beta v0.1. Só os assistentes ficam em `beta-v0.1-r2/`. O arquivo [SHA256SUMS.txt](SHA256SUMS.txt) acompanha a revisão pública mais recente. Uma nova compilação pode gerar outros hashes.

| Arquivo | Função |
| --- | --- |
| `Nightmare.png` e `linux.png` | Emblema original e sua versão compacta para Linux. |
| `icons.sh` | Gera ICNS e ICO com sips, iconutil e Node.js. |
| `mac_bundle.py` | Monta o instalador e assina primeiro o aplicativo de jogo aninhado. |
| `game.swift` | Executa o launcher instalado ao lado do aplicativo. |
| `shortcuts.swift` | Instala o aplicativo e cria um alias opcional no Finder. |

## Distribuição para macOS

Por padrão a compilação local usa assinatura ad hoc. Para [notarizar pela Apple](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow), configure o certificado **Developer ID Application** com a chave privada no Mac de compilação e salve as credenciais interativamente com `xcrun notarytool store-credentials Nightmare`. Use uma pasta de saída nova.

- Defina `NIGHTMARE_DEVELOPER_ID` com o nome completo exibido por `security find-identity -v -p codesigning`, incluindo o prefixo `Developer ID Application: `.
- Defina `NIGHTMARE_NOTARY_PROFILE=Nightmare` para habilitar o envio à Apple durante a compilação. Essa variável contém apenas o nome do perfil no Chaves.
- O processo assina com Hardened Runtime e carimbo de tempo, envia o aplicativo de jogo e depois o instalador, anexa os comprovantes e verifica cada aplicativo com `stapler`, `codesign` e `spctl`. O ZIP de distribuição só é gerado depois dessas verificações.
- O pacote de execução baixado da VPS é separado. Valide também a assinatura dos executáveis e bibliotecas desse pacote e teste a instalação pela internet em um segundo Mac antes de anunciar a distribuição como verificada.

## Windows r13

O assistente abre os links públicos de leitura da tabela `DRIVE` em `build.py`. A geração usa
os tamanhos e SHA-256 de `DISCS` em `launcher/nightmare_setup.py`. O verificador Win32
monitora Downloads, Importar e os discos já instalados. Também aceita arquivos soltos na janela.
A comparação em segundo plano não grava nas imagens de origem. A verificação manual limpa o cache.

O instalador recebe as seleções em `NIGHTMARE_INPUT_PS1`, `NIGHTMARE_INPUT_SATURN` e
`NIGHTMARE_INPUT_PSP` e confere o conteúdo novamente ao copiar. No modo
`NIGHTMARE_SOURCE=drive`, qualquer disco ausente interrompe a preparação. No modo servidor,
a busca de discos faltantes usa `disc-v1/` no MinIO e retoma transferências parciais em
`data/.nightmare-downloads`. Ambos baixam o programa e a ferramenta de montagem.

O workflow de Windows usa arquivos idênticos do espelho para simular o término dos downloads do
navegador. Confere a recusa de uma ISO de tamanho correto com conteúdo inválido, a substituição
automática, o atalho e uma campanha local com dois jogadores. As páginas do Drive são verificadas
separadamente. Nenhum disco faz parte do Git ou dos artefatos do workflow.
