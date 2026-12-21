"""Catalogo unico de comandos e botoes do Telegram (nuvem + Termux)."""

COMANDOS = [
    ("menu", "Menu interativo com botoes"),
    ("estado", "Arquivo de estado operacional"),
    ("arquivo", "Baixar arquivo por nome"),
    ("owner", "Definir poller local ou nuvem"),
    ("status", "Estado operacional do sistema"),
    ("hoje", "Resultados de hoje"),
    ("grafico", "Grafico H1 em PNG"),
    ("estrategias", "Grafico de estrategias em PNG"),
    ("heatmap", "Cobertura por horario em PNG"),
    ("pdf", "Relatorio estatistico PDF"),
    ("painel", "Painel HTML institucional atualizado"),
    ("critica", "Critica HTML atualizada"),
    ("pacote", "Pacote ZIP com documentos e graficos"),
    ("documentos", "Regenerar, validar e enviar o pacote integrado"),
    ("verificar", "Conferir hashes e atualizacao dos documentos"),
    ("sistema", "PDF consolidado com painel, critica e forense"),
    ("versao", "Commit e branch atuais"),
    ("logs", "Ultimas execucoes e logs Git"),
    ("historico", "Historico de commits"),
    ("saude", "Estado dos arquivos e bancos"),
    ("diagnostico", "Saude, integridade e versao"),
    ("integracao", "Diagnostico integrado somente leitura"),
    ("auditoria", "Auditoria das fontes"),
    ("forense", "Auditoria forense HTML/JSON"),
    ("testes", "Testes de sintaxe e regressao"),
    ("integridade", "Integridade dos bancos SQLite"),
    ("backup", "Backup dos arquivos operacionais"),
    ("comparar", "Comparar alteracoes recentes"),
    ("analisar", "Analise estatistica somente leitura"),
    ("agendar", "Agendar rotina: nome, frequencia e acao"),
    ("cancelar", "Cancelar rotina agendada"),
    ("corrigir", "Preparar PR de correcao, sem merge"),
    ("atualizar", "Preparar PR de atualizacao, sem merge"),
    ("deploy", "Solicitar deploy com confirmacao"),
    ("agendar", "Agendar uma rotina"),
    ("cancelar", "Cancelar rotina agendada"),
    ("agenda", "Listar rotinas agendadas"),
    ("baixar", "Baixar um artefato especifico"),
    ("fontes", "Resumo de cobertura das fontes"),
    ("ajuda", "Ajuda e lista de comandos"),
]

BUTTON_ROWS = [
    [("Grafico H1", "h1"), ("Estrategias", "strat")],
    [("PDF completo", "pdf"), ("Critica", "critica")],
    [("Estado", "estado"), ("Fontes", "fontes")],
    [("Painel HTML", "painel"), ("Pacote ZIP", "pacote")],
    [("Todos os documentos", "documentos"), ("Verificar hashes", "verificar")],
    [("Sistema PDF", "sistema"), ("Auditoria forense", "forense")],
    [("Hoje", "hoje"), ("Atualizar", "refresh")],
    [("Versao", "versao"), ("Saude", "saude")],
    [("Diagnostico", "diag"), ("Integracao", "integracao")],
    [("Logs", "logs"), ("Historico", "historico")],
    [("Auditoria", "audit"), ("Testes", "testes")],
    [("Integridade", "integridade"), ("Backup", "backup")],
    [("Comparar", "comparar"), ("Analisar", "analisar")],
    [("Corrigir PR", "corrigir"), ("Atualizar PR", "atualizar")],
    [("Deploy", "deploy"), ("Agenda", "agenda")],
    [("Ajuda", "ajuda")],
]

def inline_keyboard():
    return {"inline_keyboard": [
        [{"text": label, "callback_data": "act:" + action} for label, action in row]
        for row in BUTTON_ROWS
    ]}

def ajuda_texto():
    linhas = ["PT-RIO ORBIT — comandos:"]
    linhas.extend(f"/{cmd} — {descricao}" for cmd, descricao in COMANDOS)
    linhas.append("Aliases aceitos: /start, /help, /relatorio, /h1, /strat, /zip, /tudo, /check.")
    return "\n".join(linhas)
