#!/usr/bin/env python3
"""FISCAL do plugin EXPLICA (roda ANTES de gastar render e ANTES de postar). Uso:
  fiscal3d.py roteiro <slug>      -> religião/política/crime, tamanho (63–165 s), cidade falada cedo, plano de cenas
  fiscal3d.py capa <png>          -> capa não vazia, 1080x1920, tem texto e mapa (ocupação de pixels)
  fiscal3d.py video <mp4> [slug]  -> 1080x1920 ou 720x1280, 63–165 s, áudio, quadros pretos/congelados, folha de contato para OLHAR
Saída final: 'FISCAL: APROVADO' (exit 0) ou 'FISCAL: REPROVADO' (exit 2). Só POSTE com APROVADO do 'video' E depois de olhar a folha de contato."""
import sys, os, re, json, subprocess, unicodedata, tempfile, glob
def norm(s): return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')
# RELIGIÃO / CRENÇAS: proibido (única exceção: glorificar Jesus pelo evangelho). Política e crime também.
REL = r"igreja|igrejas|catedral|capela|padroeir[oa]|santuario|procissao|missa|culto|templo|mesquita|sinagoga|catolic[oa]s?|evangelic[oa]s?|protestante|umbanda|candomble|espirit[ao]s?|espiritismo|budis[mt][oa]?|islamic[oa]|muculman[oa]s?|religiao|religiosa?s?|religioes|crenca|crencas|deus|deuses|nossa senhora|bencao|benzedeira|bibli[ac]|oracao|oracoes|rezar|reza|pastor|padre|papa|romaria|peregrinacao|milagre|milagres|fe crista|cristao|cristaos|igreja matriz|matriz|orixa|orixas|reiki|astrologia|horoscopo"
POL = r"eleicao|eleicoes|partido|bolsonaro|lula|politico|politica|prefeito|vereador|governador|deputado|senador|voto|votos|assassinat[oa]|homicidio|trafico|faccao|estupro|crime|criminos[oa]|preso|presos|policia|tiroteio|chacina|corrupcao"
OKJ = r"jesus|evangelho"
def ffprobe(f, ent):
    return subprocess.check_output(['ffprobe','-v','error','-show_entries',ent,'-of','csv=p=0',f]).decode().strip()
def fail(m, errs): errs.append(m); print('  ✗', m)
def roteiro(slug):
    errs = []; sys.path.insert(0, f'topics'); 
    import importlib.util
    sp = importlib.util.spec_from_file_location('mk', f'topics/{slug}.markup.py'); mk = importlib.util.module_from_spec(sp); sp.loader.exec_module(mk)
    txt = ' '.join(re.sub(r'\[[^\]]*\]', '', t) for _, t in mk.M); n = len(txt.split()); est = n / 2.9
    print(f'palavras {n} ≈ {est:.0f} s')
    if est < 66: fail('roteiro curto (<63 s)', errs)
    if est > 160: fail('roteiro longo (>2 min 45 s)', errs)
    low = norm(txt)
    for rx, nome in ((REL, 'RELIGIÃO/CRENÇA (proibido; só vale glorificar Jesus pelo evangelho)'), (POL, 'POLÍTICA/CRIME (proibido)')):
        hits = sorted(set(re.findall(r'\b(?:' + rx + r')\b', low)))
        if hits: fail(f'{nome}: {hits} → reescreva o trecho SEM isso (pule igrejas/festas religiosas como atração)', errs)
    if re.search(r'\b(?:' + OKJ + r')\b', low): print('  ! menciona Jesus/evangelho: só vale como glorificação pelo evangelho, sem outra religião')
    for pat, nome in ((r'epis[oó]dio\s+\d+', 'número de episódio inventado'), (r'wikip[eé]dia', 'Wikipédia não é fonte'), (r'previs[aã]o do tempo', 'previsão do tempo datada')):
        if re.search(pat, txt, re.I): fail(nome, errs)
    pl = f'topics/{slug}.plano.md'
    if not os.path.exists(pl): fail('falta o plano (ETAPA 0)', errs)
    cj = f'topics/{slug}.cenas3d.json'
    if os.path.exists(cj):
        d = json.load(open(cj)); c = d.get('cover', {})
        for k in ('city', 'subject', 'lonlat', 'lens', 'cam'):
            if not c.get(k): fail(f'capa sem "{k}"', errs)
        if not d.get('ctas'): fail('sem CTAs', errs)
        # 3D ÚNICO POR VÍDEO (ordem do dono): cada cidade tem o PRÓPRIO 3D, nunca o de outra
        w = d.get('world', {}); props = w.get('props') or []
        if w.get('bridge') and 'florianopolis' not in norm((c.get('city') or '') + slug):
            fail('world.bridge=true é a ponte Hercílio Luz: SÓ Florianópolis; apague e modele os pontos da PRÓPRIA cidade', errs)
        if slug not in props: fail(f'world.props precisa conter o módulo próprio "{slug}" (novo3d/worlds/{slug}.js com os pontos turísticos DESTA cidade)', errs)
        wf = f'novo3d/worlds/{slug}.js'
        if not os.path.exists(wf): fail(f'falta {wf} (mundo 3D próprio da cidade, feito do zero)', errs)
        else:
            src = open(wf).read(); mine = {l.strip() for l in src.split('\n') if len(l.strip()) > 30}
            if len(src) < 4000: fail(f'{wf} pequeno demais ({len(src)} bytes): modele os lugares de verdade (mín. 4000 bytes)', errs)
            for o in glob.glob('novo3d/worlds/*.js'):
                if os.path.abspath(o) == os.path.abspath(wf): continue
                oth = {l.strip() for l in open(o).read().split('\n') if len(l.strip()) > 30}
                if mine and len(mine & oth) / len(mine) > 0.35: fail(f'{wf} copia {len(mine & oth) * 100 // len(mine)}% de {os.path.basename(o)}: cada cidade tem 3D original, refaça do zero', errs)
    return errs
