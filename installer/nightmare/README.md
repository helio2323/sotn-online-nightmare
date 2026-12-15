# Instalador do SOTN Online Nightmare (`installer/nightmare/`)

Instala a versão desktop no macOS, Windows ou Linux com o Python incluído no pacote.
O pacote local permite instalar o aplicativo offline. A primeira preparação do Ultimate
requer acesso à internet para obter a ferramenta verificada. A atualização troca `app/`
e `python/`, mantendo os saves e os discos de `data/`.

| Arquivo | Para quê |
|---|---|
| `tests/desktop_upgrade.py` | Testa o canal assinado, a troca do programa e o pedido de reinício numa cópia descartável. |
| `tests/test_channel.py` | Testa o aviso, a integridade do pacote e a preservação de dados sem conexão. |
| `nightmare_pad.c` | Adaptador USB do controle 3537:1040 no Mac, compilado na preparação do pacote. |
| `tests/windows_smoke.py` | Instalação e execução do Python, núcleo e Node no Windows do GitHub Actions com dados sintéticos. |
| `tests/test_download.py` | Confirmação do Drive, retomada pela VPS, verificação de SHA-256 e importação manual. |
| `tests/windows_online.py` | Abre o assistente publicado em uma pasta vazia no Windows e verifica a montagem e o atalho. |
| `tests/windows_play.py` | Cria um castelo com dois jogadores simulados e confere a movimentação após pular o prólogo. |
| `tests/test_progress.py` | Progresso monotônico, respostas parciais e erros de gravação. |
| `tests/test_auto_ultimate.py` | Testes com discos sintéticos, ZIPs, retomada e migração do co-op básico. |
| `nightmare_install.py` | o instalador (só stdlib; janela Tk em PT-BR quando há Tk, senão terminal) |
| `build_package.py` | gera o pacote a partir do stage do release (integração no build) |
| `instalar.sh` | inicializador macOS (copiado como `instalar.command`) e Linux |
| `build_windows_setup.py` + `windows_setup.c` | Executável x64 único que inclui o ZIP validado e executa o instalador com o Python privado. |
| `instalar.bat` + `instalar.ps1` | inicializador Windows sem Inno (o caminho oficial continua sendo o `.exe`) |
| `sotn-nightmare.iss` | o `installer/sotn-coop.iss` do upstream adaptado (AppId próprio, PT-BR) |
| `nightmare-distribuicao.exemplo.json` | exemplo de configuração para downloads pelo Python |
| `tests/test_nightmare_install.py` | testes com pacotes sintéticos |

## Instaladores pela internet

