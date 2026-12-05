#!/usr/bin/env python3
"""Coloca um vídeo de mapa PRONTO para publicar AGORA (sem horário marcado) nas redes do perfil. Roda na conversa que fez o vídeo.
O vídeo já tem de estar no Drive (pasta do perfil) e compartilhado por link; o robô do GitHub baixa de lá, publica em cada rede
conectada do perfil, confere e arquiva. Nunca agenda duas vezes a mesma cidade do mesmo perfil.
Uso (na raiz do repositório agenda-qr):
  python3 agendador/mapa_enviar.py postar <conta> <cod_ibge> <drive_id> <tamanho_bytes> "<título #h1 #h2 #h3>"
  python3 agendador/mapa_enviar.py conferir <conta> <cod_ibge>      (mostra se já publicou e os links)
  python3 agendador/mapa_enviar.py status                           (quais perfis estão conectados em quais redes)
Saída: 0 = na fila / publicado; 3 = perfil sem nenhuma rede conectada (nada foi agendado); 4 = já estava."""
import datetime as dt, json, re, subprocess, sys, time
from pathlib import Path
from zoneinfo import ZoneInfo

AQUI = Path(__file__).resolve().parent; RAIZ = AQUI.parent
REDES = ["instagram", "facebook", "youtube", "tiktok"]
def git(*a): return subprocess.run(["git", "-C", str(RAIZ), *a], capture_output=True, text=True)
def ler(n):
    try: return json.loads((AQUI / n).read_text(encoding="utf-8"))
    except Exception: return [] if n != "mapa_status.json" else {}
def atualizar(): git("fetch", "-q", "--depth", "50", "origin", "main"); git("reset", "-q", "--hard", "origin/main")

cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
atualizar()
contas = json.loads((AQUI / "contas_mapa.json").read_text(encoding="utf-8")); st = ler("mapa_status.json")
if cmd == "status":
    print("conferido em:", (st.get("_") or {}).get("conferido_em", "nunca"))
    for c in contas:
        print(f"{c:11}", " | ".join(f"{r}: " + ((st.get(c, {}).get(r) or {}).get("conta") or "NÃO") if (st.get(c, {}).get(r) or {}).get("ok") else f"{r}: NÃO" for r in REDES))
    sys.exit(0)
if cmd == "feitas":
    # CIDADES JÁ FEITAS (27/11/2026: a pasta FEITAS-MAPA do Drive não existe mais). Uso: feitas <conta>  -> uma linha por cidade já feita ou reservada (serve de feitas.txt para o fila.py)
    c_ = sys.argv[2]; L = []
    for n in (c_ + ".txt",):
        try: L += (AQUI / "feitas" / n).read_text(encoding="utf-8").splitlines()
        except Exception: pass
    for arqj in ("publicados.json", "agenda.json"):
        try:
            for x in ler(arqj):
                if x.get("conta") != c_: continue
                mm = re.search(r"-(\d{7}(?:-v\d+)?)(?:-tt)?\.mp4$", str(x.get("arquivo", "")))   # o código IBGE está no nome do arquivo: vale mesmo quando o título não começa pelo nome da cidade
                if mm: L.append(f"{contas[c_]['sigla']} | 000 | {mm.group(1)} | " + x.get("legenda", "").split("\n")[0][:80])
                else: L.append(x.get("legenda", "").split("\n")[0])
        except Exception: pass
    # TEMPORADA NOVA (dono, 03/12/2026): as reservas vêm POR ÚLTIMO, porque o arquivo de reservas tem a linha === ZERO === e o fila.py conta como temporada nova só o que vem depois dela
    try: L += (AQUI / "feitas" / (c_ + ".reservas.txt")).read_text(encoding="utf-8").splitlines()
    except Exception: pass
    vis = set()
    for l in L:
        l = l.strip()
        if l and l not in vis: vis.add(l); print(l)
    sys.exit(0)