def capa(png):
    errs = []; from PIL import Image; import numpy as np
    im = Image.open(png).convert('RGB')
    if im.size != (1080, 1920): fail(f'capa {im.size}, esperado 1080x1920', errs)
    a = np.asarray(im).astype(float).mean(2); cover = (a > 40).mean()
    print(f'ocupação de pixels claros {cover:.1%}')
    if cover < 0.06: fail('capa quase vazia', errs)
    if cover > 0.9: fail('capa estourada/lavada', errs)
    return errs
def video(mp4, slug=None):
    errs = []; from PIL import Image; import numpy as np
    w, h = ffprobe(mp4, 'stream=width,height').split('\n')[0].split(',')[:2]; dur = float(ffprobe(mp4, 'format=duration'))
    print(f'{w}x{h}  {dur:.1f} s')
    if (w, h) not in (('1080', '1920'), ('720', '1280')): fail('resolução fora de 1080x1920/720x1280 (mínimo 720p)', errs)
    if dur < 63: fail('menos de 63 s', errs)
    if dur > 165: fail('mais de 2 min 45 s', errs)
    if 'audio' not in subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', mp4], capture_output=True, text=True).stdout: fail('sem áudio', errs)
    r = subprocess.run(['ffmpeg', '-i', mp4, '-af', 'volumedetect', '-vn', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.search(r'mean_volume: (-?[\d.]+) dB', r); mx = re.search(r'max_volume: (-?[\d.]+) dB', r)
    if m: print(f'áudio médio {m.group(1)} dB, pico {mx.group(1) if mx else "?"} dB (medido, não ouvido)')
    if m and float(m.group(1)) < -32: fail('áudio muito baixo', errs)
    if mx and float(mx.group(1)) > 0.5: fail('áudio estourando', errs)
    tmp = tempfile.mkdtemp(); n = 24; step = max(dur / n, 1)
    subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', f'fps=1/{step:.3f},scale=270:480', os.path.join(tmp, 'q%03d.png')], check=True)
    fr = sorted(glob.glob(tmp + '/q*.png')); prev = None; frozen = 0; black = 0
    for f in fr:
        a = np.asarray(Image.open(f).convert('L')).astype(float)
        if a.mean() < 8: black += 1
        if prev is not None and np.abs(a - prev).mean() < 0.6: frozen += 1
        prev = a
    print(f'{len(fr)} quadros amostrados; pretos {black}; congelados {frozen}')
    if black > 1: fail(f'{black} quadros pretos', errs)
    if frozen > 2: fail(f'{frozen} quadros congelados', errs)
    cols, rows = 4, (len(fr) + 3) // 4; sheet = Image.new('RGB', (cols * 270, rows * 480))
    for i, f in enumerate(fr): sheet.paste(Image.open(f), ((i % cols) * 270, (i // cols) * 480))
    out = mp4.rsplit('.', 1)[0] + '.folha.jpg'; sheet.save(out, quality=82); print('FOLHA DE CONTATO (abra com Read e CONFIRA cores, logo, texto cortado, espaço vazio, câmera dentro de objeto):', out)
    return errs
if __name__ == '__main__':
    k = sys.argv[1]; errs = roteiro(sys.argv[2]) if k == 'roteiro' else capa(sys.argv[2]) if k == 'capa' else video(sys.argv[2], *(sys.argv[3:4]))
    if errs: print('FISCAL: REPROVADO —', len(errs), 'problema(s). Corrija e rode de novo; NÃO poste.'); sys.exit(2)
    if k == 'video': open(sys.argv[2].rsplit('.', 1)[0] + '.fiscal.ok', 'w').write('ok')
    print('FISCAL: APROVADO'); 
