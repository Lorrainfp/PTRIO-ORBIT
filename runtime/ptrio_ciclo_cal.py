"""Launcher do ptrio_ciclo.py com horarios extras validos (calendario por dia da semana).
Uso: igual ao ptrio_ciclo.py. Env PTRIO_SLOTS_EXTRA="19:00 ..." (padrao: 19:00).
Nao altera nenhum arquivo original: so acrescenta horarios a lista de validos, em memoria."""
import os, re, runpy, sys
sys.dont_write_bytecode = True
RT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RT)
import ptrio_lab_core as core
extra = {s for s in os.environ.get("PTRIO_SLOTS_EXTRA", "19:00").split()
         if re.fullmatch(r"([01]\d|2[0-3]):00", s)}
core.SLOTS = tuple(sorted(set(core.SLOTS) | extra))
sys.argv[0] = os.path.join(RT, "ptrio_ciclo.py")
runpy.run_path(sys.argv[0], run_name="__main__")