A [página da Beta v0.1](https://vmi2988659.contaboserver.net/nightmare/) oferece assistentes leves para os três sistemas. Veja [como gerar os clientes](online/README.md). Eles verificam o download da versão escolhida antes de iniciar o instalador local. Os dois fluxos usam a mesma regra de preservação da pasta `data/`.

## O pacote

`SOTN-Nightmare-<versão>-<windows|macos|linux>.zip` + `SHA256SUMS.txt` (o formato do
`scripts/release.py`). Dentro: o stage do release sem alterações (`app/`, `python/`), o instalador em
`app/installer/nightmare/` (para o launcher poder se atualizar depois) e `nightmare-manifest.json`
(produto, formato, versão, plataforma, SHA256 e tamanho de cada arquivo, caminhos a preservar).

O instalador recusa: SHA256 do zip diferente do `SHA256SUMS.txt`/`--sha256`, arquivo cujo SHA256
não bate com o manifesto, zip truncado, caminhos com `..`/absolutos/links, qualquer coisa fora de
`app/` e `python/` (um pacote nunca traz `data/`), dados de jogo (`.cue`, `.iso`, `.bin` que não
seja a OpenBIOS, savestates, cartões), produto diferente (pacotes do SOTN Co-op) e outra
plataforma. Também recusa instalar numa pasta com outra instalação (o SOTN Co-op do upstream) ou
com arquivos alheios. Tudo é conferido numa pasta temporária dentro do destino antes da troca; se a
troca falha, a versão anterior volta; uma instalação interrompida é arrumada na próxima execução.

Após a instalação, `launcher/nightmare_setup.py` procura imagens compatíveis nos caminhos
configurados, em `data/discs`, em `Importar` e em `Downloads`. Cada imagem e o resultado
passam por SHA-256. O status fica em `data/nightmare-setup.txt`, com as etapas e erros em `data/nightmare-setup.log`. O instalador Windows acompanha a estimativa em `data/nightmare-progress.txt`. O instalador seleciona o Ultimate após a validação, inclusive ao atualizar uma instalação
que usava outro preset. O launcher retoma automaticamente uma montagem pendente ao abrir.
Depois de `ready`, trocar de preset pelo menu continua valendo nas próximas aberturas. Consulte [os formatos e regiões](../../README.md#preparar-o-ultimate-15-para-jogar-online).

## Preparar o pacote local para desktop

Use uma pasta nova para cada montagem. O diretório de release contém os patches, a OpenBIOS,
o mapa e os símbolos da mesma versão do co-op. A pasta de dependências deve conter pygame-ce,
libretro.py, Pillow e certifi compatíveis com o Python portátil e o sistema de destino.

```sh
NM=installer/nightmare
python3 "$NM/stage_desktop.py" --folder "$STAGE" --release "$RELEASE" \
  --runtime "$RUNTIME" --wheels "$WHEELS" --core "$SWANSTATION" --node "$NODE_DIST"
python3 "$NM/build_package.py" --stage "$STAGE" --versao 0.1.0-local2 \
  --plataforma macos --arquitetura arm64 --saida "$OUT"
```

Use `--plataforma linux --arquitetura x86_64` com o núcleo .so. Para Windows, use
`--plataforma windows --arquitetura x86_64`, a DLL e a distribuição embutida do Python
com python.exe e pythonw.exe. O script gera o arquivo ._pth para o launcher e seus processos.
O diretório NODE_DIST é a distribuição oficial do Node.js v22.23.4 descompactada, com
LICENSE e bin/node ou node.exe. O build e o instalador conferem os hashes por plataforma.
Somente esses binários podem passar do limite de 64 MiB por arquivo.

Para gerar o instalador único do Windows, use a pasta de saída do ZIP de Windows x64.
Com LLVM-MinGW no PATH e Python 3.11 ou superior, rode `python3 "$NM/build_windows_setup.py" "$OUT"`.
O arquivo terminado em `-setup.exe` funciona sozinho. O arquivo `.exe.sha256` permite conferir a cópia.
O processo roda na conta do jogador e usa um diretório temporário exclusivo para o interpretador.
A instalação interativa pede o destino no terminal. Um teste automatizado pode fornecer
`--sem-gui --sim --destino "C:\Teste local"`. Para uma atualização, feche o jogo e use o mesmo destino.

 A pasta data do jogador
fica fora do pacote. Para o Ultimate 1.5, a montagem baixa a ferramenta verificada do projeto e usa as imagens do jogador para PlayStation (EUA), Saturn (Japão) e PSP (EUA).

## Integração no build

No `scripts/build_release.sh`, depois de "no game data in the installer":

```sh
NM="$MOD/installer/nightmare"
python3 "$NM/build_package.py" --stage "$STAGE" --versao "$VERSION" --plataforma windows \
    --saida "$OUT/nightmare" --iss "$OUT"
mkdir -p "$STAGE/app/installer/nightmare" && cp "$NM/nightmare_install.py" "$STAGE/app/installer/nightmare/"
(cd "$OUT" && "$EMU/InnoSetup/ISCC.exe" /Q "/DVersion=$VERSION" "/DStage=$(W "$STAGE")" "/DOut=$(W "$OUT")" "sotn-nightmare.iss" </dev/null)
```

Para macOS e Linux, o mesmo `build_package.py --plataforma macos|linux` com um stage cujo
`python/` seja um Python relocável da plataforma (com `python/bin/python3` e as dependências do
launcher em `site-packages`). Sem ele, o `build_package.py` recusa o pacote. Opções:
`--arquitetura arm64 --arquitetura x86_64` (o instalador confere) e `--preservar app/<caminho>` (um
caminho que a atualização leva da versão anterior, se o launcher gravar algo dentro de `app/`).

No `scripts/release.py`, envie como assets do release o zip, o inicializador da plataforma e o
`COMO-INSTALAR.txt`; junte as linhas do `SHA256SUMS.txt` gerado ao `SHA256SUMS.txt` do release.

## Instalação pelo GitHub no Windows

O [README do projeto](../../README.md#instalação) aponta para o assistente `Nightmare-Windows.exe`.
Na r16, escolha a pasta e clique em **Avançar**. A **Instalação automática** já vem selecionada.
Clique em **Baixar e instalar** para buscar os discos que faltam no Google Drive. Se uma transferência
falhar, o instalador tenta continuar pela VPS e confere o SHA-256 do arquivo completo.

Na **Instalação manual**, use **Baixar no Drive**. Deixe os arquivos em Downloads, arraste-os
para a janela ou use **Abrir pasta Importar**. O botão **Instalar** é liberado quando os três
arquivos estiverem válidos. O programa e a ferramenta de montagem precisam de internet nos dois modos.
Em caso de erro, use **Ver registro**.

## Instalação alternativa com o pacote local

Baixa o zip, o `SHA256SUMS.txt` e o inicializador para a mesma pasta e abre: `instalar.command`
(macOS, botão direito › Abrir), `./instalar.sh` (Linux) ou o `SOTN-Nightmare-setup.exe`/`instalar.bat`
(Windows). O inicializador confere o SHA256 com ferramentas do sistema (`shasum`/`sha256sum`,
`Get-FileHash`) antes de executar qualquer coisa do pacote, extrai só `python/` e o instalador para
uma pasta temporária e roda `python -I nightmare_install.py`. Pasta padrão: `C:\Games\sotn-nightmare`,
`~/Games/sotn-nightmare` ou `~/.local/share/sotn-nightmare`. Na pasta ficam `Jogar SOTN Nightmare.command`
/ `jogar-sotn-nightmare.sh` (+ `.desktop`) / `Jogar SOTN Nightmare.bat`, ou os atalhos do Inno.

## Instalação pela linha de comando com HTTPS

`nightmare_install.py instalar --url https://.../SOTN-Nightmare-X-plat.zip --sha256 <sha>`, ou um
`nightmare-distribuicao.json` ao lado do instalador (copie o exemplo). Sem URL e SHA256 fixado, não
há rede. Só `https://` (redirecionamentos para http são recusados), o nome precisa ser de um pacote e
o download é descartado se o SHA256 não bater. Nenhum endereço está no código. O uso natural é o
launcher instalado chamar `app/installer/nightmare/nightmare_install.py instalar --url ... --sha256 ... --destino <pasta> --sim`
depois de fechar o jogo.

## Testes (rodam no Mac, sem rede)

```sh
python3 -m unittest discover -s installer/nightmare/tests -v
```

Montam stages sintéticos (texto, sem jogo nem binário; o "Python do jogo" é um script que repassa ao
Python dos testes) e cobrem: pacote determinístico e verificável; instalação nova (e o atalho
abrindo o launcher com o `PYTHONPATH` certo); atualização com `data/` intacta byte a byte e com as
mesmas datas; reparo; caminho preservado; recusa de pacote corrompido, adulterado com somas refeitas,
truncado, sem somas, com conteúdo perigoso, de outro produto/plataforma/formato; não misturar com
o upstream; falha no meio da troca devolvendo a versão anterior; recuperação de instalação
interrompida; HTTPS com rede simulada; linha de comando; `instalar.command`/`instalar.sh` de ponta a
ponta; o `.iss` e os BOMs. A suíte de downloads usa Python 3.11 ou superior.

## Teste integrado no Windows

Execute o [workflow Nightmare Windows smoke test](../../.github/workflows/nightmare-windows.yml)
manualmente para fazer uma instalação limpa, com download real dos discos. Use `manual_import`
para simular arquivos já baixados e conferir se o instalador recusa uma ISO incorreta, detecta a
substituição e libera a instalação. Use `preview_only` para capturar as telas sem montar o jogo.
Os testes completos conferem os hashes, a criação do atalho e o botão **Jogar agora**. Depois,
o Python instalado abre um castelo novo, com vídeo e áudio simulados. A movimentação dos dois
jogadores é local. Uma partida pela internet exige um teste separado.

## Limites

- O runtime Python de macOS/Linux não existe no upstream: o build do fork precisa fornecê-lo (e o
  launcher precisa rodar nessas plataformas). Este instalador só o exige e o usa.
- Nada é assinado: o Gatekeeper do macOS e o SmartScreen avisam (como no upstream). No macOS Apple
  Silicon, o runtime precisa ao menos de assinatura ad hoc.
- Os testes de Windows (`instalar.ps1`, `.iss` compilado) não rodam no Mac: o teste do Inno só
  confere o texto e o BOM. Rode o `scripts/test_installer.py` do upstream adaptado para o `.iss`.
- A janela Tk não tem teste automático (a lógica que ela chama tem). O Python embeddable do Windows
  não tem Tk: lá o `instalar.bat` usa o terminal.
- Sem desinstalador fora do Inno (no macOS/Linux, apagar a pasta; `data/` é dos dados do jogador).
- Uma atualização de `python/` com o jogo aberto falha no Windows (arquivos travados): a versão
  anterior volta e a mensagem pede para fechar o jogo.
- O instalador Python usa uma trava por destino. Feche o jogo antes de iniciar o Inno Setup.
