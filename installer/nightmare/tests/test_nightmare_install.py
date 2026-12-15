#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes do instalador do SOTN Online Nightmare com pacotes sintéticos: nenhum jogo, nenhum
binário, nenhuma rede. Tudo acontece numa pasta temporária, apagada no fim.

    python3 installer/nightmare/tests/test_nightmare_install.py -v
    python3 -m unittest discover -s installer/nightmare/tests -v

O "Python do jogo" dos pacotes de teste é um script que repassa para o Python que roda os testes,
então até os inicializadores (instalar.command/instalar.sh e o atalho do jogo) rodam de verdade.
"""

import contextlib
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

PASTA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA))
import build_windows_setup as ws  # noqa: E402
import build_package as bp  # noqa: E402
import nightmare_install as ni  # noqa: E402

PLAT = ni.plataforma_atual()
OUTRA_PLAT = "linux" if PLAT != "linux" else "macos"
PY_RUNTIME = ni.PADROES_PLATAFORMA[PLAT]["python"]


def sha(dados):
    return hashlib.sha256(dados).hexdigest()


def criar_stage(stage, versao, extras=None, sem=(), plataforma=PLAT):
    """Um stage com a estrutura real do release (scripts/build_release.sh): app/ e python/."""
    arquivos = {
        "app/launcher/app.py": ("import coop_env  # em app/harness: só importa com o PYTHONPATH certo\n"
                                f"print('SOTN Online Nightmare {versao}')\n"),
        "app/launcher/report.py": f'VERSION = "{versao}"\n',
        "app/harness/coop_env.py": "ENV = {}\n",
        "app/patcher/patcher.py": "# o patch é aplicado ao disco do próprio jogador\n",
        "app/patcher/manifest.json": json.dumps({"version": versao}) + "\n",
        "app/env.toml": '[paths]\nrepo = "."\n',
        "app/LICENSES/README.txt": "licenças\n",
        "app/bios/openbios.bin": "texto de teste com o nome da BIOS livre, que é permitida\n",
    }
    if plataforma == "windows":
        arquivos["python/python.exe"] = "falso"
        arquivos["python/pythonw.exe"] = "falso"
        arquivos["python/python314._pth"] = "python314.zip\n.\n..\\app\\launcher\n"
    else:
        arquivos["python/bin/python3"] = f'#!/bin/sh\nexec "{sys.executable}" "$@"\n'
    arquivos.update(extras or {})
    for nome in sem:
        arquivos.pop(nome, None)
    for rel, conteudo in arquivos.items():
        p = stage / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(conteudo if isinstance(conteudo, bytes) else conteudo.encode("utf-8"))
    if plataforma != "windows" and os.name != "nt" and (stage / "python/bin/python3").exists():
        os.chmod(str(stage / "python/bin/python3"), 0o755)
    return stage


def retrato(pasta):
    """{caminho relativo: (conteúdo, mtime em ns)} de cada arquivo da pasta."""
    pasta = Path(pasta)
    return {p.relative_to(pasta).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in sorted(pasta.rglob("*")) if p.is_file()}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="nightmare-teste-")).resolve()
        self.addCleanup(shutil.rmtree, str(self.tmp), True)
        self.saida = self.tmp / "release"
        self.destino = self.tmp / "Jogos" / "sotn-nightmare"
        self.avisos = []

    def pacote(self, versao, saida=None, extras=None, sem=(), **kw):
        stage = self.tmp / f"stage-{versao}"
        if not stage.exists():
            criar_stage(stage, versao, extras, sem)
        return bp.construir_pacote(stage, versao, PLAT, saida or self.saida, silencioso=True, **kw)

    def instalar(self, pacote, **kw):
        return ni.instalar(pacote, self.destino, aviso=self.avisos.append, **kw)

    def registro(self):
        return json.loads((self.destino / ni.MARCADOR).read_text(encoding="utf-8"))

    def sobras(self):
        if not self.destino.exists():
            return []
        return sorted(p.name for p in self.destino.iterdir()
                      if p.name.startswith(".nightmare-") or p.name.endswith(".tmp"))

    def criar_dados(self):
        """Castelos, saves, configurações e o disco importado pelo jogador, com datas antigas."""
        dados = self.destino / "data"
        for rel, conteudo in {
            "castles/Alucard/castle.json": b'{"nome": "Alucard"}',
            "castles/Alucard/slot1.save": bytes(range(256)) * 8,
            "settings.json": b'{"streamer": true}',
            "discos/disco-do-jogador.cue": b'FILE "disco-do-jogador.bin" BINARY\n',
        }.items():
            p = dados / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(conteudo)
        antigo = 1_000_000_000 * 10 ** 9   # 2001-09-09
        for p in dados.rglob("*"):
            os.utime(str(p), ns=(antigo, antigo))
        (self.destino / "minhas-notas.txt").write_text("não apagar", encoding="utf-8")
        return retrato(dados)

    def zip_manual(self, entradas, manifesto_extra=None, simbolicos=()):
        """Um pacote feito à mão, com manifesto coerente, para testar uma regra por vez."""
        base = {ni.PADROES_PLATAFORMA[PLAT]["python"]: b"py", ni.ENTRADA_PADRAO: b"print()\n"}
        base.update(entradas)
        manifesto = {"produto": ni.PRODUTO, "formato": ni.FORMATO, "versao": "9.9.9", "plataforma": PLAT,
                     "arquivos": {n: {"sha256": sha(c), "tamanho": len(c)} for n, c in base.items()}}
        manifesto.update(manifesto_extra or {})
        pasta = self.tmp / "manual"
        pasta.mkdir(exist_ok=True)
        caminho = pasta / f"SOTN-Nightmare-9.9.9-{PLAT}.zip"
        with zipfile.ZipFile(str(caminho), "w") as zf:
            zf.writestr(ni.MANIFESTO, json.dumps(manifesto))
            for nome, conteudo in base.items():
                zi = zipfile.ZipInfo(nome)
                if nome in simbolicos:
                    zi.create_system = 3
                    zi.external_attr = (0o120777) << 16
                zf.writestr(zi, conteudo)
        (pasta / ni.SOMAS).write_text(f"{ni.sha256_arquivo(caminho)}  {caminho.name}\n", encoding="utf-8")
        return caminho


class TestPacote(Base):
    def test_build_gera_pacote_verificavel_e_deterministico(self):
        p = self.pacote("1.0.0")
        manifesto, h = ni.verificar_pacote(p)
        self.assertEqual((manifesto["versao"], manifesto["plataforma"]), ("1.0.0", PLAT))
        self.assertIn(bp.CAMINHO_INSTALADOR, manifesto["arquivos"])
        self.assertEqual(ni.ler_somas(self.saida / ni.SOMAS)[p.name], h)
        self.assertTrue((self.saida / bp.nome_bootstrap(PLAT)).is_file())
        self.assertTrue((self.saida / "COMO-INSTALAR.txt").is_file())
        with zipfile.ZipFile(str(p)) as zf:
            for nome in zf.namelist():
                self.assertTrue(nome == ni.MANIFESTO or nome.split("/")[0] in ni.RAIZES, nome)
        outra = bp.construir_pacote(self.tmp / "stage-1.0.0", "1.0.0", PLAT, self.tmp / "outra", silencioso=True)
        self.assertEqual(ni.sha256_arquivo(outra), h, "o mesmo stage deve dar o mesmo pacote")

    def test_build_recusa_dados_de_jogo(self):
        for extra in ("app/discos/jogo.iso", "app/discos/jogo.cue", "app/discos/track1.bin",
                      "app/saves/slot.mcd", "app/saves/rapido.state"):
            with self.subTest(extra=extra):
                stage = criar_stage(self.tmp / ("s-" + extra.replace("/", "_")), "1.0.0", {extra: "x"})
                with self.assertRaises(ni.ErroPacote) as c:
                    bp.construir_pacote(stage, "1.0.0", PLAT, self.saida, silencioso=True)
                self.assertIn(extra, str(c.exception))
        self.assertEqual(list(self.saida.glob("*.zip")), [])

    def test_node_exige_arquivo_oficial_no_caminho_certo(self):
        caminho, tamanho, _ = ni.NODE_BIN[PLAT]
        self.assertIsNone(ni.problema_dados_de_jogo(caminho, tamanho))
        self.assertTrue(ni.problema_dados_de_jogo("app/bin/outro", tamanho))
        self.assertTrue(ni.problema_dados_de_jogo(caminho, tamanho + 1))
        stage = criar_stage(self.tmp / "node", "1.0.0", {caminho: "fake"})
        with self.assertRaisesRegex(ni.ErroPacote, "Node.js"):
            bp.construir_pacote(stage, "1.0.0", PLAT, self.saida, silencioso=True)

    def test_build_exige_o_python_do_jogo(self):
        stage = criar_stage(self.tmp / "sem-python", "1.0.0", sem=(PY_RUNTIME,))
        (stage / "python").mkdir(exist_ok=True)
        with self.assertRaises(ni.ErroPacote) as c:
            bp.construir_pacote(stage, "1.0.0", PLAT, self.saida, silencioso=True)
        self.assertIn("Python", str(c.exception))

    def test_build_windows_em_qualquer_sistema_com_bom(self):
        stage = criar_stage(self.tmp / "stage-win", "1.0.0", plataforma="windows")
        saida = self.tmp / "release-win"
        p = bp.construir_pacote(stage, "1.0.0", "windows", saida, silencioso=True)
        self.assertEqual(p.name, "SOTN-Nightmare-1.0.0-windows.zip")
        manifesto, _ = ni.verificar_pacote(p)
        self.assertEqual(manifesto["python"], "python/pythonw.exe")
        self.assertTrue((saida / "instalar.bat").is_file())
        self.assertTrue((saida / "instalar.ps1").read_bytes().startswith(bp.BOM))
        with self.assertRaises(ni.ErroPacote) as c:   # e não instala em outro sistema
            ni.abrir_pacote(p, "macos" if PLAT == "windows" else PLAT)
        self.assertIn("é para Windows", str(c.exception))

    def test_encontra_o_pacote_mais_novo_ao_lado(self):
        pasta = self.tmp / "downloads"
        pasta.mkdir()
        for nome in (f"SOTN-Nightmare-0.9.0-{PLAT}.zip", f"SOTN-Nightmare-0.10.0-{PLAT}.zip",
                     f"SOTN-Nightmare-0.10.0-beta1-{PLAT}.zip", f"SOTN-Nightmare-5.0.0-{OUTRA_PLAT}.zip",
                     f"SOTN-Coop-9.0.0-{PLAT}.zip", "SOTN-Coop-setup.exe"):
            (pasta / nome).write_bytes(b"")
        self.assertEqual(ni.encontrar_pacote(pasta, PLAT).name, f"SOTN-Nightmare-0.10.0-{PLAT}.zip")
        self.assertIsNone(ni.encontrar_pacote(self.tmp / "nao-existe", PLAT))


class TestInstalacao(Base):
    def test_importar_antes_da_instalacao(self):
        pasta = self.destino / "Importar"
        pasta.mkdir(parents=True)
        disco = pasta / "original.bin"
        disco.write_bytes(b"arquivo para o instalador")
        self.instalar(self.pacote("1.0.0"))
        self.assertEqual(disco.read_bytes(), b"arquivo para o instalador")

    def test_importar_nao_permite_pasta_de_outro_produto(self):
        (self.destino / "Importar").mkdir(parents=True)
        (self.destino / "arquivo-pessoal.txt").touch()
        with self.assertRaises(ni.ErroInstalacao):
            ni.examinar_destino(self.destino)

    def test_importar_recusa_link_simbolico(self):
        self.destino.mkdir(parents=True)
        try:
            (self.destino / "Importar").symlink_to(self.tmp, target_is_directory=True)
        except OSError:
            self.skipTest("links simbólicos indisponíveis")
        with self.assertRaises(ni.ErroInstalacao):
            ni.examinar_destino(self.destino)

    def test_instalacao_nova(self):
        p = self.pacote("1.0.0")
        r = self.instalar(p)
        self.assertEqual((r["versao"], r["anterior"]), ("1.0.0", None))
        self.assertIn("SOTN Online Nightmare 1.0.0", (self.destino / "app/launcher/app.py").read_text(encoding="utf-8"))
        self.assertTrue((self.destino / PY_RUNTIME).is_file())
        self.assertTrue((self.destino / bp.CAMINHO_INSTALADOR).is_file(), "o instalador vai junto, para o launcher se atualizar")
        self.assertTrue((self.destino / "data").is_dir())
        self.assertFalse((self.destino / ni.MANIFESTO).exists())
        registro = self.registro()
        self.assertEqual((registro["produto"], registro["versao"]), (ni.PRODUTO, "1.0.0"))
        self.assertEqual(registro["pacote_sha256"], ni.sha256_arquivo(p))
        self.assertEqual(self.sobras(), [])
        inicializador = self.destino / r["inicializador"]
        self.assertTrue(inicializador.is_file())
        if PLAT != "windows":
            self.assertTrue(os.access(str(inicializador), os.X_OK))
            self.assertTrue(os.access(str(self.destino / PY_RUNTIME), os.X_OK), "o bit de execução do runtime volta")
            saida = subprocess.run([str(inicializador)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   universal_newlines=True, timeout=60)
            self.assertEqual(saida.returncode, 0, saida.stderr)
            self.assertEqual(saida.stdout.strip(), "SOTN Online Nightmare 1.0.0")

    def test_atualizacao_troca_o_programa_e_preserva_data(self):
        self.instalar(self.pacote("1.0.0", extras={"app/launcher/so_na_1_0.py": "# removido na 1.1.0\n"}))
        dados = self.criar_dados()
        notas = (self.destino / "minhas-notas.txt").stat().st_mtime_ns
        r = self.instalar(self.pacote("1.1.0"))
        self.assertEqual((r["anterior"], r["versao"]), ("1.0.0", "1.1.0"))
        self.assertIn("1.1.0", (self.destino / "app/launcher/app.py").read_text(encoding="utf-8"))
        self.assertFalse((self.destino / "app/launcher/so_na_1_0.py").exists(), "nada da versão antiga sobra em app/")
        self.assertEqual(retrato(self.destino / "data"), dados, "data/ intacta: conteúdo e datas")
        self.assertEqual((self.destino / "minhas-notas.txt").stat().st_mtime_ns, notas)
        self.assertEqual((self.registro()["versao"], self.registro()["versao_anterior"]), ("1.1.0", "1.0.0"))
        self.assertEqual(self.sobras(), [])

    def test_reinstalar_a_mesma_versao_repara(self):
        p = self.pacote("1.0.0")
        self.instalar(p)
        dados = self.criar_dados()
        (self.destino / "app/harness/coop_env.py").unlink()
        r = self.instalar(p)
        self.assertEqual(r["anterior"], "1.0.0")
        self.assertTrue((self.destino / "app/harness/coop_env.py").is_file())
        self.assertEqual(retrato(self.destino / "data"), dados)

    def test_caminho_preservado_pelo_manifesto(self):
        self.instalar(self.pacote("1.0.0", preservar=["app/.env"]))
        gerado = self.destino / "app/.env/out/disc/gerado-do-disco-do-jogador.txt"
        gerado.parent.mkdir(parents=True)
        gerado.write_text("feito pelo launcher", encoding="utf-8")
        self.instalar(self.pacote("1.1.0", preservar=["app/.env"]))
        self.assertEqual(gerado.read_text(encoding="utf-8"), "feito pelo launcher")
        self.assertIn("1.1.0", (self.destino / "app/launcher/app.py").read_text(encoding="utf-8"))

    def test_nao_mistura_com_o_upstream_instalado(self):
        p = self.pacote("1.0.0")
        (self.destino / "app/launcher").mkdir(parents=True)
        (self.destino / "app/launcher/app.py").write_text("upstream", encoding="utf-8")
        (self.destino / "unins000.exe").write_bytes(b"MZ")
        (self.destino / "data/castles").mkdir(parents=True)
        (self.destino / "data/castles/castle.json").write_text("{}", encoding="utf-8")
        antes = retrato(self.destino)
        with self.assertRaises(ni.ErroInstalacao) as c:
            self.instalar(p)
        self.assertIn("outra instalação", str(c.exception))
        self.assertEqual(retrato(self.destino), antes)
        self.assertEqual(self.sobras(), [])

    def test_recusa_pasta_com_outros_arquivos_e_aceita_pasta_so_com_data(self):
        p = self.pacote("1.0.0")
        (self.destino / "fotos").mkdir(parents=True)
        with self.assertRaises(ni.ErroInstalacao) as c:
            self.instalar(p)
        self.assertIn("não está vazia", str(c.exception))
        (self.destino / "fotos").rmdir()
        dados = self.criar_dados()
        (self.destino / "minhas-notas.txt").unlink()
        self.instalar(p)
        self.assertEqual(retrato(self.destino / "data"), dados)

    def test_falha_no_meio_devolve_a_versao_anterior(self):
        self.instalar(self.pacote("1.0.0"))
        dados = self.criar_dados()
        programa = retrato(self.destino / "app")
        p2 = self.pacote("1.1.0")
        with mock.patch.object(ni, "_gravar_marcador", side_effect=OSError("disco cheio (simulado)")):
            with self.assertRaises(ni.ErroInstalacao) as c:
                self.instalar(p2)
        self.assertIn("versão anterior continua instalada", str(c.exception))
        self.assertEqual(retrato(self.destino / "app"), programa)
        self.assertTrue((self.destino / PY_RUNTIME).is_file())
        self.assertEqual(self.registro()["versao"], "1.0.0")
        self.assertEqual(retrato(self.destino / "data"), dados)
        self.assertEqual(self.sobras(), [])

    def test_instalacoes_simultaneas(self):
        with ni._exclusivo(self.destino.resolve()):
            with self.assertRaisesRegex(ni.ErroInstalacao, "Outro instalador"):
                self.instalar(self.pacote("1.0.0"))

    def test_recupera_uma_instalacao_interrompida(self):
        self.instalar(self.pacote("1.0.0"))
        dados = self.criar_dados()
        interrompida = self.destino / ".nightmare-antigo-teste"   # o processo morreu no meio da troca
        interrompida.mkdir()
        os.replace(str(self.destino / "app"), str(interrompida / "app"))
        (self.destino / ".nightmare-novo-teste").mkdir()
        ni._recuperar(self.destino, self.avisos.append)
        self.assertIn("1.0.0", (self.destino / "app/launcher/app.py").read_text(encoding="utf-8"))
        self.assertEqual(self.sobras(), [])
        self.instalar(self.pacote("1.1.0"))
        self.assertEqual(self.registro()["versao"], "1.1.0")
        self.assertEqual(retrato(self.destino / "data"), dados)


class TestRejeicao(Base):
    def test_pacote_corrompido_nao_toca_a_instalacao(self):
        self.instalar(self.pacote("1.0.0"))
        dados = self.criar_dados()
        programa = retrato(self.destino / "app")
        p2 = self.pacote("1.1.0")
        conteudo = bytearray(p2.read_bytes())
        conteudo[len(conteudo) // 2] ^= 0xFF
        p2.write_bytes(bytes(conteudo))
        with self.assertRaises(ni.ErroPacote) as c:
            self.instalar(p2)
        self.assertIn("corrompido", str(c.exception))
        self.assertEqual(retrato(self.destino / "app"), programa)
        self.assertEqual(retrato(self.destino / "data"), dados)
        self.assertEqual(self.registro()["versao"], "1.0.0")
        self.assertEqual(self.sobras(), [])

    def test_arquivo_adulterado_mesmo_com_somas_refeitas(self):
        p = self.pacote("1.0.0")
        adulterado = self.tmp / "adulterado" / p.name
        adulterado.parent.mkdir()
        with zipfile.ZipFile(str(p)) as original, zipfile.ZipFile(str(adulterado), "w") as novo:
            for info in original.infolist():
                conteudo = original.read(info)
                if info.filename == "app/launcher/app.py":
                    conteudo = conteudo.replace(b"print", b"PRINT")   # mesmo tamanho: só o SHA256 acusa
                novo.writestr(info, conteudo)
        (adulterado.parent / ni.SOMAS).write_text(f"{ni.sha256_arquivo(adulterado)}  {p.name}\n", encoding="utf-8")
        with self.assertRaises(ni.ErroPacote) as c:
            self.instalar(adulterado)
        self.assertIn("app/launcher/app.py", str(c.exception))
        self.assertFalse(self.destino.exists(), "a pasta criada para a instalação nova some se ela falha")

    def test_pacote_truncado(self):
        p = self.pacote("1.0.0")
        p.write_bytes(p.read_bytes()[: p.stat().st_size // 2])
        bp.atualizar_somas(self.saida, p.name, ni.sha256_arquivo(p))
        with self.assertRaises(ni.ErroPacote):
            self.instalar(p)
        self.assertFalse(self.destino.exists())

    def test_exige_somas_ou_sha256_fixado(self):
        p = self.pacote("1.0.0")
        h = ni.sha256_arquivo(p)
        (self.saida / ni.SOMAS).write_text(f"{'0' * 64}  outro-arquivo.zip\n", encoding="utf-8")
        with self.assertRaises(ni.ErroPacote) as c:
            self.instalar(p)
        self.assertIn("não lista", str(c.exception))
        (self.saida / ni.SOMAS).unlink()
        with self.assertRaises(ni.ErroPacote) as c:
            self.instalar(p)
        self.assertIn(ni.SOMAS, str(c.exception))
        with self.assertRaises(ni.ErroPacote):
            self.instalar(p, sha256_fixado="0" * 64)
        self.assertFalse(self.destino.exists())
        self.assertEqual(self.instalar(p, sha256_fixado=h.upper())["versao"], "1.0.0")

    def test_pacote_manual_valido_instala(self):
        self.instalar(self.zip_manual({"app/x.py": b"x"}))   # controle: o pacote manual é aceito
        self.assertTrue((self.destino / "app/x.py").is_file())

    def test_recusa_conteudo_perigoso(self):
        casos = {
            "caminho para fora": ({"../fora.txt": b"x"}, ()),
            "caminho absoluto": ({"/fora.txt": b"x"}, ()),
            "dados do jogador": ({"data/castles/castle.json": b"{}"}, ()),
            "fora de app/python": ({"outra/coisa.txt": b"x"}, ()),
            "disco": ({"app/discos/jogo.cue": b"FILE"}, ()),
            "bin que não é bios": ({"app/discos/track1.bin": b"x"}, ()),
            "link simbólico": ({"app/link": b"/etc/passwd"}, ("app/link",)),
            "maiúsculas": ({"app/A.py": b"a", "app/a.py": b"b"}, ()),
        }
        for caso, (entradas, simbolicos) in casos.items():
            with self.subTest(caso=caso):
                with self.assertRaises(ni.ErroPacote):
                    self.instalar(self.zip_manual(entradas, simbolicos=simbolicos))
                self.assertFalse(self.destino.exists())
                self.assertFalse((self.tmp / "fora.txt").exists())

    def test_recusa_outro_produto_outra_plataforma_outro_formato(self):
        casos = {
            "não é do": {"produto": "sotn-coop"},
            "é para": {"plataforma": OUTRA_PLAT},
            "Formato": {"formato": ni.FORMATO + 1},
            "este computador é": {"arquiteturas": ["arquitetura-que-nao-existe"]},
            "Versão inválida": {"versao": "1.0; rm -rf"},
        }
        for trecho, extra in casos.items():
            with self.subTest(trecho=trecho):
                with self.assertRaises(ni.ErroPacote) as c:
                    self.instalar(self.zip_manual({}, extra))
                self.assertIn(trecho, str(c.exception))
                self.assertFalse(self.destino.exists())


class TestHttps(Base):
    """Distribuição futura por HTTPS: a rede é sempre simulada."""

    def setUp(self):
        super().setUp()
        sem_rede = mock.patch.object(ni, "_abrir_https", side_effect=AssertionError("rede não pode ser usada"))
        sem_rede.start()
        self.addCleanup(sem_rede.stop)

    def test_so_https_com_sha256_fixado_e_nome_de_pacote(self):
        nome = f"SOTN-Nightmare-1.0.0-{PLAT}.zip"
        for url, h in ((f"http://exemplo.invalid/{nome}", "0" * 64),
                       (f"https://exemplo.invalid/{nome}", ""),
                       (f"https://exemplo.invalid/{nome}", "123"),
                       ("https://exemplo.invalid/qualquer.zip", "0" * 64)):
            with self.subTest(url=url, sha256=h):
                with self.assertRaises(ni.ErroInstalacao):
                    ni.baixar_pacote(url, h, self.tmp)

    def test_baixa_e_confere_o_sha256(self):
        p = self.pacote("1.0.0")
        conteudo = p.read_bytes()
        url = f"https://exemplo.invalid/releases/{p.name}"
        pasta = self.tmp / "baixados"
        pasta.mkdir()
        with self.assertRaises(ni.ErroPacote):
            ni.baixar_pacote(url, "f" * 64, pasta, abrir_url=lambda _url: io.BytesIO(conteudo))
        self.assertEqual(list(pasta.iterdir()), [], "download recusado não fica no disco")
        baixado = ni.baixar_pacote(url, sha(conteudo), pasta, abrir_url=lambda _url: io.BytesIO(conteudo))
        self.assertEqual(baixado.read_bytes(), conteudo)

    def test_instala_pela_url_com_sha256_fixado(self):
        p = self.pacote("1.0.0")
        conteudo = p.read_bytes()
        url = f"https://exemplo.invalid/releases/{p.name}"
        args = ["instalar", "--url", url, "--destino", str(self.destino), "--sem-gui", "--sim"]
        with mock.patch.object(ni, "_abrir_https", lambda _url: io.BytesIO(conteudo)):
            codigo, texto = rodar(args + ["--sha256", "e" * 64])
            self.assertEqual(codigo, 2, texto)
            self.assertFalse(self.destino.exists())
            codigo, texto = rodar(args + ["--sha256", sha(conteudo)])
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.registro()["versao"], "1.0.0")


def rodar(argumentos):
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(saida):
        codigo = ni.main(list(argumentos))
    return codigo, saida.getvalue()


class TestLinhaDeComando(Base):
    def test_instalar_verificar_e_recusar(self):
        p = self.pacote("1.0.0")
        codigo, texto = rodar(["verificar", "--pacote", str(p)])
        self.assertEqual(codigo, 0, texto)
        self.assertIn("Pacote íntegro", texto)
        codigo, texto = rodar(["--pacote", str(p), "--destino", str(self.destino), "--sem-gui", "--sim"])
        self.assertEqual(codigo, 0, texto)
        self.assertIn("instalado em", texto)
        self.assertIn("disco", texto)
        dados = self.criar_dados()
        p2 = self.pacote("1.1.0")
        p2.write_bytes(p2.read_bytes()[:-10])
        codigo, texto = rodar(["--pacote", str(p2), "--destino", str(self.destino), "--sem-gui", "--sim"])
        self.assertEqual(codigo, 2, texto)
        self.assertIn("ERRO", texto)
        self.assertEqual(self.registro()["versao"], "1.0.0")
        self.assertEqual(retrato(self.destino / "data"), dados)


@unittest.skipIf(PLAT == "windows", "instalar.sh é para macOS e Linux")
class TestInicializadorShell(Base):
    def setUp(self):
        super().setUp()
        if not (shutil.which("unzip") or shutil.which("bsdtar")) or not (shutil.which("shasum") or shutil.which("sha256sum")):
            self.skipTest("sem unzip/bsdtar ou shasum/sha256sum")
        self.tmpdir = self.tmp / "TMPDIR"
        self.tmpdir.mkdir()

    def rodar_script(self, pasta):
        return subprocess.run(["/bin/sh", str(pasta / bp.nome_bootstrap(PLAT)), "--sem-gui", "--sim",
                               "--destino", str(self.destino)],
                              env=dict(os.environ, TMPDIR=str(self.tmpdir)), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True, timeout=300)

    def test_instala_atualiza_e_recusa_pelo_inicializador(self):
        self.pacote("1.0.0")
        r = self.rodar_script(self.saida)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.registro()["versao"], "1.0.0")
        self.assertEqual(list(self.tmpdir.iterdir()), [], "a extração temporária é apagada")
        dados = self.criar_dados()

        saida2 = self.tmp / "release-1.1.0"
        p2 = self.pacote("1.1.0", saida=saida2)
        r = self.rodar_script(saida2)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.registro()["versao"], "1.1.0")
        self.assertEqual(retrato(self.destino / "data"), dados)

        conteudo = bytearray(p2.read_bytes())
        conteudo[100] ^= 0x01
        p2.write_bytes(bytes(conteudo))
        r = self.rodar_script(saida2)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("corrompido", r.stderr)
        self.assertEqual(self.registro()["versao"], "1.1.0")
        self.assertEqual(retrato(self.destino / "data"), dados)
        self.assertEqual(list(self.tmpdir.iterdir()), [])

    def test_recusa_sem_somas_e_com_dois_pacotes(self):
        self.pacote("1.0.0")
        self.pacote("1.1.0")
        r = self.rodar_script(self.saida)
        self.assertEqual(r.returncode, 2)
        self.assertIn("deixe só", r.stderr)
        (self.saida / f"SOTN-Nightmare-1.0.0-{PLAT}.zip").unlink()
        (self.saida / ni.SOMAS).unlink()
        r = self.rodar_script(self.saida)
        self.assertEqual(r.returncode, 2)
        self.assertIn("SHA256SUMS.txt", r.stderr)
        self.assertFalse(self.destino.exists())


class TestInnoSetup(Base):
    def test_iss_do_nightmare_nao_se_confunde_com_o_upstream(self):
        iss = bp.preparar_iss(self.tmp / "iscc")
        self.assertTrue(iss.read_bytes().startswith(bp.BOM), "o ISCC precisa do BOM para os acentos")
        texto = iss.read_text(encoding="utf-8-sig")
        self.assertIn('#define AppId "SOTN Online Nightmare"', texto)
        self.assertNotIn('#define AppId "SOTN Co-op"', texto)
        self.assertIn(r"DefaultDirName={sd}\Games\sotn-nightmare", texto)
        self.assertIn("BrazilianPortuguese.isl", texto)
        self.assertIn(ni.MARCADOR, texto)
        apaga_na_atualizacao = texto.split("[InstallDelete]")[1].split("[Files]")[0]
        self.assertIn('Name: "{app}\\python"', apaga_na_atualizacao)
        self.assertNotIn("{app}\\data", apaga_na_atualizacao)
        self.assertIn("PrepareToInstall", texto)
        self.assertNotIn("DelTree(", texto)
        self.assertNotIn("PrevAppDir", texto)


class WindowsStandalone(unittest.TestCase):
    def test_package_verification_before_compiler(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(ws.subprocess, "run") as tool:
            root = Path(directory)
            target = root / "SOTN-Nightmare-local-windows.zip"
            target.write_bytes(b"bad")
            manifest = root / "SHA256SUMS.txt"
            manifest.write_text(f"{'0' * 64}  {target.name}")
            with self.assertRaisesRegex(ValueError, "checksum"):
                ws.build(root)
            manifest.write_text(f"{ws.sha256(target)}  ../{target.name}")
            with self.assertRaisesRegex(ValueError, "Windows release"):
                ws.build(root)
            tool.assert_not_called()

    def test_missing_runtime(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(ws.subprocess, "run") as tool:
            root = Path(directory)
            target = root / "SOTN-Nightmare-local-windows.zip"
            with zipfile.ZipFile(target, "w") as archive:
                archive.writestr("app/installer/nightmare/nightmare_install.py", b"")
                archive.writestr("python/../python.exe", b"")
            (root / "SHA256SUMS.txt").write_text(f"{ws.sha256(target)}  {target.name}")
            with self.assertRaisesRegex(ValueError, "Missing Windows"):
                ws.build(root)
            tool.assert_not_called()
            self.assertFalse(list(root.glob("*.exe")))


if __name__ == "__main__":
    unittest.main()
