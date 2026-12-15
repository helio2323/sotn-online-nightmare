#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Instalador do SOTN Online Nightmare (macOS, Windows e Linux), só com a biblioteca padrão.

Instala o pacote oficial do release do fork, SOTN-Nightmare-<versão>-<plataforma>.zip, que fica
ao lado do instalador (offline). O pacote tem a estrutura do stage do release do upstream
(scripts/build_release.sh), mais um manifesto:

    app/                      o programa (launcher, harness, patcher, LICENSES, env.toml...)
    python/                   o Python que roda o jogo (no Windows, o embeddable do upstream)
    nightmare-manifest.json   produto, versão, plataforma e o SHA256 de cada arquivo

Na pasta de instalação, como no instalador Inno do upstream (D196):

    app/ e python/            trocados inteiros a cada atualização
    data/                     castelos, saves e discos do jogador: o instalador nunca mexe nela
    nightmare-install.json    registro do que está instalado (versão, SHA256 do pacote)

Segurança: o SHA256 do pacote precisa bater com o SHA256SUMS.txt ao lado dele ou com um SHA256
fixado (--sha256); cada arquivo é conferido com o manifesto enquanto é extraído para uma pasta
temporária; app/ e python/ só são trocados depois de tudo conferido, e qualquer falha devolve a
versão anterior. Nenhum disco ou ROM vem no pacote: o launcher pede o disco do próprio jogador
na primeira vez que abre, como no SOTN Co-op.

    python3 nightmare_install.py [instalar] [--pacote P] [--destino D] [--sha256 H] [--sem-gui] [--sim] [--abrir]
    python3 nightmare_install.py verificar --pacote P [--sha256 H]
    python3 nightmare_install.py instalar --url https://.../SOTN-Nightmare-X-macos.zip --sha256 H
