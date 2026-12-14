#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gera o pacote oficial do SOTN Online Nightmare a partir do stage do release.

    python3 installer/nightmare/build_package.py --stage <stage> --versao 0.8.0 \\
        --plataforma windows|macos|linux --saida <pasta> [--arquitetura arm64 ...] [--preservar app/.env ...]

O stage é o que scripts/build_release.sh já monta (app/ e python/); nada nele é alterado. Saem,
na pasta de saída:

    SOTN-Nightmare-<versão>-<plataforma>.zip   app/, python/, o instalador e nightmare-manifest.json
    SHA256SUMS.txt                              o formato de scripts/release.py (atualizado, não
                                                sobrescrito: vários pacotes podem dividir a pasta)
    instalar.command | instalar.sh | instalar.bat + instalar.ps1    o inicializador do instalador
    COMO-INSTALAR.txt

O zip é determinístico (ordem e datas fixas): o mesmo stage dá o mesmo SHA256. Recusa dados de
jogo (discos, savestates, cartões; .bin só a OpenBIOS) como scripts/release.py check_stage, e
confere o pacote pronto com o próprio instalador antes de terminar.
"""

import argparse
import hashlib
import json
import os
import shutil
import sys
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
if str(AQUI) not in sys.path:
    sys.path.insert(0, str(AQUI))
import nightmare_install as ni  # noqa: E402

DATA_FIXA = (2020, 1, 1, 0, 0, 0)
PASTAS_IGNORADAS = {"__pycache__", ".git"}
CAMINHO_INSTALADOR = "app/installer/nightmare/nightmare_install.py"

COMO_INSTALAR = """SOTN Online Nightmare • Teste local

Mantenha o ZIP, o SHA256SUMS.txt e os arquivos de instalação juntos na mesma pasta.
O pacote já inclui o Python. A instalação funciona offline.

  macOS    Abra instalar.command pelo Finder. O pacote ainda não tem assinatura da Apple.
  Windows  Abra instalar.bat e mantenha instalar.ps1 ao lado dele.
  Linux    Execute ./instalar.sh em um terminal.

Escolha uma pasta exclusiva para o Nightmare. Para atualizar, selecione a mesma pasta.
O instalador preserva a pasta data, que guarda os castelos, os discos e os saves.

