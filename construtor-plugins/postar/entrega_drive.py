#!/usr/bin/env python3
"""entrega_drive.py — manda o MP4 final para a pasta do perfil no Google Drive, PELA NUVEM (não depende do PC do dono).
O nome do arquivo no Drive é o TÍTULO DA POSTAGEM com as 3 hashtags. Passo a passo completo: references/ENTREGA_DRIVE.md.

  python3 entrega_drive.py pedido "<Título #h1 #h2 #h3>" <SC|PR|MG|RS|MT>
      -> imprime o nome e o conteúdo do pedido-<id>.txt que o agente cria na pasta FILA-MAPA com o conector do Google Drive
  python3 entrega_drive.py enviar <video.mp4> "<URL da sessão que veio no resposta-<id>.txt>"
      -> envia o vídeo em blocos de 8 MB (retoma se cair) e imprime o id do arquivo criado no Drive
"""
import sys, os, re, json, subprocess, time, uuid
FILA = '1vE2Ke2yNYy-bHkxYnh_OSI6-IUc4_vzO'
PASTAS = {'BR': '1TNvptVpZI2NKRtN0JGA-wjbET5PTZk2W', 'NO': '15cyPP5rQf5HI_3rEPDORPM0SflRbY_tq', 'RJ': '1mdknOomM-pJ16cs01UgfMehw-w03s8z3', 'SP': '1Q0J9fxtP4pUA2nhTHjbHPGJlgtxEGpzt', 'AC': '15cyPP5rQf5HI_3rEPDORPM0SflRbY_tq', 'SC': '1V2zi0iwcY3bfQEWMKj8RDfHrjIRdxsb7', 'PR': '1hoSqvMAe8e1IaZQM7x1Uby22oBqm40uY', 'MG': '1fnnHolaweuCLgH6UtJlVXoCn0Al4khL4', 'RS': '1Jvr3d52cfnq39SOH4srpSBlYSgV6rynz', 'MT': '1q1PeO0xhjObDVcIvXmc4YqcEedqJfVqI'}
CH = 8 * 1024 * 1024
def nome_arquivo(titulo):
    t = re.sub(r'\.mp4$', '', titulo.strip(), flags=re.I).replace('/', '-').replace('\\', '-'); t = re.sub(r'\s+', ' ', t).strip(' .'); return t + '.mp4'
def curl(args, data=None):
    p = subprocess.run(['curl', '-sS', '-m', '900', '-D', '-', '-o', '/dev/null' if data is None else '.resp_drive'] + args, capture_output=True, text=True); return p.stdout, p.stderr
def status(sess, size):
    # pergunta ao Drive quanto já chegou (serve para retomar)
    out, err = curl(['-X', 'PUT', '-H', 'Content-Length: 0', '-H', 'Content-Range: bytes */%d' % size, sess], data=1)
    code = (re.findall(r'HTTP/\S+ (\d+)', out) or ['0'])[-1]; m = re.search(r'(?im)^range: bytes=0-(\d+)', out)
    return code, (int(m.group(1)) + 1 if m else 0)
def enviar(path, sess):
    sess = sess.replace('\\_', '_').replace('\\&', '&').replace('\\=', '=').strip()
    size = os.path.getsize(path); code, pos = status(sess, size)
    if code in ('200', '201'): print('JA_ENVIADO: ' + open('.resp_drive').read()[:300]); return 0
    falhas = 0
    with open(path, 'rb') as f:
        while pos < size:
            f.seek(pos); data = f.read(CH); end = pos + len(data) - 1; open('.bloco_drive', 'wb').write(data)
            out, err = curl(['-X', 'PUT', '-H', 'Content-Type: video/mp4', '-H', 'Content-Range: bytes %d-%d/%d' % (pos, end, size), '--data-binary', '@.bloco_drive', sess], data=1)
            code = (re.findall(r'HTTP/\S+ (\d+)', out) or ['0'])[-1]; print('bloco %d de %d: HTTP %s' % (pos // CH + 1, (size + CH - 1) // CH, code), flush=True)
            if code in ('200', '201'):
                body = open('.resp_drive').read(); os.remove('.bloco_drive'); print('ENVIADO: ' + body[:400] + '\nConfira no Drive (tamanho = %d bytes e pasta certa) antes de dizer que subiu.' % size); return 0
            if code == '308': pos = end + 1; falhas = 0; continue
            falhas += 1
            if falhas > 4: print('ERRO: o Drive recusou o bloco (HTTP %s). %s\nO vídeo NÃO subiu. Peça uma sessão nova (pedido novo) e tente de novo.' % (code, (err or '')[-200:])); return 1
            time.sleep(5 * falhas); c2, p2 = status(sess, size); pos = p2 if c2 == '308' else pos
    return 1
def _confere_1080(p):
    """REGRA DO DONO (25/11/2026): vídeo final SEMPRE 1080x1920. Qualquer outro tamanho NÃO sobe e NÃO é postado."""
    import subprocess as _sp
    try: o = _sp.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.strip().split('\n')[0]
    except Exception as e: o = 'ffprobe falhou: %s' % e
    if o.replace(' ', '').strip(',') != '1080,1920':   # o ffprobe às vezes devolve '1080,1920,' (vírgula no fim)
        print('RECUSADO: o vídeo está em "%s" e a regra do dono é 1080x1920, sem exceção. Renderize de novo SEM a variável ESC (node render.mjs <pasta> A B) e gere o MP4 sem "scale"; não redimensione um vídeo menor para parecer 1080.' % o); sys.exit(2)
if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == 'pedido':
        uf = a[2].upper()
        if uf not in PASTAS:  # perfil novo: aceita o link ou o id da pasta do Drive (a pasta tem de estar DENTRO de PERFIS)
            import re as _re
            m = _re.search(r'folders/([A-Za-z0-9_-]{20,})', a[2]) or _re.fullmatch(r'([A-Za-z0-9_-]{20,})', a[2].strip())
            if not m: print('perfil desconhecido: ' + uf + ' (passe a sigla SC/PR/MG/RS/MT/AC/SP/RJ/NO/BR ou o link/id da pasta do perfil, que tem de estar dentro de PERFIS)'); sys.exit(1)
            PASTAS[uf] = m.group(1)
        i = time.strftime('%m%d%H%M') + '-' + uuid.uuid4().hex[:6]
        print(json.dumps({'fila': FILA, 'arquivo_pedido': 'pedido-%s.txt' % i, 'arquivo_resposta': 'resposta-%s.txt' % i, 'conteudo': json.dumps({'nome': nome_arquivo(a[1]), 'pasta': PASTAS[uf], 'mime': 'video/mp4'}, ensure_ascii=False), 'pasta_destino': PASTAS[uf]}, ensure_ascii=False, indent=1))
    elif len(a) == 3 and a[0] == 'enviar':
        if not os.path.isfile(a[1]): print('vídeo não encontrado: ' + a[1]); sys.exit(1)
        _confere_1080(a[1])
        sys.exit(enviar(a[1], a[2]))
    else: print(__doc__); sys.exit(1)
