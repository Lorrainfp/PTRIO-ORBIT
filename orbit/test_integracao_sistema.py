import pathlib
import unittest
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "orbit"))

class IntegracaoSistemaTests(unittest.TestCase):
    def read(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_painel_oficial_nao_tem_fallback_silencioso(self):
        src = self.read("orbit/dashboard.py")
        self.assertIn("import painel_inst", src)
        self.assertIn('name="ptrio-panel-engine"', src)
        self.assertNotIn("usando o antigo", src)
        self.assertNotIn("page = render(D)", src)

    def test_menu_termux_abre_o_painel_oficial(self):
        menu = self.read("orbit/menu.sh")
        self.assertIn("python3 orbit/dashboard.py . site", menu)
        self.assertIn('termux-open "$PWD/site/index.html"', menu)
        self.assertIn('1) Abrir painel institucional no navegador', menu)
        self.assertNotIn("tg_cmd", menu)
        self.assertNotIn("Telegram", menu)

    def test_rotina_nao_envia_mensagens_externas(self):
        script = self.read("orbit/orbit.sh")
        workflow = self.read(".github/workflows/orbit.yml")
        for forbidden in ("TG_TOKEN", "TG_CHAT", "tg.py", "api.telegram.org", "modo=telegram"):
            self.assertNotIn(forbidden, script)
            self.assertNotIn(forbidden, workflow)

    def test_document_package_tracks_operational_sources(self):
        src = self.read("orbit/artefatos_documentos.py")
        for rel in (
            "orbit/dashboard.py", "orbit/painel_inst.py", "orbit/menu.sh",
            "orbit/orbit.sh", ".github/workflows/orbit.yml",
            ".github/workflows/documentos-ci.yml", "docs/ARQUITETURA_INTEGRADA.md",
            "runtime/ptrio_lab_x5.py", "docs/REFERENCIA_MENSAGERIA_SUSPENSA.md",
        ):
            self.assertIn(rel, src)
        self.assertIn('manifest.get("git_commit") != commit', src)

    def test_pdf_consolidado_incorpora_os_htmls(self):
        src = self.read("orbit/pdf_sistema.py")
        for rel in ("site/index.html", "site/critica.html", "site/forense.html"):
            self.assertIn(rel, src)
        self.assertIn("CONTEUDO DOS HTMLS GERADOS", src)
        self.assertIn("class TextoHTML", src)

    def test_contrato_cobre_camadas_e_fluxo_termux_github(self):
        src = self.read("docs/ARQUITETURA_INTEGRADA.md")
        for term in ("Histórico e dados", "Motor central", "Apresentação",
                     "Operação", "Governança", "Termux", "GitHub Actions",
                     "Critérios de aceite"):
            self.assertIn(term, src)

    def test_integracao_e_diagnostico_somente_leitura(self):
        src = self.read("orbit/integracao.py")
        self.assertIn("orbit/artefatos_documentos.py", src)
        self.assertNotIn("poller_local.py", src)
        self.assertNotIn("tg_comandos.py", src)
        self.assertNotIn("catalogo_comandos.py", src)

    def test_tres_relatorios_compartilham_tema_e_dossie_vai_no_zip(self):
        theme = self.read("orbit/painel_tema.py")
        self.assertIn("CSS_DOCUMENTOS", theme)
        for rel in ("orbit/painel_inst.py", "orbit/revisao.py", "orbit/forense.py"):
            self.assertIn("CSS_DOCUMENTOS", self.read(rel), rel)
        artifacts = self.read("orbit/artefatos_documentos.py")
        self.assertIn('"DOSSIE_PAINEL.md"', artifacts)
        self.assertIn('"PASSAGEM_IA.md", "DOSSIE_PAINEL.md", "EXTERNO.md"', artifacts)
        self.assertIn('"orbit/painel_tema.py"', artifacts)

    def test_integracao_telegram_nao_faz_parte_dos_arquivos_ativos(self):
        forbidden = (
            "orbit/poller_local.py", "orbit/tg_comandos.py", "orbit/tg.py",
            "orbit/menu_telegram.py", "orbit/catalogo_comandos.py",
            "runtime/ptrio_telegram.py", ".github/workflows/aviso-alteracoes.yml",
            ".github/workflows/telegram-artifacts.yml", "orbit/agent.py",
        )
        for rel in forbidden:
            self.assertFalse((ROOT / rel).exists(), rel)


    def test_telegram_reference_is_preserved_but_explicitly_suspended(self):
        ref = self.read("docs/REFERENCIA_MENSAGERIA_SUSPENSA.md")
        self.assertIn("SUSPENSA", ref)
        for item in ("https://api.telegram.org", "TELEGRAM_BOT_TOKEN",
                     "TELEGRAM_CHAT_ID", "TG_TOKEN", "TG_CHAT",
                     "PTRIO_TG_API", "sendDocument", "getUpdates"):
            self.assertIn(item, ref)
        self.assertIn("não apagar", ref.lower())
        self.assertNotIn("123456789:ABC", ref)

    def test_manifesto_nao_registra_modulo_de_mensageria(self):
        sums = self.read("runtime/SHA256SUMS")
        self.assertNotIn("ptrio_telegram.py", sums)

if __name__ == "__main__":
    unittest.main(verbosity=2)
