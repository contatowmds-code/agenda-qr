#!/bin/bash
# 3D NOVO (substitui o 3D antigo). Ordem fixa: ROTEIRO -> NARRAÇÃO -> só então o 3D.
# uso: ./novo_video3d.sh <slug> [semente_musica]
# precisa de: topics/<slug>.plano.md (ETAPA 0), topics/<slug>.markup.py (roteiro), topics/<slug>.cenas3d.json (mundo + planos de câmera, feito DEPOIS da voz; veja novo3d/tl3d.py) e, se houver mundo próprio, novo3d/worlds/<slug>.js
set -e; cd "$(dirname "$0")"; S="$1"; SEED="${2:-$RANDOM}"; V=voice/$S
[ -f topics/$S.plano.md ] || { echo "ERRO: faltou o PLANO DE AÇÃO topics/$S.plano.md"; exit 2; }
python3 tools/confere_plano.py topics/$S.plano.md || exit 2
[ -f topics/$S.markup.py ] || { echo "ERRO: faltou o roteiro topics/$S.markup.py"; exit 2; }
mkdir -p $V out story; cp topics/$S.markup.py $V/markup.py; grep -q 'def parse' $V/markup.py || cat voz/markup_parse.py >> $V/markup.py; cp voz/script_tpl.py $V/script.py; cp voz/pron.py $V/pron.py
python3 - <<P
import re,sys; sys.path.insert(0,'$V')
from markup import M
w=sum(len(re.sub(r'\[[^\]]*\]','',t).split()) for _,t in M); print('palavras',w,'estimativa',round(w/2.9),'s')
if w/2.9 < 66: print('ERRO: roteiro curto: precisa de ~190+ palavras para passar de 63 s'); sys.exit(2)
if w/2.9 > 160: print('ERRO: roteiro longo: no máximo ~460 palavras (2 min 45 s)'); sys.exit(2)
P
if [ ! -f $V/audio/words.json ]; then
 (cd $V; for i in $(seq 1 30); do MAXMIN=20 python3 ../../voz/tts.py >> tts.log 2>&1; c=$?; [ $c -eq 0 ] && break; [ $c -ne 3 ] && { tail -5 tts.log; exit $c; }; done; python3 ../../voz/align.py >> align.log 2>&1)
fi
python3 tools/confere_duracao.py $V/audio/words.json
CIDADE="${CIDADE:-}"; [ -n "$CIDADE" ] && { python3 tools/confere_cidade.py $V/audio/words.json "$CIDADE" || { echo "ERRO: nome da cidade tem de ser falado até 4 s"; exit 2; }; }
# 3D só agora: a narração já existe e manda no tempo de cada plano
[ -f topics/$S.cenas3d.json ] || { echo "PARE: a voz está pronta ($V/audio/words.json). Agora escreva topics/$S.cenas3d.json (mundo + planos de câmera casados com a narração; exemplo em novo3d/exemplos/) e rode de novo."; exit 3; }
python3 novo3d/tl3d.py $S
python3 novo3d/mix3d.py $S $SEED
node novo3d/render.mjs video story/$S.tl.json out/$S.silent.mp4
ffmpeg -y -i out/$S.silent.mp4 -i out/$S.audio.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest out/$S.mp4
python3 tools/confere_duracao.py out/$S.mp4; ffprobe -v error -select_streams v -show_entries stream=width,height -of csv=p=0 out/$S.mp4
rm -rf out/${S}.silent_frames out/$S.silent.mp4