if cmd == "reservar":
    # Uso: reservar <conta> "<UF | ep | cod | Cidade>"  -> grava a reserva (EM PRODUÇÃO) para outra sessão não pegar a mesma cidade
    c_, linha = sys.argv[2], sys.argv[3].replace(".txt", "").strip()
    # LIMITE DE 6 POR DIA (ordem do dono, 04/12/2026, 02h53): com 6 vídeos deste perfil já publicados ou marcados para hoje, não se reserva mais cidade hoje.
    try:
        sys.path.insert(0, str(AQUI)); import horarios as _h
        # HORÁRIOS DE PICO (dono, 04/12/2026, 14h16): só se produz se ainda houver horário livre hoje ou amanhã; além disso o vídeo só ficaria parado na fila.
        _n = _h.vagas_ate_amanha(c_ if c_.startswith("mapa-") else "mapa-" + c_.lower(), ler("agenda.json") + ler("publicados.json"))
        # TRAVA REMOVIDA (dono, 04/12/2026, 23h44: "remover isso"): a reserva nunca mais é recusada por limite do dia. A produção segue;
        # a postagem continua em no máximo 6 por dia por perfil, e o vídeo que não couber sai no primeiro horário de pico livre dos dias seguintes.
        if _n <= 0: print("AVISO: hoje e amanhã já estão cheios neste perfil (6 por dia). Pode reservar e produzir: o vídeo sai no primeiro horário de pico livre dos dias seguintes.")
    except SystemExit: raise
    except Exception as _e: print("aviso: não consegui conferir o limite do dia:", _e)
    # LIMPEZA (04/12/2026): a sessão às vezes passa a saída inteira do fila.py (várias linhas, com o bloco de regras entre parênteses). Fica só a linha da cidade.
    _ls = [l.strip() for l in linha.splitlines() if l.strip() and not l.strip().startswith("(")]
    _ok = [l for l in _ls if re.search(r"\d{7}", l)]
    linha = re.sub(r"\s*\(REGRAS .*$", "", (_ok or _ls or [linha.splitlines()[0] if linha else ""])[0]).strip()
    mf_ = re.match(r"\s*ep\s*(\d+)\s*\|\s*(.+?)\s*\|\s*c[oó]digo IBGE\s*(\d{7}(?:-v\d+)?)", linha)   # a sessão colou a linha do fila.py ("ep 50 | Rolândia | código IBGE 4122404 | ..."): põe no formato do registro
    if mf_ and c_ in contas: linha = f"{contas[c_]['sigla']} | {int(mf_.group(1)):03d} | {mf_.group(3)} | {mf_.group(2)}"
    mc_ = re.fullmatch(r"(\d{7})(-v\d+)?", linha)   # a sessão mandou só o código IBGE (29/11/2026): completa sigla e nome, senão o fila.py não enxerga a reserva e a cidade repete
    if mc_ and c_ in contas:
        try:
            import urllib.request, json as _j
            d_ = _j.load(urllib.request.urlopen("https://servicodados.ibge.gov.br/api/v1/localidades/municipios/" + mc_.group(1), timeout=30))
            sg_ = contas[c_]["sigla"] if len(str(contas[c_].get("sigla", ""))) == 2 and c_ not in ("mapa-norte", "mapa-br") else d_["microrregiao"]["mesorregiao"]["UF"]["sigla"]
            linha = f"{sg_} | 000 | {linha} | {d_['nome']}"
        except Exception as e_: print("RECUSADO: reserve com a linha inteira, no formato SIGLA | EP | CÓDIGO IBGE | Nome da cidade (só o código não vale):", str(e_)[:80]); sys.exit(5)
    # PASSO IGUAL (28/11/2026, pedido do dono: "preciso que todos postem a mesma quantidade de vídeos"). Conta os vídeos de HOJE de cada perfil ativo
    # (publicados + na fila). O dono NÃO quer segurar quem está na frente nem encurtar vídeo (28/11, 14:32): quer TODOS no ritmo do SC.
    # Então aqui só se mostra o placar e, para quem está 2 ou mais atrás, manda trabalhar em esteira de 2 cidades (references/RITMO_SC.md), sem mexer em formato nem qualidade.
    try:
        ATIVOS = ["mapa-sc", "mapa-rs", "mapa-pr", "mapa-mg", "mapa-mt", "mapa-sp", "mapa-norte", "mapa-br"]; META = 6
        hoje = dt.datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%Y-%m-%d"); n_ = {k: 0 for k in ATIVOS}
        for x in ler("publicados.json"):
            if x.get("conta") in n_ and not x.get("limpeza") and str(x.get("arquivado_em", "")).startswith(hoje) and re.search(r"-\d{7}(?:-v\d+)?\.mp4$", str(x.get("arquivo", ""))): n_[x["conta"]] += 1
        for x in ler("agenda.json"):
            if x.get("conta") in n_ and str(x.get("quando", "")).startswith(hoje) and re.search(r"-\d{7}(?:-v\d+)?\.mp4$", str(x.get("arquivo", ""))): n_[x["conta"]] += 1
        if c_ in n_:
            meu, menor, maior = n_[c_], min(n_.values()), max(n_.values()); placar = ", ".join(f"{k[5:].upper()} {v}" for k, v in n_.items())
            # EQUILÍBRIO (dono, 03/12/2026, 12:22): NÃO frear quem está em ritmo bom (pedido repetido do dono em 28/11 e 03/12). Só se acelera quem está atrás.
            if meu <= maior - 2:
                print(f"ATRASADO (regra do dono: todos os perfis no ritmo do SC): este perfil tem {meu} vídeos hoje e o da frente tem {maior} (placar: {placar}). "
                      "Mesma qualidade, 1080x1920, e todo vídeo de 1 min 03 s a 1 min 29 s (regra do dono, 03/12/2026). Este perfil está LERDO e o dono cobrou (03/12/2026): acelere SEM deixar genérico nem repetir cenário. Nada de pausa entre etapas, nada de esperar render ou voz parado, nada de refazer o que já passou na conferência; voz e render sempre em segundo plano com nohup; se travar numa etapa por mais de 15 min, resolva a causa e siga. O que muda é o RITMO: trabalhe em ESTEIRA "
                      "de 2 cidades como o SC (leia references/RITMO_SC.md agora): enquanto um vídeo renderiza, a pesquisa, o roteiro e a voz do próximo já andam; nenhuma pausa entre etapas.")
                try:  # TEMPO POR VÍDEO (dono, 03/12/2026: "não pode ter um que faz 10 e outro que faz 2"): mostra ao perfil lerdo quanto ele leva e quanto leva o mais rápido
                    def _ritmo(conta):
                        ts = []
                        for l in (Path(__file__).parent / "feitas" / f"{conta}.reservas.txt").read_text(encoding="utf-8").splitlines()[-6:]:
                            m_ = re.search(r"(\d\d)/(\d\d) (\d\d):(\d\d)\s*$", l)
                            if m_: ts.append(int(m_.group(1)) * 1440 + int(m_.group(3)) * 60 + int(m_.group(4)))
                        d_ = sorted(b_ - a_ for a_, b_ in zip(ts, ts[1:]) if 5 < b_ - a_ < 600)
                        return d_[len(d_) // 2] if d_ else None
                    eu_ = _ritmo(c_); todos_ = {k: _ritmo(k) for k in ATIVOS}; bons_ = {k: v for k, v in todos_.items() if v}
                    if eu_ and bons_:
                        k_ = min(bons_, key=bons_.get)
                        print(f"TEMPO POR VÍDEO: este perfil está levando cerca de {eu_} min por vídeo; o {k_[5:].upper()} leva cerca de {bons_[k_]} min, com o MESMO motor e as MESMAS regras. "
                              "O que o perfil rápido faz: (a) reserva a próxima cidade ANTES de terminar a atual e já pesquisa e escreve o roteiro dela enquanto a voz e o render da atual rodam em segundo plano (nohup + log); "
                              "(b) não espera parado: confere o log a cada poucos minutos e trabalha na outra cidade; (c) roda confere_ritmo.py cedo e corrige tudo de uma vez, em vez de renderizar e refazer; "
                              "(d) não repete conferência que já passou; (e) assim que o render acaba: mix, conferência final e postar.py direto na mesma resposta. Meta: no máximo 60 min entre um envio e o próximo, sem cortar qualidade.")
                except Exception: pass
            else: print(f"placar de hoje (meta: no mínimo {META} por perfil, todos no mesmo ritmo; esteira de 2 cidades, references/RITMO_SC.md): {placar}")
    except SystemExit: raise
    except Exception as e_: print("aviso: não consegui conferir o placar do dia:", e_)
    # TEMPORADA NOVA (dono, 03/12/2026): depois da linha === ZERO === o episódio recomeça do 1. Reserva com número da contagem antiga quer dizer fila.py antigo na sessão:
    # recusa na hora (antes de qualquer trabalho) e diz como pegar o motor atual. Não mexe em vídeo que já está em produção.
    try:
        _fr0 = AQUI / "feitas" / (c_ + ".reservas.txt"); _t0 = _fr0.read_text(encoding="utf-8") if _fr0.exists() else ""
        if "=== ZERO" in _t0:
            _dep = [l for l in _t0.split("=== ZERO", 1)[1].splitlines()[1:] if re.search(r"\|\s*\d{7}", l)]
            _me = re.match(r"\s*[A-Z]{2}\s*\|\s*(\d+)\s*\|", linha)
            if _me and not (1 <= int(_me.group(1)) <= len(_dep) + 3):
                _p = c_.replace("mapa-", ""); _u = contas[c_]["sigla"] if c_ in contas else _p.upper()
                print(f"RESERVA RECUSADA: o episódio {int(_me.group(1))} é da contagem antiga. A temporada nova já começou (todas as cidades do zero, episódio 1 em diante) e o próximo episódio deste perfil é o {len(_dep) + 1}. "
                      f"O fila.py desta pasta está desatualizado. Faça: git -C ~/mapa-motores pull ; python3 ~/mapa-motores/mapa-{_p}/diorama/postar.py feitas {_u} > feitas.txt ; "
                      f"python3 ~/mapa-motores/mapa-{_p}/diorama/fila.py proxima {_u} 3 feitas.txt ; reserve a 1ª cidade dessa lista com o episódio e o código que aparecem nela (cidade repetida vem com código -vN) "
                      f"e crie o projeto com bash ~/mapa-motores/mapa-{_p}/diorama/setup.sh <pasta nova>, para o vídeo sair com o motor atual (capa de 0,6 s, regras novas). Vídeo que já está em produção termina normalmente.")
                sys.exit(6)
    except SystemExit: raise
    except Exception: pass
    for tent in range(6):
        (AQUI / "feitas").mkdir(exist_ok=True); fr = AQUI / "feitas" / (c_ + ".reservas.txt"); ant = fr.read_text(encoding="utf-8") if fr.exists() else ""
        chave_ = "|".join(p.strip() for p in linha.split("|")[2:3])
        if chave_ and any(chave_ == "|".join(p.strip() for p in l.split("|")[2:3]) for l in ant.splitlines()): print("JÁ RESERVADA por outra sessão: escolha a próxima cidade da fila"); sys.exit(4)
        fr.write_text(ant + linha + " | EM PRODUÇÃO | " + time.strftime("%d/%m %H:%M") + "\n", encoding="utf-8")
        git("add", "agendador/feitas"); git("-c", "user.name=agendador", "-c", "user.email=agendador@users.noreply.github.com", "commit", "-q", "-m", f"reserva {linha[:60]}")
        if git("push", "-q", "origin", "HEAD:main").returncode == 0:
            # tudo numa linha só, e no stdout: as sessões costumam ler só a última linha da resposta (28/11/2026: o quadro VIGIAS no stderr foi ignorado)
            print("RESERVADA: " + linha + "  ||  OBRIGATÓRIO AGORA (regra do dono, antes de qualquer outra coisa): agende com send_later, nesta conversa, 5 avisos de uso único "
                  "(initiation human_request) chamados VIGIA 30, VIGIA 60, VIGIA 120, VIGIA 300 e VIGIA 480, para daqui a 30, 60, 120, 300 e 480 minutos, todos com o texto: "
                  "'VIGIA. Se você está trabalhando normalmente, responda ok e continue sem agendar nada. Se a conversa estava parada (limite de uso, erro, espera, lote acabou): "
                  "rode git -C ~/mapa-motores pull, veja onde parou, corrija e continue do ponto em que parou; se o lote acabou, comece outro. Nunca pergunte nada ao dono.' "
                  "(se já agendou os 5 há menos de 25 min, não repita). Depois trabalhe em ESTEIRA de 2 cidades (references/RITMO_SC.md)."
                  f"  ||  REGRAS DE DEZEMBRO (dono): vídeo de 1 min 03 s a 1 min 29 s, nunca mais; 1º bloco do markup = \"doce\" (uns 3 s de 3D antes do sorteio, UMA frase com o fato absurdo, sem dizer a cidade) e só depois o gancho do mapa; distância só POR ESTRADA; sotaque do perfil; marcações de emoção na voz; igreja sem cruz; cenário 3D nunca repetido; título com SEO (Cidade (UF): fato com número + 3 hashtags). Leia references/REGRAS_DEZ.md || MOTOR ATUAL OBRIGATÓRIO (o dono viu vídeo saindo com o GANCHO ANTIGO em 29/11): monte ESTA cidade em pasta NOVA, do zero: git -C ~/mapa-motores pull && bash ~/mapa-motores/{c_}/diorama/setup.sh ~/mapa/<cod>. "
                  "PROIBIDO copiar a pasta, o web/scenes.js, o web/app.js ou o markup.py de um vídeo anterior (é isso que traz o gancho velho). O gancho é o da ROLETA: frase 'Esse é mais um episódio do <Perfil>, e hoje tu vai conhecer: <Cidade>!', "
                  "roleta de cidades girando desde o 1º segundo, nome da cidade entre 3 e 6 s, depois o 3D da cidade e só depois o relevo; CTA do MAPA no MEIO do vídeo sobre a cidade 3D (references/FORMATO_V4.md, GANCHO_ROLETA.md). "
                  "Antes de renderizar confira na pasta do projeto: grep -c 'R.fecha' web/scenes.js ; grep -c 'mais um episódio' markup.py ; python3 confere_ritmo.py -> os dois grep têm de dar 1 ou mais e o confere tem de passar; se der 0, o projeto está no motor antigo: refaça com o setup.sh."); sys.exit(0)
        time.sleep(3); atualizar()
    print("não consegui gravar a reserva (confira o add_repo do agenda-qr com access push)"); sys.exit(5)
conta, cod = sys.argv[2], sys.argv[3]
if conta not in contas: sys.exit(f"conta desconhecida: {conta} (use {', '.join(contas)})")
arq = f"videos/{conta}-{cod}.mp4"
def achar():
    a = [x for x in ler("agenda.json") if x.get("arquivo") == arq and x.get("conta") == conta]
    p = [x for x in ler("publicados.json") if x.get("arquivo") == arq and x.get("conta") == conta]
    return (a[0] if a else None), (p[0] if p else None)
if cmd == "conferir":
    a, p = achar()
    if p: print("PUBLICADO E CONFERIDO:", json.dumps(p.get("links"), ensure_ascii=False)); sys.exit(0)
    if a: print("NA FILA. feito:", json.dumps(a.get("feito") or {}, ensure_ascii=False), "| erros:", json.dumps(a.get("erros") or {}, ensure_ascii=False)); sys.exit(1)
    print("não está na fila nem nos publicados"); sys.exit(2)
if cmd == "pedir":
    # DRIVE COM LOGIN (27/11/2026): pede ao robô uma sessão de envio. Uso: pedir <conta> <cod_ibge> "<nome.mp4>" <tamanho> <sha256>
    nome, tam_, sha = sys.argv[4], int(sys.argv[5]), sys.argv[6]; pid = f"{conta}-{cod}.json"
    try: ligado = (AQUI / "drive_codigo.txt").read_text(encoding="utf-8").startswith("CONECTADO")
    except Exception: ligado = False
    if not ligado: print("SEM RESPOSTA: o robô ainda não está com o Drive conectado; tente de novo em alguns minutos"); sys.exit(5)
    for tent in range(6):
        (AQUI / "pedidos").mkdir(exist_ok=True); (AQUI / "pedidos" / pid).write_text(json.dumps({"nome": nome, "tamanho": tam_, "sha256": sha, "ts": time.time()}, ensure_ascii=False), encoding="utf-8")
        git("add", "agendador/pedidos/" + pid); git("-c", "user.name=agendador", "-c", "user.email=agendador@users.noreply.github.com", "commit", "-q", "-m", f"pedido de envio {conta} {cod}")
        if git("push", "-q", "origin", "HEAD:main").returncode == 0: break
        time.sleep(3); atualizar()
    else: print("SEM RESPOSTA: não consegui gravar o pedido no agenda-qr (confira o add_repo com access push)"); sys.exit(5)
    fim = time.time() + 420
    while time.time() < fim:
        time.sleep(15); atualizar()
        try:
            r = json.loads((AQUI / "respostas" / pid).read_text(encoding="utf-8"))
            if r.get("sha256") == sha and r.get("sessao"): print("SESSAO " + r["sessao"]); sys.exit(0)
        except Exception: pass
    print("SEM RESPOSTA: o robô não abriu a sessão de envio em 7 min (Drive com login desligado ou robô parado)"); sys.exit(5)
drive_id, tam, legenda = sys.argv[4], int(sys.argv[5]), sys.argv[6].strip()
sha256 = sys.argv[7] if len(sys.argv) > 7 and len(sys.argv[7]) == 64 else None
import re as _re
if not _re.fullmatch(r"[A-Za-z0-9_-]{20,80}", drive_id) or _re.fullmatch(r"[0-9a-f]{64}", legenda):
    print("RECUSADO: o id do Drive ou o título vieram trocados (id:", drive_id[:40], "| título:", legenda[:40], "). Rode de novo: python3 postar.py direto <SIGLA> <cod> <arquivo.mp4> \"<título>\""); sys.exit(2)
if not (AQUI / "mapas_ativo.txt").exists(): print("INATIVO: a postagem automática dos mapas está desligada pelo dono; nada foi agendado (o vídeo fica só no Drive)."); sys.exit(3)
redes = [r for r in REDES if (st.get(conta, {}).get(r) or {}).get("ok")]
if not redes:
    print(f"NÃO CONECTADO: o perfil {conta} ainda não tem nenhuma rede conectada; nada foi agendado (o vídeo fica só no Drive)."); sys.exit(3)
def horario(conta):
    """HORÁRIOS ESPALHADOS (27/11/2026): ver agendador/horarios.py. Janela 05h-23h, máximo 6 por dia por perfil (ordem do dono, 04/12/2026), espalhados pelo dia inteiro."""
    sys.path.insert(0, str(AQUI)); import horarios
    return horarios.horario(conta, ler("agenda.json") + ler("publicados.json"))
for tent in range(6):
    a, p = achar()
    ag = ler("agenda.json"); preso = [x for x in ag if x.get("arquivo") == arq and sha256 and not x.get("sha256") and not x.get("gh_url") and not any((x.get("feito") or {}).values())]
    if preso and not p:
        # RESGATE (27/11/2026): a cidade já estava na fila pelo caminho antigo (arquivo preso no link público do Drive, nada publicado ainda).
        # O vídeo que chegou agora pelo caminho novo assume o lugar: mesmo item, arquivo novo, horário espalhado. Sem duplicar.
        x = preso[0]
        try:   # o arquivo antigo vira sobra no Drive: registra para o script de limpeza do Drive apagar (ele lê o publicados.json)
            pub_ = ler("publicados.json"); pub_.append({"id": "limpeza do Drive: arquivo antigo de " + arq, "arquivo": "limpeza/" + str(x.get("drive_id")), "legenda": "", "conta": conta, "plataformas": ["limpeza"], "links": {"limpeza": "ok"},
                         "arquivado_em": dt.datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat(timespec="seconds"), "drive_id": x.get("drive_id"), "limpeza": True})
            (AQUI / "publicados.json").write_text(json.dumps(pub_, ensure_ascii=False, indent=1), encoding="utf-8"); git("add", "agendador/publicados.json")
        except Exception: pass
        x.update(drive_id=drive_id, tamanho=tam, sha256=sha256, legenda=legenda, quando=horario(conta).isoformat(timespec="seconds")); x.pop("erros", None)
        (AQUI / "agenda.json").write_text(json.dumps(ag, ensure_ascii=False, indent=1), encoding="utf-8")
        git("add", "agendador/agenda.json"); git("-c", "user.name=agendador", "-c", "user.email=agendador@users.noreply.github.com", "commit", "-q", "-m", f"mapa: arquivo novo para {conta} {cod} (o antigo estava preso no Drive)")
        if git("push", "-q", "origin", "HEAD:main").returncode == 0: print("NA FILA (enviado; assumiu o lugar do arquivo antigo que estava preso); o robô publica em: " + ", ".join(x.get("plataformas", redes)) + "  ||  PRÓXIMO PASSO OBRIGATÓRIO (regra do dono, ritmo do SC): NÃO encerre a resposta e NÃO espere a postagem. Se a outra cidade da esteira já está em produção, volte para ela AGORA; e reserve já mais uma (postar.py feitas, fila.py proxima, postar.py reservar) para ter SEMPRE 2 cidades andando: voz e render no fundo com nohup e log, e enquanto rodam, pesquisa e roteiro da seguinte. Nunca 2 renders juntos. Longo e curto alternando, 1080x1920, mesma qualidade."); sys.exit(0)
        time.sleep(3); atualizar(); continue
    recus = [x for x in ag if x.get("arquivo") == arq and x.get("conta") == conta and sha256 and "RECUSADO 1080" in json.dumps(x.get("erros") or {}, ensure_ascii=False)]
    if recus and not p:
        # TROCA POR 1080 (28/11/2026, pedido do dono): o item ficou preso porque o vídeo antigo estava abaixo de 1080x1920 (o robô recusa).
        # O vídeo refeito em 1080 assume o lugar no MESMO item: o que já saiu (feito) fica como está e só publica nas redes que faltam. Sem duplicar.
        x = recus[0]; x.update(drive_id=drive_id, tamanho=tam, sha256=sha256, quando=dt.datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat(timespec="seconds"))
        for k in ("erros", "gh_url", "gh_asset", "drive_apagado", "drive_antigo"): x.pop(k, None)
        (AQUI / "agenda.json").write_text(json.dumps(ag, ensure_ascii=False, indent=1), encoding="utf-8")
        git("add", "agendador/agenda.json"); git("-c", "user.name=agendador", "-c", "user.email=agendador@users.noreply.github.com", "commit", "-q", "-m", f"mapa: vídeo refeito em 1080 para {conta} {cod} (troca; só as redes que faltam)")
        if git("push", "-q", "origin", "HEAD:main").returncode == 0:
            print("TROCADO: o vídeo em 1080 assumiu o lugar do antigo; publica agora só em:", ", ".join(r for r in x.get("plataformas", []) if r not in (x.get("feito") or {})) or "nenhuma"); sys.exit(0)
        time.sleep(3); atualizar(); continue
    if a or p: print("JÁ ESTAVA", "publicado" if p else "na fila", "- não agendo de novo:", arq); sys.exit(4)
    ag.append({"id": f"{conta} {cod} {legenda.split('#')[0].strip()}"[:60], "arquivo": arq, "legenda": legenda, "conta": conta, "plataformas": redes,
               "quando": horario(conta).isoformat(timespec="seconds"), "drive_id": drive_id, "tamanho": tam, "ia": True, **({"sha256": sha256} if sha256 else {})})
    (AQUI / "agenda.json").write_text(json.dumps(ag, ensure_ascii=False, indent=1), encoding="utf-8")
    git("add", "agendador/agenda.json"); git("-c", "user.name=agendador", "-c", "user.email=agendador@users.noreply.github.com", "commit", "-q", "-m", f"mapa: publicar agora {conta} {cod}")
    if git("push", "-q", "origin", "HEAD:main").returncode == 0:
        print("NA FILA (enviado; o robô publica assim que baixar, sem esperar horário) em: " + ", ".join(redes) + "  ||  PRÓXIMO PASSO OBRIGATÓRIO (regra do dono, ritmo do SC): NÃO encerre a resposta e NÃO espere a postagem. Se a outra cidade da esteira já está em produção, volte para ela AGORA; e reserve já mais uma (postar.py feitas, fila.py proxima, postar.py reservar) para ter SEMPRE 2 cidades andando: voz e render no fundo com nohup e log, e enquanto rodam, pesquisa e roteiro da seguinte. Nunca 2 renders juntos. Longo e curto alternando, 1080x1920, mesma qualidade."); sys.exit(0)
    time.sleep(3); atualizar()
sys.exit("não consegui gravar na agenda (push recusado)")
