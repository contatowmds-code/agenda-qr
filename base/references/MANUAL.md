# Manual do motor EXPLICA (estrutura nova, única)

Pipeline: `topics/<slug>.markup.py` (roteiro) + `topics/<slug>.plano.md` (ETAPA 0) → `CIDADE="<Cidade>" ./novo_video3d.sh <slug> <semente>` (voz Lax → alinhamento → confere duração e nome da cidade; PARA pedindo `topics/<slug>.cenas3d.json`) → escreva o `cenas3d.json` (+ `novo3d/worlds/<slug>.js` com o mundo do assunto) → rode de novo o `novo_video3d.sh` → `out/<slug>.mp4`.

## Roteiro (`markup.py`)
`M = [("id_do_bloco", "[emoção] texto"), ...]`. Emoções (só voz): surpreso, curioso, calmo, tenso, animado, serio, orgulhoso, misterioso, feliz, triste. Número: `390.371{trezentos e noventa mil}` (aparece o número, a voz diz o extenso). Sigla nunca crua na voz (IBGE → "i bê gê é"; `voz/pron.py` ajuda). `_` junta palavras. Pontuação de fala (vírgula onde respira, "!" nas surpresas). **Total ≥ ~190 palavras (64 s)**; um fato novo por bloco; CTA de curtir/seguir/comentar no meio e no fim.

## Cidade do slot
`python3 tools/escolher_cidade.py <SIGLA> <slot 1-6> [feitas.txt]` (porte alterna grande/pequena/média, fonte IBGE).

## Fiscal (portões, obrigatórios)
1. `python3 tools/fiscal3d.py roteiro <slug>` antes da voz.
2. Stills: `W=540 H=960 node novo3d/render.mjs stills story/<slug>.tl.json /tmp/x <tempos>` e OLHE as imagens (capa, planos-chave).
3. `python3 tools/fiscal3d.py capa <png>` e `python3 tools/fiscal3d.py video out/<slug>.mp4` (1080x1920 ou 720x1280, 63–165 s, áudio, quadros pretos/congelados, folha de contato). Só `FISCAL: APROVADO` posta.

## Mundo e câmera
Veja `novo3d/exemplos/_estrutura.cenas3d.json` (só a estrutura do json; o 3D de cada cidade é original) e a seção 3D do SKILL. Capa, CTAs e legenda palavra por palavra são do motor.