Para o primeiro castelo, escolha SOTN Ultimate 1.5 e Nightmare Edition. A montagem inicial
do Ultimate baixa a ferramenta de montagem e pede seus discos de PlayStation (EUA),
Saturn (Japão, T-9527G) e PSP (EUA, ULUS-10277). Nenhum jogo acompanha o instalador.
Use a mesma versão e o mesmo preset em todos os computadores da partida.
"""


def nome_pacote(versao, plataforma):
    return f"SOTN-Nightmare-{versao}-{plataforma}.zip"


def nome_bootstrap(plataforma):
    return {"windows": "instalar.bat", "macos": "instalar.command", "linux": "instalar.sh"}[plataforma]


def _coletar(stage):
    """{caminho no pacote: arquivo no stage} de app/ e python/. Links para arquivos são seguidos
    (o pacote não tem links); um link para pasta é recusado (ficaria faltando no pacote)."""
    arquivos = {}
    for raiz in ni.RAIZES:
        base = stage / raiz
        if not base.is_dir():
            raise ni.ErroPacote(f"O stage não tem {raiz}/: {base}")
        for pasta, subpastas, nomes in os.walk(str(base)):
            for sub in subpastas:
                if os.path.islink(os.path.join(pasta, sub)):
                    raise ni.ErroPacote(f"Link para pasta no stage: {os.path.join(pasta, sub)} "
                                        "(copie o conteúdo de verdade).")
            subpastas[:] = sorted(s for s in subpastas if s not in PASTAS_IGNORADAS)
            for nome in nomes:
                if nome in ni.IGNORAR_NA_PASTA:
                    continue
                caminho = Path(pasta) / nome
                if not caminho.exists():
                    raise ni.ErroPacote(f"Link quebrado no stage: {caminho}")
                arquivos[caminho.relative_to(stage).as_posix()] = caminho
    return arquivos


def _executavel(rel, origem):
    if rel.startswith("python/bin/") or rel.endswith((".sh", ".command")):
        return True
    return os.name != "nt" and os.access(str(origem), os.X_OK)


def _info_zip(nome, executavel=False):
    zi = zipfile.ZipInfo(nome, DATA_FIXA)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.create_system = 3   # Unix: o unzip do macOS/Linux restaura as permissões
    zi.external_attr = (0o100755 if executavel else 0o100644) << 16
    return zi


def atualizar_somas(saida, nome, sha):
    caminho = Path(saida) / ni.SOMAS
    tabela = ni.ler_somas(caminho) if caminho.exists() else {}
    tabela[nome] = sha
    caminho.write_text("".join(f"{h}  {n}\n" for n, h in sorted(tabela.items())), encoding="utf-8")


BOM = b"\xef\xbb\xbf"


def copiar_com_bom(origem, destino):
    """Copia um texto UTF-8 garantindo o BOM: o Windows PowerShell 5 e o ISCC precisam dele para
    ler os acentos."""
    dados = Path(origem).read_bytes()
    Path(destino).write_bytes(dados if dados.startswith(BOM) else BOM + dados)
    return Path(destino)


def preparar_iss(pasta):
    """Copia sotn-nightmare.iss para a pasta onde o ISCC vai rodar (como build_release.sh faz com
    installer/sotn-coop.iss)."""
    Path(pasta).mkdir(parents=True, exist_ok=True)
    return copiar_com_bom(AQUI / "sotn-nightmare.iss", Path(pasta) / "sotn-nightmare.iss")


def copiar_bootstrap(plataforma, saida):
    saida = Path(saida)
    if plataforma == "windows":
        shutil.copyfile(str(AQUI / "instalar.bat"), str(saida / "instalar.bat"))
        copiar_com_bom(AQUI / "instalar.ps1", saida / "instalar.ps1")
        return saida / "instalar.bat"
    destino = saida / nome_bootstrap(plataforma)
    shutil.copyfile(str(AQUI / "instalar.sh"), str(destino))
    if os.name != "nt":
        os.chmod(str(destino), 0o755)
    return destino


def construir_pacote(stage, versao, plataforma, saida, arquiteturas=None, preservar=(), silencioso=False):
    """Monta o pacote e devolve o caminho do zip. Levanta ni.ErroPacote se algo está errado."""
    stage, saida = Path(stage).resolve(), Path(saida)
    if not ni.versao_valida(versao):
        raise ni.ErroPacote(f"Versão inválida: {versao!r} (use 1.2.3 ou 1.2.3-beta1).")
    if plataforma not in ni.PADROES_PLATAFORMA:
        raise ni.ErroPacote(f"Plataforma inválida: {plataforma!r}.")
    arquivos = _coletar(stage)
    arquivos[CAMINHO_INSTALADOR] = AQUI / "nightmare_install.py"
    padrao = ni.PADROES_PLATAFORMA[plataforma]
    problemas = []
    vistos = {}
    for rel, origem in sorted(arquivos.items()):
        ni._validar_caminho(rel)
        if rel.lower() in vistos:
            problemas.append(f"{rel} e {vistos[rel.lower()]} só diferem nas maiúsculas")
        vistos[rel.lower()] = rel
        if rel in ni.NODE_PATHS and (rel, origem.stat().st_size, ni.sha256_arquivo(origem)) != ni.NODE_BIN[plataforma]:
            problemas.append(f"Node.js incompatível com o pacote de {plataforma}")
        problema = ni.problema_dados_de_jogo(rel, origem.stat().st_size)
        if problema:
            problemas.append(problema)
    if padrao["python"] not in arquivos:
        problemas.append(f"falta o Python do jogo para {plataforma}: {padrao['python']} "
                         "(o stage precisa trazer o runtime em python/)")
    if ni.ENTRADA_PADRAO not in arquivos:
        problemas.append(f"falta o launcher: {ni.ENTRADA_PADRAO}")
    preservar = ni._lista_de_caminhos(list(preservar), "--preservar", 2)
    if problemas:
        raise ni.ErroPacote("pacote recusado:\n  " + "\n  ".join(problemas[:20]))

    saida.mkdir(parents=True, exist_ok=True)
    nome = nome_pacote(versao, plataforma)
    tmp = saida / (nome + ".tmp")
    lista = {}
    try:
        with zipfile.ZipFile(str(tmp), "w", zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
            for rel in sorted(arquivos):
                origem = arquivos[rel]
                executavel = _executavel(rel, origem)
                h = hashlib.sha256()
                tamanho = 0
                with open(str(origem), "rb") as entrada, zf.open(_info_zip(rel, executavel), "w") as destino:
                    for bloco in iter(lambda: entrada.read(1 << 20), b""):
                        h.update(bloco)
                        tamanho += len(bloco)
                        destino.write(bloco)
                lista[rel] = {"sha256": h.hexdigest(), "tamanho": tamanho, "exec": executavel}
            manifesto = {
                "produto": ni.PRODUTO,
                "formato": ni.FORMATO,
                "versao": versao,
                "plataforma": plataforma,
                "arquiteturas": sorted(set(arquiteturas or [])),
                "python": padrao["python"],
                "entrada": ni.ENTRADA_PADRAO,
                "caminhos_python": ni.CAMINHOS_PYTHON_PADRAO,
                "preservar": preservar,
                "arquivos": lista,
            }
            zf.writestr(_info_zip(ni.MANIFESTO), json.dumps(manifesto, indent=1, sort_keys=True) + "\n")
        os.replace(str(tmp), str(saida / nome))
    finally:
        if tmp.exists():
            tmp.unlink()
    pacote = saida / nome
    sha = ni.sha256_arquivo(pacote)
    atualizar_somas(saida, nome, sha)
    copiar_bootstrap(plataforma, saida)
    (saida / "COMO-INSTALAR.txt").write_text(COMO_INSTALAR, encoding="utf-8")
    ni.verificar_pacote(pacote)   # o pacote pronto passa no próprio instalador
    if not silencioso:
        print(f"{nome}: {len(lista)} arquivos, {pacote.stat().st_size} bytes, SHA256 {sha}")
    return pacote


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", required=True, help="o stage do release (com app/ e python/)")
    ap.add_argument("--versao", required=True)
    ap.add_argument("--plataforma", choices=sorted(ni.PADROES_PLATAFORMA), default=None,
                    help="padrão: a deste computador")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--arquitetura", action="append", default=[], help="ex.: x86_64, arm64 (repetível)")
    ap.add_argument("--preservar", action="append", default=[],
                    help="caminho dentro de app/ ou python/ que uma atualização leva da versão anterior")
    ap.add_argument("--iss", metavar="PASTA", help="também copia sotn-nightmare.iss (com BOM) para PASTA, para o ISCC")
    args = ap.parse_args(argv)
    try:
        construir_pacote(args.stage, args.versao, args.plataforma or ni.plataforma_atual(), args.saida,
                         args.arquitetura, args.preservar)
        if args.iss:
            print(f"ISCC: {preparar_iss(args.iss)}")
    except ni.ErroInstalacao as e:
        raise SystemExit(f"ERRO: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
