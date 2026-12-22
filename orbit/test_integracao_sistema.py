import pathlib
import unittest
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'orbit'))
import catalogo_comandos as CATALOGO

ROOT = pathlib.Path(__file__).resolve().parents[1]

class IntegracaoSistemaTests(unittest.TestCase):
    def read(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_painel_oficial_nao_tem_fallback_silencioso(self):
        src = self.read("orbit/dashboard.py")
        self.assertIn("import painel_inst", src)
        self.assertIn('name="ptrio-panel-engine"', src)
        self.assertNotIn("usando o antigo", src)
        self.assertNotIn("page = render(D)", src)

    def test_manifesto_rastreia_caminhos_de_integracao(self):
        src = self.read("orbit/artefatos_telegram.py")
        for rel in (
            "orbit/painel_inst.py", "orbit/painel2.py", "orbit/poller_local.py",
            "orbit/tg_comandos.py", "orbit/menu_telegram.py",
            ".github/workflows/orbit.yml", "docs/ARQUITETURA_INTEGRADA.md",
        ):
            self.assertIn(rel, src)
        self.assertIn('manifest.get("git_commit") != commit', src)

    def test_pdf_consolidado_incorpora_os_htmls(self):
        src = self.read("orbit/pdf_sistema.py")
        for rel in ("site/index.html", "site/critica.html", "site/forense.html"):
            self.assertIn(rel, src)
        self.assertIn("CONTEUDO DOS HTMLS GERADOS", src)
        self.assertIn("class TextoHTML", src)

    def test_documentos_telegram_tem_resposta_imediata_e_worker(self):
        src = self.read("orbit/poller_local.py")
        self.assertIn("Pedido recebido. Estou gerando", src)
        self.assertIn('threading.Thread(target=worker', src)
        self.assertIn('site/ptrio_documentos.zip', src)
        self.assertIn('site/ptrio_sistema.pdf', src)

    def test_contrato_cobre_as_seis_camadas_e_ia(self):
        src = self.read("docs/ARQUITETURA_INTEGRADA.md")
        for term in ("Histórico e dados", "Motor central", "Apresentação",
                     "Comunicação", "Operação", "Governança",
                     "colaboração com outras IAs", "Critérios de aceite"):
            self.assertIn(term, src)

    def test_comando_integracao_existe_nos_dois_caminhos_telegram(self):
        local = self.read("orbit/poller_local.py")
        cloud = self.read("orbit/tg_comandos.py")
        menu = self.read("orbit/menu_telegram.py")
        self.assertIn('if cmd == "/integracao":', local)
        self.assertIn('elif cmd == "/integracao":', cloud)
        self.assertIn('"/orbit"', local)
        self.assertIn('("/orbit", "/menu")', cloud)
        self.assertIn('act.startswith("cat:")', local)
        self.assertIn('data.startswith("dl:")', local)
        self.assertIn("from catalogo_comandos import COMANDOS", menu)
        catalogo = self.read("orbit/catalogo_comandos.py")
        self.assertIn('"integracao"', catalogo)
        self.assertIn('("orbit",', catalogo)
        self.assertNotIn('("integracao",', catalogo)
        self.assertIn("MENU_KB = inline_keyboard()", local)
        self.assertIn("MAIN_MENU = inline_keyboard()", cloud)

    def test_catalogo_unico_alimenta_menu_ajuda_e_botoes(self):
        menu = self.read("orbit/menu_telegram.py")
        local = self.read("orbit/poller_local.py")
        cloud = self.read("orbit/tg_comandos.py")
        self.assertIn("from catalogo_comandos import COMANDOS", menu)
        self.assertIn("from catalogo_comandos import ajuda_texto, inline_keyboard", local)
        self.assertIn("from catalogo_comandos import ajuda_texto, inline_keyboard", cloud)
        self.assertIn("MENU_KB = inline_keyboard()", local)
        self.assertIn("MAIN_MENU = inline_keyboard()", cloud)
        for command, _description in CATALOGO.COMANDOS:
            self.assertIn('"/' + command + '"', cloud, "handler/alias ausente: " + command)

    def test_tres_relatorios_compartilham_tema_e_dossie_vai_no_zip(self):
        theme = self.read("orbit/painel_tema.py")
        self.assertIn("CSS_DOCUMENTOS", theme)
        for rel in ("orbit/painel_inst.py", "orbit/revisao.py", "orbit/forense.py"):
            self.assertIn("CSS_DOCUMENTOS", self.read(rel), rel)
        artifacts = self.read("orbit/artefatos_telegram.py")
        self.assertIn('"DOSSIE_PAINEL.md"', artifacts)
        self.assertIn('"PASSAGEM_IA.md", "DOSSIE_PAINEL.md", "EXTERNO.md"', artifacts)
        self.assertIn('"orbit/painel_tema.py"', artifacts)

    def test_auditoria_dependencias_e_somente_leitura(self):
        src = self.read("orbit/auditoria_dependencias.py")
        self.assertIn("CANDIDATOS PARA INVESTIGACAO MANUAL", src)
        self.assertIn("NAO SAO DECLARADOS OBSOLETOS", src)
        self.assertIn("Nenhum arquivo foi removido", src)
        self.assertNotIn("os.remove(", src)
        self.assertNotIn("unlink(", src)


    def test_termux_abre_apenas_o_painel_institucional(self):
        menu = self.read("orbit/menu.sh")
        self.assertIn('python3 "$raiz/orbit/dashboard.py" "$raiz" "$raiz/site"', menu)
        self.assertIn('termux-open "$arquivo"', menu)
        self.assertIn('site/index.html', menu)
        self.assertNotIn('python3 orbit/tela.py', menu)
        self.assertNotIn('python3 orbit/painel2.py', menu)
        self.assertIn('Falha ao gerar o painel oficial', menu)

    def test_documentacao_ia_informa_caminhos_sem_segredos(self):
        doc = self.read("docs/CONEXAO_IA_E_AMBIENTE.md")
        for item in ("~/PTRIO-ORBIT", "$GITHUB_WORKSPACE", "orbit/menu.sh",
                     "data/store/data.db", "data/lab/lab.db",
                     "$HOME/.ptrio_tg.env", "TG_TOKEN", "TG_CHAT",
                     "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID",
                     "docs/CONEXAO_IA_E_AMBIENTE.md"):
            self.assertIn(item, doc)
        self.assertIn("Nunca", doc)
        self.assertIn("portas TCP", doc)

if __name__ == "__main__":
    unittest.main()
