"""HORÁRIOS DOS PERFIS "[Lugar] no Mapa" (dono, 01/01/2027, 01h05: "todos os perfis postem no mínimo 5 vídeos por dia, cada perfil, em horários de pico, todos os dias, sem falta").
Substitui todas as regras antigas (postar assim que fica pronto, 6 por dia, 12 horários espalhados).
  1) o vídeo pronto pega o próximo horário de PICO livre de hoje;
  2) acabaram os picos de hoje e o perfil ainda não tem 5 no dia: sai em horário EXTRA de hoje;
  3) já tem os 5 de hoje: guarda nos picos de AMANHÃ (é o estoque que garante o dia seguinte);
  4) amanhã também está cheio: sai como extra de hoje, ou guarda para depois de amanhã. Não há teto por dia.
  python3 horarios.py     mostra, para os 8 perfis, o que já saiu, o que está marcado e quanto falta para os 5 de hoje e de amanhã"""
import datetime as dt, random
from zoneinfo import ZoneInfo
TZ = ZoneInfo("America/Sao_Paulo")
ORDEM = ["mapa-sc", "mapa-rs", "mapa-pr", "mapa-mg", "mapa-mt", "mapa-sp", "mapa-norte", "mapa-br", "mapa-rj"]
MINIMO = 5
PICO = ["07:00", "12:00", "15:30", "18:30", "21:00"]                       # manhã, almoço, tarde, fim do dia e noite; 3 min de diferença entre um perfil e outro
EXTRA = ["08:30", "10:00", "13:45", "17:00", "19:45", "22:15"]
INTERVALO = 40   # minutos entre dois vídeos do mesmo perfil
def _slot(dia, hhmm, conta):
    h, m = map(int, hhmm.split(":")); return dt.datetime(dia.year, dia.month, dia.day, h, m, tzinfo=TZ) + dt.timedelta(minutes=(ORDEM.index(conta) if conta in ORDEM else 0) * 3)
def _dias(conta, itens):
    out = []
    for x in itens:
        if x.get("conta") == conta and x.get("quando") and not x.get("limpeza") and not str(x.get("arquivo", "")).endswith("-tt.mp4"):
            try: q = dt.datetime.fromisoformat(x["quando"]); out.append((q if q.tzinfo else q.replace(tzinfo=TZ)).astimezone(TZ))
            except Exception: pass
    return out
def livres(conta, usados, dia, lista, agora):
    return [s for s in (_slot(dia, h, conta) for h in lista) if s >= agora + dt.timedelta(minutes=2) and all(abs((q - s).total_seconds()) >= INTERVALO * 60 for q in usados)]
def horario(conta, itens, agora=None, folga=0):
    agora = (agora or dt.datetime.now(TZ)).astimezone(TZ).replace(microsecond=0); U = _dias(conta, itens); hoje_, am = agora.date(), agora.date() + dt.timedelta(days=1)
    n = sum(1 for q in U if q.date() == hoje_)
    def extra():
        L = livres(conta, U, hoje_, EXTRA, agora)
        if L: return L[0]
        s = agora + dt.timedelta(minutes=2); ult = [q for q in U if abs((q - s).total_seconds()) < INTERVALO * 60]   # fim da noite: o primeiro minuto que respeita o intervalo
        while ult and s.date() == hoje_: s += dt.timedelta(minutes=5); ult = [q for q in U if abs((q - s).total_seconds()) < INTERVALO * 60]
        return s if s.date() == hoje_ else None
    L = livres(conta, U, hoje_, PICO, agora)
    if L: return L[0]
    if n < MINIMO:
        s = extra()
        if s: return s
    L = livres(conta, U, am, PICO, agora)
    if L: return L[0]
    L = livres(conta, U, hoje_, EXTRA, agora)
    if L: return L[0]
    for k in range(2, 15):
        L = livres(conta, U, hoje_ + dt.timedelta(days=k), PICO, agora)
        if L: return L[0]
    return agora + dt.timedelta(minutes=2)
def hoje(conta, itens, agora=None):
    """Quantos vídeos deste perfil já saíram ou estão marcados para HOJE (dia de Brasília)."""
    d = (agora or dt.datetime.now(TZ)).astimezone(TZ).date(); return sum(1 for q in _dias(conta, itens) if q.date() == d)
def de_hoje_em_diante(conta, itens, agora=None):
    d = (agora or dt.datetime.now(TZ)).astimezone(TZ).date(); return sum(1 for q in _dias(conta, itens) if q.date() >= d)
if __name__ == "__main__":
    import json, pathlib
    A = pathlib.Path(__file__).resolve().parent; I = [x for f in ("agenda.json", "publicados.json") for x in json.loads((A / f).read_text(encoding="utf-8"))]; ag = dt.datetime.now(TZ); print(ag.strftime("%d/%m %H:%M"), "| mínimo", MINIMO, "por dia | picos:", " ".join(PICO))
    for c in ORDEM[:8]:
        U = sorted(_dias(c, I)); h = [q for q in U if q.date() == ag.date()]; a = [q for q in U if q.date() == ag.date() + dt.timedelta(days=1)]; f = lambda L: " ".join(q.strftime("%H:%M") for q in L) or "-"
        print(f"{c:11} hoje {len(h)} ({f([q for q in h if q <= ag])} | marcados {f([q for q in h if q > ag])}) falta {max(0, MINIMO - len(h))} | amanhã {len(a)} falta {max(0, MINIMO - len(a))}")
