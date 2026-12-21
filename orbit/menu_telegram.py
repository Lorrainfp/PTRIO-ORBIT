#!/usr/bin/env python3
"""
orbit/menu_telegram.py - registra comandos no menu / do Telegram via setMyCommands.
Nao envia mensagens no chat (evita spam). Le TG_TOKEN do ambiente.
"""
import os
import json
import urllib.request

COMANDOS = [
    ("menu", "Menu interativo com botoes"),
    ("status", "ESTADO.md com botoes"),
    ("hoje", "Sorteios de hoje"),
    ("grafico", "Grafico H1 (PNG)"),
    ("estrategias", "Grafico de estrategias (PNG)"),
    ("heatmap", "Cobertura hora x dia (PNG)"),
    ("pdf", "Relatorio PDF completo"),
    ("painel", "Painel HTML atualizado"),
    ("critica", "Critica HTML atualizada"),
    ("pacote", "ZIP com estado + PDF + HTML + PNGs"),
    ("documentos", "Regenerar, validar e enviar todos os documentos"),
    ("verificar", "Verificar hashes e atualizacao dos documentos"),
    ("sistema", "PDF completo do sistema e passagem de servico"),
    ("versao", "Commit/branch atual"),
    ("logs", "Ultimos runs e git log"),
    ("historico", "Ultimos commits"),
    ("saude", "Checagem de arquivos e bancos"),
    ("diagnostico", "Saude + integridade + versao"),
    ("integracao", "Diagnostico integrado: dados, painel, artefatos e versao"),
    ("auditoria", "Auditoria revisao.py"),
    ("forense", "Auditoria HTML, hashes e grupos"),
    ("testes", "Testes de sintaxe orbit/*.py"),
    ("integridade", "PRAGMA integrity_check nos DBs"),
    ("backup", "ZIP rapido dos arquivos-chave"),
    ("comparar", "Diff HEAD~1 + saude"),
    ("analisar", "Analise somente leitura"),
    ("corrigir", "Preparar PR de correcao (sem merge)"),
    ("atualizar", "Preparar PR de atualizacao (sem merge)"),
    ("deploy", "Solicitar deploy com confirmacao"),
    ("agendar", "Agendar rotina"),
    ("cancelar", "Cancelar rotina agendada"),
    ("agenda", "Listar rotinas agendadas"),
    ("baixar", "Baixar arquivo"),
    ("fontes", "Auditoria das fontes"),
    ("ajuda", "Lista de comandos"),
]

def main():
    token = os.environ.get("TG_TOKEN", "").strip()
    if not token:
        print("menu_telegram: TG_TOKEN ausente; pulando setMyCommands")
        return 0
    payload = {
        "commands": [{"command": c, "description": d[:100]} for c, d in COMANDOS]
    }
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/setMyCommands",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
        if data.get("ok"):
            print(f"menu_telegram: {len(COMANDOS)} comandos registrados no menu do Telegram")
            return 0
        print(f"menu_telegram: setMyCommands respondeu {data}")
        return 1
    except Exception as e:
        print(f"menu_telegram: falha {type(e).__name__}: {e}")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