"""

from contextlib import contextmanager
import argparse
import hashlib
import http.client
import json
import os
import platform as _platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.parse
import zipfile
import zlib
from pathlib import Path

PRODUTO = "sotn-online-nightmare"
NOME = "SOTN Online Nightmare"
FORMATO = 1
MANIFESTO = "nightmare-manifest.json"
MARCADOR = "nightmare-install.json"
SOMAS = "SHA256SUMS.txt"
CONFIG_DISTRIBUICAO = "nightmare-distribuicao.json"
RAIZES = ("app", "python")
ENTRADA_PADRAO = "app/launcher/app.py"
# O mesmo que o python3*._pth do upstream põe no caminho do Python embutido (build_release.sh)
CAMINHOS_PYTHON_PADRAO = ["app/launcher", "app/harness", "app/patcher", "app"]
PADROES_PLATAFORMA = {
    "windows": {"python": "python/pythonw.exe", "inicializador": "Jogar SOTN Nightmare.bat"},
    "macos": {"python": "python/bin/python3", "inicializador": "Jogar SOTN Nightmare.command"},
    "linux": {"python": "python/bin/python3", "inicializador": "jogar-sotn-nightmare.sh"},
}
ROTULO = {"windows": "Windows", "macos": "macOS", "linux": "Linux"}

# Dados de jogo nunca entram num pacote (scripts/release.py check_stage faz o mesmo no upstream)
EXTENSOES_DE_JOGO = {".cue", ".iso", ".chd", ".img", ".ecm", ".mcd", ".state", ".pbp", ".ccd",
                     ".mdf", ".mds", ".nrg", ".cdi", ".gdi"}
BIOS_PERMITIDAS = {"openbios.bin", "openbios-fast.bin"}
MAX_ARQUIVO = 64 * 2 ** 20          # maior que isso seria um disco, não um arquivo do programa
MAX_MANIFESTO = 32 * 2 ** 20
MAX_PACOTE = 8 * 2 ** 30
FOLGA_DISCO = 64 * 2 ** 20
IGNORAR_NA_PASTA = {".DS_Store", "desktop.ini", "Thumbs.db"}
SINAIS_DE_OUTRA_INSTALACAO = {"app", "python", "unins000.exe", "unins000.dat", "SOTN Co-op.lnk"}

_HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")
_VERSAO = re.compile(r"^(\d+(?:\.\d+){0,3})(?:-([0-9A-Za-z.]+))?$")
PADRAO_PACOTE = re.compile(r"^SOTN-Nightmare-(?P<versao>\d+(?:\.\d+){0,3}(?:-[0-9A-Za-z.]+)?)"
                           r"-(?P<plataforma>windows|macos|linux)\.zip$")
_LINHA_SOMA = re.compile(r"^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$")
_PROIBIDOS_NO_CAMINHO = set('\\:"$`%*?<>|\r\n\x00')


class ErroInstalacao(Exception):
    """Erro com uma mensagem para o jogador, em português."""


class ErroPacote(ErroInstalacao):
    """O pacote está corrompido, incompleto ou não é um pacote do Nightmare."""


def _silencio(_mensagem):
    pass


# ---------------------------------------------------------------- utilidades

def plataforma_atual():
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    if sys.platform.startswith("linux"):
        return "linux"
    raise ErroInstalacao(f"Sistema não suportado: {sys.platform}.")


def arquitetura_atual():
    maquina = _platform.machine().lower()
    return {"amd64": "x86_64", "x64": "x86_64", "aarch64": "arm64"}.get(maquina, maquina)


def pasta_padrao(plataforma=None):
    plataforma = plataforma or plataforma_atual()
    if plataforma == "windows":
        return Path(os.environ.get("SystemDrive", "C:") + "\\") / "Games" / "sotn-nightmare"
    if plataforma == "macos":
        return Path.home() / "Games" / "sotn-nightmare"
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "sotn-nightmare"


def versao_valida(versao):
    return isinstance(versao, str) and bool(_VERSAO.match(versao))


def chave_versao(versao):
    """Ordena versões: 0.10.0 > 0.9.0, e 1.0.0 > 1.0.0-beta1. None se a versão é inválida."""
    m = _VERSAO.match(versao or "")
    if not m:
        return None
    numeros = tuple(int(x) for x in m.group(1).split("."))
    numeros += (0,) * (4 - len(numeros))
    return numeros + ((1, "") if m.group(2) is None else (0, m.group(2)))


def sha256_arquivo(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def ler_somas(caminho):
    """Lê um SHA256SUMS.txt (o formato de scripts/release.py e do sha256sum): {nome: sha256}."""
    tabela = {}
    for linha in Path(caminho).read_text(encoding="utf-8", errors="replace").splitlines():
        m = _LINHA_SOMA.match(linha.strip())
        if m:
            tabela[m.group(2)] = m.group(1).lower()
    return tabela


# Node.js v22.23.4 extracted from the official, checksum-verified archives.
# Reject other large files, including anything renamed to look like Node.
NODE_BIN = {
    "windows": ("app/bin/node.exe", 87034184, "dccc52de28d8df2ee22d2062424f8c563070d95d8ad70c54c4bf01d590dec14f"),
    "macos": ("app/bin/node", 113002944, "2cc28a1880d0774616959f2210ee739bffa6ac695c887e8988a496a21271f6c0"),
    "linux": ("app/bin/node", 124902584, "94efd062ed066c1a0b332e18249859c905e920eeada5df55d24c99b919629a90"),
}
NODE_PATHS = {v[0] for v in NODE_BIN.values()}


def problema_dados_de_jogo(caminho_rel, tamanho):
    """Uma frase se o arquivo pode ser dado de jogo (disco, savestate, cartão), senão None."""
    nome = caminho_rel.rsplit("/", 1)[-1]
    ext = os.path.splitext(nome)[1].lower()
    if ext == ".bin" and nome.lower() not in BIOS_PERMITIDAS:
        return f"{caminho_rel}: um .bin que não é a OpenBIOS (pacotes nunca trazem discos)"
    if ext in EXTENSOES_DE_JOGO:
        return f"{caminho_rel}: imagem de disco, savestate ou cartão de memória (pacotes nunca trazem dados de jogo)"
    if (caminho_rel, tamanho) in (entry[:2] for entry in NODE_BIN.values()):
        return None
    if tamanho > MAX_ARQUIVO:
        return f"{caminho_rel}: {tamanho} bytes, grande demais para um arquivo do programa"
    return None


def _validar_caminho(nome):
    """Partes de um caminho relativo seguro do pacote (sem .., sem absoluto, sem caracteres que
    quebrariam os scripts que o instalador escreve). Levanta ErroPacote."""
    if (not isinstance(nome, str) or not nome or nome.startswith("/")
            or any(c in _PROIBIDOS_NO_CAMINHO for c in nome)):
        raise ErroPacote(f"Caminho inválido no pacote: {nome!r}.")
    partes = (nome[:-1] if nome.endswith("/") else nome).split("/")
    if any(p in ("", ".", "..") for p in partes):
        raise ErroPacote(f"Caminho inválido no pacote: {nome!r}.")
    return partes


def _apagar(caminho):
    caminho = str(caminho)

    def forcar(func, alvo, _erro):
        try:
            os.chmod(alvo, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
            func(alvo)
        except OSError:
            pass

    if os.path.islink(caminho):
        os.unlink(caminho)
    elif os.path.isfile(caminho):
        try:
            os.chmod(caminho, stat.S_IWRITE | stat.S_IREAD)
        except OSError:
            pass
        try:
            os.unlink(caminho)
        except OSError:
            pass
    elif os.path.isdir(caminho):
        if sys.version_info >= (3, 12):
            shutil.rmtree(caminho, onexc=forcar)
        else:
            shutil.rmtree(caminho, onerror=forcar)


def _escrever_atomico(caminho, texto, executavel=False):
    caminho = Path(caminho)
    tmp = caminho.with_name(f"{caminho.name}.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(texto)
    if executavel and os.name != "nt":
        os.chmod(tmp, 0o755)
    os.replace(tmp, caminho)


# ---------------------------------------------------------------- o pacote

def verificar_origem(pacote, sha256_fixado=None, exigir=True):
    """Confere o SHA256 do arquivo inteiro com o SHA256 fixado e/ou o SHA256SUMS.txt ao lado.
    Devolve o SHA256. Sem nenhum dos dois, recusa (a menos que exigir=False)."""
    pacote = Path(pacote)
    try:
        real = sha256_arquivo(pacote)
    except OSError as e:
        raise ErroInstalacao(f"Não consegui ler o pacote {pacote}: {e}.") from e
    conferido = False
    if sha256_fixado:
        if not _HEX64.match(sha256_fixado.strip()):
            raise ErroInstalacao("O SHA256 fixado não é válido (64 dígitos hexadecimais).")
        if real != sha256_fixado.strip().lower():
            raise ErroPacote(f"O pacote {pacote.name} não confere com o SHA256 fixado: "
                             "está corrompido ou é outro pacote. Nada foi instalado.")
        conferido = True
    somas = pacote.parent / SOMAS
    if somas.is_file():
        esperado = ler_somas(somas).get(pacote.name)
        if esperado is None:
            raise ErroPacote(f"O {SOMAS} ao lado do pacote não lista {pacote.name}. "
                             "Baixe os dois juntos, da mesma versão.")
        if esperado != real:
            raise ErroPacote(f"O pacote {pacote.name} está corrompido ou incompleto "
                             f"(o SHA256 não confere com o {SOMAS}). Baixe-o de novo. Nada foi instalado.")
        conferido = True
    if exigir and not conferido:
        raise ErroPacote(f"Falta o {SOMAS} ao lado de {pacote.name} (ou um SHA256 fixado com --sha256): "
                         "sem ele não dá para saber se o pacote está inteiro.")
    return real


def abrir_pacote(pacote, plataforma=None, arquitetura=None):
    """Abre e valida a estrutura do pacote e o manifesto, sem ler o conteúdo dos arquivos.
    Devolve (zipfile aberto, manifesto normalizado, {caminho: ZipInfo})."""
    try:
        zf = zipfile.ZipFile(pacote)
    except (zipfile.BadZipFile, OSError, EOFError) as e:
        raise ErroPacote(f"{Path(pacote).name} não é um pacote válido (zip ilegível: {e}).") from e
    try:
        arquivos_zip = {}
        vistos = set()
        for info in zf.infolist():
            partes = _validar_caminho(info.filename)
            chave = "/".join(partes)
            if chave.lower() in vistos:
                raise ErroPacote(f"O pacote repete o caminho {chave} (ou o repete com outras maiúsculas).")
            vistos.add(chave.lower())
            if info.create_system == 3 and stat.S_ISLNK(info.external_attr >> 16):
                raise ErroPacote(f"O pacote tem um link simbólico ({chave}): recusado.")
            if info.flag_bits & 0x1:
                raise ErroPacote(f"O pacote tem um arquivo criptografado ({chave}): recusado.")
            if info.is_dir():
                if partes[0] not in RAIZES:
                    raise ErroPacote(f"Pasta fora de app/ e python/ no pacote: {chave}.")
                continue
            if chave == MANIFESTO:
                continue
            if partes[0] not in RAIZES or len(partes) < 2:
                raise ErroPacote(f"Arquivo fora de app/ e python/ no pacote: {chave}. "
                                 "Um pacote nunca traz data/ nem nada além do programa.")
            problema = problema_dados_de_jogo(chave, info.file_size)
            if problema:
                raise ErroPacote(f"Pacote recusado: {problema}.")
            arquivos_zip[chave] = info
        manifesto = _validar_manifesto(_ler_manifesto(zf, vistos), arquivos_zip, plataforma, arquitetura)
    except ErroPacote:
        zf.close()
        raise
    except (zipfile.BadZipFile, OSError, EOFError, zlib.error, ValueError) as e:
        zf.close()
        raise ErroPacote(f"{Path(pacote).name} está corrompido ({e}).") from e
    return zf, manifesto, arquivos_zip


def _ler_manifesto(zf, vistos):
    if MANIFESTO not in zf.namelist():
        raise ErroPacote(f"O pacote não tem {MANIFESTO}: não é um pacote do {NOME}.")
    info = zf.getinfo(MANIFESTO)
    if info.file_size > MAX_MANIFESTO:
        raise ErroPacote("Manifesto grande demais.")
    try:
        return json.loads(zf.read(info).decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        raise ErroPacote(f"Manifesto ilegível ({e}).") from e


def _lista_de_caminhos(valor, rotulo, minimo_partes):
    if not isinstance(valor, list) or not all(isinstance(v, str) for v in valor):
        raise ErroPacote(f"Manifesto inválido: {rotulo}.")
    limpos = []
    for v in valor:
        partes = _validar_caminho(v)
        if partes[0] not in RAIZES or len(partes) < minimo_partes:
            raise ErroPacote(f"Manifesto inválido: {rotulo} ({v}).")
        limpos.append("/".join(partes))
    return limpos


def _validar_manifesto(bruto, arquivos_zip, plataforma=None, arquitetura=None):
    if not isinstance(bruto, dict):
        raise ErroPacote("Manifesto inválido.")
    if bruto.get("produto") != PRODUTO:
        raise ErroPacote(f"Este pacote não é do {NOME} (produto: {bruto.get('produto')!r}). "
                         "Este instalador não instala nem mistura pacotes do SOTN Co-op original.")
    if bruto.get("formato") != FORMATO:
        raise ErroPacote(f"Formato de pacote {bruto.get('formato')!r} não suportado (este instalador lê o "
                         f"formato {FORMATO}). Use o instalador que veio junto com o pacote.")
    versao = bruto.get("versao")
    if not versao_valida(versao):
        raise ErroPacote(f"Versão inválida no manifesto: {versao!r}.")
    plat = bruto.get("plataforma")
    if plat not in PADROES_PLATAFORMA:
        raise ErroPacote(f"Plataforma inválida no manifesto: {plat!r}.")
    if plataforma and plat != plataforma:
        raise ErroPacote(f"Este pacote é para {ROTULO[plat]}, mas este computador é {ROTULO[plataforma]}. "
                         f"Baixe o pacote de {ROTULO[plataforma]}.")
    arquiteturas = bruto.get("arquiteturas") or []
    if not isinstance(arquiteturas, list) or not all(isinstance(a, str) for a in arquiteturas):
        raise ErroPacote("Manifesto inválido: arquiteturas.")
    if arquitetura and arquiteturas and arquitetura not in arquiteturas:
        raise ErroPacote(f"Este pacote é para {', '.join(arquiteturas)}; este computador é {arquitetura}.")
    arquivos = bruto.get("arquivos")
    if not isinstance(arquivos, dict) or not arquivos:
        raise ErroPacote("Manifesto inválido: sem a lista de arquivos.")
    limpos = {}
    for nome, dados in arquivos.items():
        partes = _validar_caminho(nome)
        if partes[0] not in RAIZES or len(partes) < 2 or not isinstance(dados, dict):
            raise ErroPacote(f"Manifesto inválido em {nome}.")
        sha, tamanho = dados.get("sha256"), dados.get("tamanho")
        if (not isinstance(sha, str) or not _HEX64.match(sha) or not isinstance(tamanho, int)
                or isinstance(tamanho, bool) or tamanho < 0):
            raise ErroPacote(f"Manifesto inválido em {nome}.")
        limpos["/".join(partes)] = {"sha256": sha.lower(), "tamanho": tamanho, "exec": bool(dados.get("exec"))}
    faltam = sorted(set(limpos) - set(arquivos_zip))
    sobram = sorted(set(arquivos_zip) - set(limpos))
    if faltam:
        raise ErroPacote(f"Pacote incompleto: faltam {len(faltam)} arquivo(s), como {faltam[0]}.")
    if sobram:
        raise ErroPacote(f"O pacote tem {len(sobram)} arquivo(s) fora do manifesto, como {sobram[0]}.")
    for nome, info in arquivos_zip.items():
        if nome in NODE_PATHS and (nome, info.file_size, limpos[nome]["sha256"]) != NODE_BIN[plat]:
            raise ErroPacote("O Node.js do pacote não corresponde à versão verificada para este sistema.")
        if info.file_size != limpos[nome]["tamanho"]:
            raise ErroPacote(f"Arquivo corrompido no pacote: {nome} (o tamanho não confere com o manifesto).")
    padrao = PADROES_PLATAFORMA[plat]
    python = bruto.get("python", padrao["python"])
    entrada = bruto.get("entrada", ENTRADA_PADRAO)
    for rotulo, caminho in (("o Python do jogo", python), ("o launcher", entrada)):
        if not isinstance(caminho, str) or caminho not in limpos:
            raise ErroPacote(f"O pacote não traz {rotulo} ({caminho!r}).")
    return {
        "produto": PRODUTO,
        "formato": FORMATO,
        "versao": versao,
        "plataforma": plat,
        "arquiteturas": arquiteturas,
        "python": python,
        "entrada": entrada,
        "caminhos_python": _lista_de_caminhos(bruto.get("caminhos_python", CAMINHOS_PYTHON_PADRAO),
                                              "caminhos_python", 1),
        "preservar": _lista_de_caminhos(bruto.get("preservar", []), "preservar", 2),
        "arquivos": limpos,
    }


def _extrair_verificando(zf, manifesto, arquivos_zip, pasta, aviso):
    """Lê cada arquivo do pacote conferindo tamanho e SHA256 com o manifesto; com pasta, grava-o
    lá. Qualquer diferença levanta ErroPacote (o chamador apaga a pasta)."""
    total = len(arquivos_zip)
    try:
        for n, nome in enumerate(sorted(arquivos_zip), 1):
            esperado = manifesto["arquivos"][nome]
            h = hashlib.sha256()
            lidos = 0
            alvo = None
            if pasta is not None:
                alvo = Path(pasta).joinpath(*nome.split("/"))
                alvo.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(arquivos_zip[nome]) as origem:
                saida = open(alvo, "wb") if alvo is not None else None
                try:
                    while True:
                        bloco = origem.read(1 << 20)
                        if not bloco:
                            break
                        lidos += len(bloco)
                        if lidos > esperado["tamanho"]:
                            break
                        h.update(bloco)
                        if saida is not None:
                            saida.write(bloco)
                finally:
                    if saida is not None:
                        saida.close()
            if lidos != esperado["tamanho"] or h.hexdigest() != esperado["sha256"]:
                raise ErroPacote(f"Arquivo corrompido no pacote: {nome} (o SHA256 não confere com o "
                                 "manifesto). Baixe o pacote de novo. Nada foi instalado.")
            if alvo is not None and esperado["exec"] and os.name != "nt":
                os.chmod(alvo, 0o755)
            if n % 250 == 0 or n == total:
                aviso(f"Conferindo arquivos... {n}/{total}")
    except (zipfile.BadZipFile, zlib.error, EOFError) as e:
        raise ErroPacote(f"O pacote está corrompido ({e}). Baixe-o de novo. Nada foi instalado.") from e


def ler_info(pacote, plataforma=None):
    """O manifesto do pacote (validado na estrutura, sem conferir o conteúdo)."""
    zf, manifesto, _ = abrir_pacote(pacote, plataforma)
    zf.close()
    return manifesto


def verificar_pacote(pacote, sha256_fixado=None, exigir_soma=True, plataforma=None, arquitetura=None,
                     aviso=None):
    """Confere o pacote inteiro sem instalar nada. Devolve (manifesto, sha256)."""
    sha = verificar_origem(pacote, sha256_fixado, exigir_soma)
    zf, manifesto, arquivos_zip = abrir_pacote(pacote, plataforma, arquitetura)
    with zf:
        _extrair_verificando(zf, manifesto, arquivos_zip, None, aviso or _silencio)
    return manifesto, sha


def encontrar_pacote(pasta, plataforma):
    """O pacote mais novo desta plataforma na pasta, ou None."""
    candidatos = []
    try:
        itens = list(Path(pasta).iterdir())
    except OSError:
        return None
    for p in itens:
        m = PADRAO_PACOTE.match(p.name)
        if m and m.group("plataforma") == plataforma and p.is_file():
            chave = chave_versao(m.group("versao"))
            if chave is not None:
                candidatos.append((chave, p.name, p))
    return max(candidatos)[2] if candidatos else None


# ---------------------------------------------------------------- a pasta de instalação

def _ler_marcador(destino):
    caminho = Path(destino) / MARCADOR
    if not caminho.exists():
        return None
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ErroInstalacao(f"O registro de instalação {caminho} está ilegível ({e}). "
                             "Escolha outra pasta, ou apague só esse arquivo se tiver certeza de que "
                             "a pasta é do Nightmare (data/ fica).") from e
    if not isinstance(dados, dict) or dados.get("produto") != PRODUTO:
        raise ErroInstalacao(f"{caminho} não é de uma instalação do {NOME}.")
    return dados


def examinar_destino(destino):
    """O registro da instalação que já está na pasta (uma atualização), ou None para uma pasta
    nova. Recusa pastas com outra instalação (o SOTN Co-op do upstream) ou com outros arquivos."""
    destino = Path(destino)
    if not destino.exists():
        return None
    if not destino.is_dir():
        raise ErroInstalacao(f"{destino} não é uma pasta.")
    registro = _ler_marcador(destino)
    if registro is not None:
        return registro
    try:
        presentes = sorted(p.name for p in destino.iterdir()
                           if p.name not in IGNORAR_NA_PASTA and not p.name.startswith(".nightmare-"))
    except OSError as e:
        raise ErroInstalacao(f"Não consigo ler a pasta {destino}: {e}.") from e
    if SINAIS_DE_OUTRA_INSTALACAO.intersection(presentes):
        raise ErroInstalacao(f"A pasta {destino} já tem outra instalação (provavelmente o SOTN Co-op original). "
                             f"O Nightmare não se mistura com ela: escolha outra pasta, como {pasta_padrao()}.")
    # The Windows assistant may open Importar before the first installation.
    importar = destino / "Importar"
    if (importar.is_dir() and not importar.is_symlink()
            and not getattr(importar, "is_junction", lambda: False)()):
        presentes = [n for n in presentes if n != "Importar"]
    outros = [n for n in presentes if n != "data"]
    if outros:
        raise ErroInstalacao(f"A pasta {destino} não está vazia ({', '.join(outros[:5])}). Escolha uma pasta "
                             "vazia, ou a pasta onde o Nightmare já está instalado.")
    return None


def _recuperar(destino, aviso):
    """Arruma o que uma instalação interrompida (queda de energia, processo morto) deixou."""
    for caminho in destino.glob(".nightmare-*"):
        if caminho.is_symlink():
            raise ErroInstalacao("Pasta temporária inválida. Escolha outra pasta.")
    for antigo in sorted(destino.glob(".nightmare-antigo-*")):
        for raiz in RAIZES:
            if (antigo / raiz).exists() and not (destino / raiz).exists():
                os.replace(antigo / raiz, destino / raiz)
                aviso(f"Restaurei {raiz}/ de uma instalação interrompida.")
        _apagar(antigo)
    for novo in destino.glob(".nightmare-novo-*"):
        _apagar(novo)
    for tmp in destino.glob(f"{MARCADOR}.*.tmp"):
        _apagar(tmp)


def _verificar_espaco(destino, manifesto):
    precisa = sum(a["tamanho"] for a in manifesto["arquivos"].values()) + FOLGA_DISCO
    livre = shutil.disk_usage(str(destino)).free
    if livre < precisa:
        raise ErroInstalacao(f"Espaço insuficiente em {destino}: precisa de {precisa // 2 ** 20} MB "
                             f"livres, há {livre // 2 ** 20} MB.")


def _texto_inicializador(manifesto):
    plataforma = manifesto["plataforma"]
    if plataforma == "windows":
        python = manifesto["python"].replace("/", "\\")
        entrada = manifesto["entrada"].replace("/", "\\")
        return ("@echo off\r\n"
                "rem SOTN Online Nightmare: abre o jogo (recriado a cada atualizacao)\r\n"
                'cd /d "%~dp0"\r\n'
                f'start "" "%~dp0{python}" "%~dp0{entrada}" %*\r\n')
    caminhos = ":".join(f"$AQUI/{c}" for c in manifesto["caminhos_python"])
    return ("#!/bin/sh\n"
            f"# {NOME}: abre o jogo. Criado pelo instalador e recriado a cada atualização.\n"
            'AQUI="$(cd "$(dirname "$0")" && pwd)" || exit 1\n'
            'cd "$AQUI" || exit 1\n'
            f'PYTHONPATH="{caminhos}"\n'
            "PYTHONNOUSERSITE=1\n"
            "export PYTHONPATH PYTHONNOUSERSITE\n"
            f'exec "$AQUI/{manifesto["python"]}" "$AQUI/{manifesto["entrada"]}" "$@"\n')


def _criar_inicializador(destino, manifesto):
    nome = PADROES_PLATAFORMA[manifesto["plataforma"]]["inicializador"]
    _escrever_atomico(destino / nome, _texto_inicializador(manifesto), executavel=True)
    absoluto = str(destino / nome)
    if manifesto["plataforma"] == "linux" and not any(c in absoluto for c in '"\\$`\n'):
        _escrever_atomico(destino / f"{NOME}.desktop",
                          "[Desktop Entry]\nType=Application\n"
                          f"Name={NOME}\nComment=Abre o {NOME}\n"
                          f'Exec="{absoluto}"\nPath={destino}\nTerminal=false\nCategories=Game;\n',
                          executavel=True)
    return nome


def _gravar_marcador(destino, manifesto, sha, nome_pacote, anterior):
    dados = {
        "produto": PRODUTO,
        "formato": FORMATO,
        "versao": manifesto["versao"],
        "plataforma": manifesto["plataforma"],
        "pacote": nome_pacote,
        "pacote_sha256": sha,
        "python": manifesto["python"],
        "entrada": manifesto["entrada"],
        "caminhos_python": manifesto["caminhos_python"],
        "instalado_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "versao_anterior": (anterior or {}).get("versao"),
    }
    _escrever_atomico(destino / MARCADOR, json.dumps(dados, indent=2, ensure_ascii=False) + "\n")


def _trocar(destino, novo, manifesto, sha, nome_pacote, anterior):
    """Troca app/ e python/ pelos novos (renomeações na mesma pasta), leva o que o manifesto manda
    preservar, cria o inicializador e grava o registro. Se algo falha, devolve tudo como estava."""
    antigo = Path(tempfile.mkdtemp(prefix=".nightmare-antigo-", dir=str(destino)))
    movidos, instalados, levados = [], [], []
    try:
        for raiz in RAIZES:
            if os.path.lexists(str(destino / raiz)):
                os.replace(destino / raiz, antigo / raiz)
                movidos.append(raiz)
        for rel in manifesto["preservar"]:
            de, para = antigo.joinpath(*rel.split("/")), novo.joinpath(*rel.split("/"))
            if de.exists() and not para.exists():
                para.parent.mkdir(parents=True, exist_ok=True)
                os.replace(de, para)
                levados.append(rel)
        for raiz in RAIZES:
            os.replace(novo / raiz, destino / raiz)
            instalados.append(raiz)
        inicializador = _criar_inicializador(destino, manifesto)
        _gravar_marcador(destino, manifesto, sha, nome_pacote, anterior)
    except BaseException as erro:
        for rel in reversed(levados):
            onde = destino if rel.split("/")[0] in instalados else novo
            try:
                os.replace(onde.joinpath(*rel.split("/")), antigo.joinpath(*rel.split("/")))
            except OSError:
                pass
        for raiz in instalados:
            _apagar(destino / raiz)
        presos = []
        for raiz in movidos:
            try:
                os.replace(antigo / raiz, destino / raiz)
            except OSError:
                presos.append(raiz)
        if presos:
            raise ErroInstalacao(f"A instalação falhou ({erro}) e não consegui devolver {', '.join(presos)}/ "
                                 f"ao lugar: está em {antigo}. Rode o instalador de novo para restaurar.") from erro
        _apagar(antigo)
        if isinstance(erro, OSError):
            raise ErroInstalacao(f"Não consegui trocar os arquivos do programa ({erro}). Feche o jogo e "
                                 "tente de novo. A versão anterior continua instalada.") from erro
        raise
    _apagar(antigo)
    return inicializador


@contextmanager
def _exclusivo(destino):
    # Uma trava do sistema é liberada mesmo se o instalador for interrompido.
    chave = hashlib.sha256(os.fsencode(os.path.normcase(str(destino)))).hexdigest()
    arquivo = Path(tempfile.gettempdir()) / ("sotn-nightmare-" + chave + ".lock")
    with arquivo.open("a+b") as trava:
        try:
            if os.name == "nt":
                import msvcrt
                trava.seek(0)
                msvcrt.locking(trava.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(trava.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            raise ErroInstalacao("Outro instalador está usando esta pasta.") from e
        try:
            yield
        finally:
            if os.name != "nt":
                arquivo.unlink(missing_ok=True)


def instalar(pacote, destino, sha256_fixado=None, exigir_soma=True, aviso=None, *, upgrade=None):
    """Instala ou atualiza. Devolve {destino, versao, anterior, inicializador}."""
    aviso = aviso or _silencio
    pacote = Path(pacote).expanduser().resolve()
    destino = Path(destino).expanduser().resolve()
    plataforma = plataforma_atual()
    aviso(f"Conferindo {pacote.name}...")
    sha = verificar_origem(pacote, sha256_fixado, exigir_soma)
    zf, manifesto, arquivos_zip = abrir_pacote(pacote, plataforma, arquitetura_atual())
    with zf, _exclusivo(destino):
        anterior = examinar_destino(destino)
        if upgrade is not None:
            # Accepted from the desktop updater only. Recheck under the same
            # lock as the swap, including stale offers from another instance.
            current, target = upgrade
            if (not sha256_fixado or not anterior or anterior.get("versao") != current or
                    manifesto["versao"] != target or not chave_versao(current) or
                    chave_versao(target) <= chave_versao(current)):
                raise ErroInstalacao("A versão instalada ou a versão oferecida mudou.")
        criada = not destino.exists()
        try:
            return _instalar_em(zf, manifesto, arquivos_zip, destino, plataforma, sha, pacote.name, anterior, aviso,
                                preparar=upgrade is None)
        except BaseException:
            if criada:
                try:
                    os.rmdir(str(destino))   # só some se ficou vazia: nada do jogador é apagado
                except OSError:
                    pass
            raise


def _preparar_ultimate(destino, plataforma, aviso):
    script = destino / "app/launcher/nightmare_setup.py"
    if not script.is_file():
        return None
    python = destino / ("python/python.exe" if plataforma == "windows" else "python/bin/python3")
    aviso("Baixando os arquivos que faltam e preparando Ultimate 1.5. Pode levar alguns minutos.")
    try:
        (destino / "data/nightmare-setup.txt").unlink(missing_ok=True)
        (destino / "data/nightmare-progress.txt").unlink(missing_ok=True)
        tarefa = subprocess.run([str(python), "-I", "-B", "-X", "utf8", str(script)],
                                cwd=destino, capture_output=True, text=True, encoding="utf8", errors="replace",
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if not tarefa.returncode:
            return tarefa.stdout.strip()
        motivo = f"Python exit={tarefa.returncode} (0x{tarefa.returncode & 0xffffffff:08X})"
    except OSError as exc:
        motivo = f"{type(exc).__name__} errno={exc.errno} winerror={getattr(exc, 'winerror', None)}"
    try:
        with (destino / "data/nightmare-setup.log").open("a", encoding="utf-8") as out:
            print(f"Instalador: falha ao executar a preparação. {motivo}", file=out)
    except OSError:
        pass
    return "error"


def _instalar_em(zf, manifesto, arquivos_zip, destino, plataforma, sha, nome_pacote, anterior, aviso, preparar=True):
    try:
        destino.mkdir(parents=True, exist_ok=True)
        _recuperar(destino, aviso)
        _verificar_espaco(destino, manifesto)
        novo = Path(tempfile.mkdtemp(prefix=".nightmare-novo-", dir=str(destino)))
    except OSError as e:
        raise ErroInstalacao(f"Não consigo gravar em {destino} ({e}). Escolha uma pasta sua, "
                             f"como {pasta_padrao(plataforma)}.") from e
    try:
        _extrair_verificando(zf, manifesto, arquivos_zip, novo, aviso)
        for raiz in RAIZES:
            (novo / raiz).mkdir(exist_ok=True)
        aviso("Instalando...")
        inicializador = _trocar(destino, novo, manifesto, sha, nome_pacote, anterior)
    except OSError as e:
        raise ErroInstalacao(f"Não consegui gravar os arquivos em {destino} ({e}). "
                             "A versão anterior, se havia, continua instalada.") from e
    finally:
        _apagar(novo)
    try:
        (destino / "data").mkdir(exist_ok=True)
    except OSError:
        pass
    ultimate = _preparar_ultimate(destino, plataforma, aviso) if preparar else None
    aviso("Pronto.")
    return {"destino": destino, "versao": manifesto["versao"], "ultimate": ultimate,
            "anterior": (anterior or {}).get("versao"), "inicializador": inicializador}


def abrir_jogo(destino):
    """Abre o launcher instalado (que pede o disco do jogador na primeira vez)."""
    destino = Path(destino)
    registro = _ler_marcador(destino) or {}
    plataforma = registro.get("plataforma") or plataforma_atual()
    python = destino / registro.get("python", PADROES_PLATAFORMA[plataforma]["python"])
    entrada = destino / registro.get("entrada", ENTRADA_PADRAO)
    ambiente = dict(os.environ)
    extra = {}
    if plataforma != "windows":   # no Windows, o python3*._pth do runtime já põe os caminhos
        caminhos = registro.get("caminhos_python", CAMINHOS_PYTHON_PADRAO)
        ambiente["PYTHONPATH"] = os.pathsep.join(str(destino / c) for c in caminhos)
        ambiente["PYTHONNOUSERSITE"] = "1"
        extra["start_new_session"] = True
    subprocess.Popen([str(python), str(entrada)], cwd=str(destino), env=ambiente, **extra)


# ---------------------------------------------------------------- distribuição por HTTPS (opcional)

def _abrir_https(url):
    import ssl
    import urllib.error
    import urllib.request
    contexto = ssl.create_default_context()
    try:   # o upstream empacota o certifi no Python do jogo (link/tls.py); usa-o se estiver lá
        import certifi
        contexto.load_verify_locations(certifi.where())
    except (ImportError, OSError):
        pass

    class SoHttps(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not newurl.lower().startswith("https://"):
                raise urllib.error.URLError("redirecionamento para um endereço que não é https://")
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    abridor = urllib.request.build_opener(urllib.request.HTTPSHandler(context=contexto), SoHttps())
    pedido = urllib.request.Request(url, headers={"User-Agent": "sotn-nightmare-installer"})
    return abridor.open(pedido, timeout=60)


def baixar_pacote(url, sha256, pasta, aviso=None, abrir_url=None):
    """Baixa um pacote por HTTPS para a pasta e confere o SHA256 fixado antes de aceitá-lo.
    Sem endereço fixo no código: a URL e o SHA256 vêm de quem distribui (--url/--sha256 ou
    nightmare-distribuicao.json)."""
    aviso = aviso or _silencio
    if not isinstance(url, str) or not url.lower().startswith("https://"):
        raise ErroInstalacao("A distribuição por rede só aceita endereços https://.")
    if not isinstance(sha256, str) or not _HEX64.match(sha256.strip()):
        raise ErroInstalacao("A distribuição por rede exige o SHA256 do pacote fixado "
                             f"(--sha256, ou \"sha256\" no {CONFIG_DISTRIBUICAO}).")
    sha256 = sha256.strip().lower()
    nome = urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1])
    if not PADRAO_PACOTE.match(nome):
        raise ErroInstalacao(f"O endereço não aponta para um pacote SOTN-Nightmare-<versão>-<plataforma>.zip: {url}")
    pasta = Path(pasta)
    parcial = pasta / (nome + ".parcial")
    abrir = abrir_url or _abrir_https
    aviso(f"Baixando {nome}...")
    h = hashlib.sha256()
    total = 0
    try:
        with abrir(url) as resposta, open(parcial, "wb") as saida:
            while True:
                bloco = resposta.read(1 << 20)
                if not bloco:
                    break
                total += len(bloco)
                if total > MAX_PACOTE:
                    raise ErroInstalacao("O download passou do tamanho máximo de um pacote.")
                h.update(bloco)
                saida.write(bloco)
    except ErroInstalacao:
        _apagar(parcial)
        raise
    except (OSError, ValueError, http.client.HTTPException) as e:
        _apagar(parcial)
        raise ErroInstalacao(f"Não consegui baixar o pacote ({e}).") from e
    if h.hexdigest() != sha256:
        _apagar(parcial)
        raise ErroPacote("O pacote baixado não confere com o SHA256 fixado: download corrompido ou "
                         "pacote diferente. Nada foi instalado.")
    destino = pasta / nome
    os.replace(parcial, destino)
    return destino


def ler_config_distribuicao(pastas):
    for pasta in pastas:
        caminho = Path(pasta) / CONFIG_DISTRIBUICAO
        if caminho.is_file():
            try:
                dados = json.loads(caminho.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                raise ErroInstalacao(f"{caminho} está ilegível ({e}).") from e
            if not isinstance(dados, dict):
                raise ErroInstalacao(f"{caminho} está ilegível.")
            return {"url": str(dados.get("url") or "").strip(), "sha256": str(dados.get("sha256") or "").strip()}
    return {"url": "", "sha256": ""}


# ---------------------------------------------------------------- interface

def descrever(anterior, versao, destino):
    if anterior is None:
        return f"Instalação nova do {NOME} {versao} em {destino}."
    antes = anterior.get("versao") or "?"
    a, b = chave_versao(antes), chave_versao(versao)
    if antes == versao:
        texto = f"Reinstalação (reparo) da versão {versao} em {destino}."
    elif a is not None and b is not None and a > b:
        texto = f"Atenção: {destino} tem a versão {antes}, mais nova que {versao}. Vai voltar para a {versao}."
    else:
        texto = f"Atualização da versão {antes} para {versao} em {destino}."
    return texto + " Seus castelos, saves e discos (pasta data/) não são alterados."


def mensagem_final(resultado):
    linhas = []
    if resultado["anterior"] is None:
        linhas.append(f"{NOME} {resultado['versao']} instalado em {resultado['destino']}.")
    elif resultado["anterior"] == resultado["versao"]:
        linhas.append(f"Versão {resultado['versao']} reinstalada em {resultado['destino']}.")
    else:
        linhas.append(f"Atualizado da versão {resultado['anterior']} para {resultado['versao']} "
                      f"em {resultado['destino']}.")
    if resultado["anterior"] is not None:
        linhas.append("Seus castelos, saves e discos (pasta data/) foram mantidos.")
    linhas.append(f"Para jogar, abra \u201c{resultado['inicializador']}\u201d nessa pasta.")
    status = resultado.get("ultimate") or ""
    if status == "ready":
        linhas.append("Nightmare Edition pronta. SOTN Ultimate 1.5 é o padrão para novos castelos.")
    elif status.startswith("missing "):
        linhas.append("Discos ausentes ou incompatíveis: " + status[8:] + ". Coloque suas cópias na pasta Importar e abra o jogo.")
    elif status == "space":
        linhas.append("Libere 5 GB para montar o Ultimate e abra o jogo novamente.")
    else:
        linhas.append("Abra o jogo para configurar seus discos. Consulte data/nightmare-setup.log se a montagem falhar.")
    return "\n".join(linhas)


def _gui_possivel():
    try:
        import tkinter  # noqa: F401
    except ImportError:
        return False
    if sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return False
    return True


class _SemGui(Exception):
    pass


def _gui(pacote, info, destino_inicial, sha256_fixado, exigir_soma, abrir_padrao):
    import queue
    import threading
    import tkinter as tk
    from tkinter import filedialog, messagebox

    try:
        raiz = tk.Tk()
    except tk.TclError as e:
        raise _SemGui() from e
    raiz.title(f"Instalador do {NOME}")
    raiz.resizable(False, False)
    fila = queue.Queue()
    destino_var = tk.StringVar(value=str(destino_inicial))
    abrir_var = tk.BooleanVar(value=True if abrir_padrao is None else abrir_padrao)

    tk.Label(raiz, text=f"{NOME} {info['versao']}", font=("TkDefaultFont", 14, "bold")).grid(
        row=0, column=0, columnspan=3, sticky="w", padx=12, pady=(12, 2))
    tk.Label(raiz, wraplength=480, justify="left",
             text="Tudo fica numa pasta só: o programa e os seus dados (castelos, saves e o disco que "
                  "você importar). Atualizar troca só o programa.").grid(
        row=1, column=0, columnspan=3, sticky="w", padx=12, pady=(0, 8))
    tk.Label(raiz, text="Pasta de instalação:").grid(row=2, column=0, columnspan=3, sticky="w", padx=12)
    campo = tk.Entry(raiz, textvariable=destino_var, width=52)
    campo.grid(row=3, column=0, columnspan=2, sticky="we", padx=(12, 4))

    def escolher():
        atual = Path(destino_var.get()).expanduser()
        inicial = atual.parent if atual.parent.exists() else Path.home()
        escolhida = filedialog.askdirectory(parent=raiz, initialdir=str(inicial), title="Onde instalar")
        if not escolhida:
            return
        escolhida = Path(escolhida)
        try:
            vazia = not any(p.name not in IGNORAR_NA_PASTA for p in escolhida.iterdir())
        except OSError:
            vazia = True
        if not vazia and not (escolhida / MARCADOR).exists():
            escolhida = escolhida / "sotn-nightmare"
        destino_var.set(str(escolhida))

    botao_escolher = tk.Button(raiz, text="Escolher...", command=escolher)
    botao_escolher.grid(row=3, column=2, padx=(0, 12))
    tk.Checkbutton(raiz, text="Abrir o jogo ao terminar", variable=abrir_var).grid(
        row=4, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 0))
    estado = tk.Label(raiz, text="", wraplength=480, justify="left")
    estado.grid(row=5, column=0, columnspan=3, sticky="w", padx=12, pady=8)

    def travar(travado):
        for w in (campo, botao_escolher, botao_instalar):
            w.config(state="disabled" if travado else "normal")

    def trabalho(destino):
        try:
            fila.put(("ok", instalar(pacote, destino, sha256_fixado, exigir_soma,
                                     aviso=lambda m: fila.put(("msg", m)))))
        except ErroInstalacao as e:
            fila.put(("erro", str(e)))
        except Exception as e:  # noqa: BLE001 - mostrar ao jogador em vez de sumir
            fila.put(("erro", f"Erro inesperado: {e!r}"))

    def acompanhar():
        try:
            while True:
                tipo, valor = fila.get_nowait()
                if tipo == "msg":
                    estado.config(text=valor)
                elif tipo == "ok":
                    messagebox.showinfo("Pronto", mensagem_final(valor), parent=raiz)
                    if abrir_var.get():
                        try:
                            abrir_jogo(valor["destino"])
                        except OSError as e:
                            messagebox.showerror("Não consegui abrir o jogo", str(e), parent=raiz)
                    raiz.destroy()
                    return
                else:
                    estado.config(text="")
                    messagebox.showerror("Não foi possível instalar", valor, parent=raiz)
                    travar(False)
                    return
        except queue.Empty:
            pass
        raiz.after(100, acompanhar)

    def iniciar():
        destino = Path(destino_var.get().strip()).expanduser()
        try:
            anterior = examinar_destino(destino)
        except ErroInstalacao as e:
            messagebox.showerror("Escolha outra pasta", str(e), parent=raiz)
            return
        if not messagebox.askokcancel("Confirmar", descrever(anterior, info["versao"], destino), parent=raiz):
            return
        travar(True)
        threading.Thread(target=trabalho, args=(destino,), daemon=True).start()
        raiz.after(100, acompanhar)

    botao_instalar = tk.Button(raiz, text="Instalar", width=14, command=iniciar)
    botao_instalar.grid(row=6, column=2, sticky="e", padx=12, pady=(0, 12))
    raiz.mainloop()
    return 0


def _console(pacote, info, destino, sha256_fixado, exigir_soma, sim, abrir):
    print(f"{NOME} - instalador")
    print(f"Pacote: {Path(pacote).name} (versão {info['versao']})")
    interativo = not sim and sys.stdin is not None and sys.stdin.isatty()
    if interativo:
        resposta = input(f"Pasta de instalação [{destino}]: ").strip().strip('"')
        if resposta:
            destino = Path(resposta).expanduser()
    anterior = examinar_destino(Path(destino).expanduser().resolve())
    print(descrever(anterior, info["versao"], destino))
    if interativo:
        resposta = input("Continuar? [S/n] ").strip().lower()
        if resposta not in ("", "s", "sim", "y", "yes"):
            print("Cancelado: nada foi alterado.")
            return 1
    resultado = instalar(pacote, destino, sha256_fixado, exigir_soma, aviso=print)
    print()
    print(mensagem_final(resultado))
    if abrir:
        abrir_jogo(resultado["destino"])
    return 0


def _pastas_ao_lado():
    pastas = []
    for p in (Path(__file__).resolve().parent, Path.cwd()):
        if p not in pastas:
            pastas.append(p)
    return pastas


def _resolver_pacote(args, plataforma):
    """(pacote, sha256 fixado, pasta temporária a apagar ou None)."""
    if args.pacote:
        pacote = Path(args.pacote).expanduser()
        if not pacote.is_file():
            raise ErroInstalacao(f"Pacote não encontrado: {pacote}")
        return pacote, args.sha256, None
    url, sha = args.url, args.sha256
    pastas = _pastas_ao_lado()
    if not url:
        for pasta in pastas:
            pacote = encontrar_pacote(pasta, plataforma)
            if pacote:
                return pacote, sha, None
        config = ler_config_distribuicao(pastas)
        url, sha = config["url"], sha or config["sha256"]
    if not url:
        raise ErroInstalacao(f"Não encontrei o pacote SOTN-Nightmare-<versão>-{plataforma}.zip ao lado do "
                             f"instalador ({pastas[0]}). Coloque o pacote e o {SOMAS} na mesma pasta.")
    temporaria = Path(tempfile.mkdtemp(prefix="sotn-nightmare-download-"))
    try:
        return baixar_pacote(url, sha, temporaria, aviso=print), sha, temporaria
    except BaseException:
        _apagar(temporaria)
        raise


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0].startswith("-") and argv[0] not in ("-h", "--help"):
        argv.insert(0, "instalar")
    ap = argparse.ArgumentParser(prog="nightmare_install", description=f"Instalador do {NOME}.")
    sub = ap.add_subparsers(dest="comando")
    ins = sub.add_parser("instalar", help="instala ou atualiza (padrão)")
    ins.add_argument("--pacote", help="o SOTN-Nightmare-<versão>-<plataforma>.zip (padrão: o que estiver ao lado)")
    ins.add_argument("--destino", help=f"pasta de instalação (padrão: {pasta_padrao()})")
    ins.add_argument("--sha256", help="SHA256 fixado do pacote")
    ins.add_argument("--url", help="baixa o pacote deste endereço https:// (exige --sha256)")
    ins.add_argument("--sem-gui", action="store_true", help="usa o terminal, sem janela")
    ins.add_argument("--sim", action="store_true", help="não pergunta nada")
    ins.add_argument("--abrir", action="store_true", help="abre o jogo ao terminar")
    ins.add_argument("--sem-soma", action="store_true",
                     help=f"aceita pacote sem {SOMAS} nem --sha256 (só para desenvolvimento)")
    ver = sub.add_parser("verificar", help="confere um pacote sem instalar")
    ver.add_argument("--pacote", required=True)
    ver.add_argument("--sha256")
    ver.add_argument("--sem-soma", action="store_true")
    args = ap.parse_args(argv)
    temporaria = None
    try:
        if args.comando == "verificar":
            manifesto, sha = verificar_pacote(args.pacote, args.sha256, not args.sem_soma, aviso=print)
            print(f"Pacote íntegro: {NOME} {manifesto['versao']} para {ROTULO[manifesto['plataforma']]}, "
                  f"{len(manifesto['arquivos'])} arquivos, SHA256 {sha}.")
            return 0
        plataforma = plataforma_atual()
        pacote, sha, temporaria = _resolver_pacote(args, plataforma)
        info = ler_info(pacote, plataforma)
        destino = Path(args.destino).expanduser() if args.destino else pasta_padrao(plataforma)
        if not args.sem_gui and not args.sim and _gui_possivel():
            try:
                return _gui(pacote, info, destino, sha, not args.sem_soma, True if args.abrir else None)
            except _SemGui:
                pass
        return _console(pacote, info, destino, sha, not args.sem_soma, args.sim, args.abrir)
    except ErroPacote as e:
        print(f"\nERRO: {e}", file=sys.stderr)
        return 2
    except ErroInstalacao as e:
        print(f"\nERRO: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nCancelado.", file=sys.stderr)
        return 130
    finally:
        if temporaria is not None:
            _apagar(temporaria)


if __name__ == "__main__":
    sys.exit(main())
