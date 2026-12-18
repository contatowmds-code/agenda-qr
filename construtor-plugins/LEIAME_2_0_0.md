# Construtor 2.0.0 — o que mudou e como reenviar ao claude.ai

Plugins: `sc-`, `sp-`, `mt-`, `mg-`, `pr-`, `rs-`, `norte-`, `br-construtor.zip` + `construtor.zip` (base, perfil SC, igual ao `sc-construtor`) + `construtores_todos.zip` (os 8 perfis dentro de um zip). Gerador: `/home/user/estilo-construiu/build/` (`build_plugins.py`, `SKILL.tpl.md`, `motor2/`); VER = 2.0.0.

## O que mudou (1.6.0 para 2.0.0)
1. **Um vídeo = UMA CIDADE** do escopo do perfil (Norte só região Norte; BR o Brasil todo; SC, RS, MG, MT, PR, SP cada um o seu estado). Fim das 3 variações A/B/C por assunto. Foco: qualidades, pontos turísticos (maior fatia), comida e festas, curiosidades; fatos com 2 fontes (IBGE/prefeitura valem sozinhos).
2. **Motor trocado**: sai o motor 1.6.0; entra o motor `estilo-ref` (réplica das 3 referências: parábola, gancho forte, 3D denso em metros, bonecos 2D participativos, legendas de 1 a 3 palavras, SFX sincronizados, voz Lax). O `player.js` foi generalizado (sem código de tema embutido: estado de cena no `applyState` do `scene.js`, texto grande `big`, placar `numTo`), cor/nome/sigla/capa/mapa vêm do `PERFIL.json` de cada perfil, mapa 3D e capa estilo /mapa-sc no quadro 0 (somem em <1 s).
3. **PASSO 0 obrigatório: plano de ação** `plano_<cidade>.md` (roteiro com gancho dos 5 s, tabela de plano de cena no formato do modelo com beats de ~1 a 2 s cobrindo ≥63 s, fatos com fontes, checklist anti-repetição). `tools/novo_plano.py` cria o esqueleto com sorteio por semente (cidade+perfil); `tools/checar_plano.py` valida; só então `--registrar` libera o `make_video.sh` (arquivo `topics/<cidade>.plano_ok`). `tools/plano_para_script.py` converte o plano em `script.json` + um plano de câmera por beat.
4. **Regra nova: o NOME DA CIDADE é falado até 4,0 s.** `checar_plano.py` dá ERRO se o nome não estiver na narração dos beats que terminam até 4,0 s; depois da voz, `tools/confere_cidade.py` (chamado pelo `make_video.sh`) confere pelo Whisper que a palavra começa em ≤4,0 s e aborta se não.
5. **Dois CTAs**: um entre 8 e 15 s e o final "me segue e comenta o nome da próxima cidade que eu devo fazer". Nunca previsão do tempo nem datas (o checador barra "hoje", "amanhã", "dia 12 de…", dd/mm, etc.).
6. **Nada repete**: nenhum cenário/movimento/transição repetido entre beats, nem tipo igual ao do vizinho, nem igual a planos anteriores (hashes em `~/construtor/planos_feitos.json`; o sorteio já evita o que está no registro). Cidade nunca repetida.
7. Mínimo 63 s (alvo 64 a 75 s), 1080x1920, 30 fps; título ≤100 caracteres com ≤4 hashtags (uma = a do perfil); mínimo 6 vídeos/dia por perfil, cada um de cidade diferente; liberar disco após postar; despertar diário via `/SIGLA-construtor`.
8. **Preservado do 1.5/1.6**: regras de postagem (`postar.py direto`/`conferir`, nunca contornar travas, só dizer "publicado" com PUBLICADO E CONFERIDO), trava de perfil por sigla/@, siglas/cores/handles, autonomia total sem perguntas, aviso `ACORDAR`, limpeza de disco, **crítica independente antes de postar** (agente crítico, nota 0 a 10, corrigir até ≥8, máx. 3 rodadas), honestidade (áudio/render medidos, não ouvidos).

## Peso e o que NÃO vai no zip (baixar na primeira vez)
Cada zip ~6,7 MB (BR 7,3 MB). Fora do zip, para caber: `node_modules`, `out`, referências, `assets3d/tex1k` (gerado por `python3 tools/gerar_texturas.py`, ~10 s), 3 modelos Poly Haven CC0 (`python3 tools/baixar_modelos.py`), voz de referência `ref_inteira`, modelos do Qwen3-TTS/Whisper (baixam sozinhos). Primeira vez: `npm i three@0.187 playwright`, `pip install faster-whisper soundfile scipy numpy pillow qwen-tts`.

## Como reenviar ao claude.ai
1. Em claude.ai, Configurações → Personalizar/Plugins (ou Skills): remova a versão 1.6.0 do plugin do perfil, se existir.
2. Envie o `.zip` do perfil (ex.: `rs-construtor.zip`) em "Enviar plugin/skill". Para todos de uma vez, descompacte `construtores_todos.zip` e envie cada zip (o claude.ai não aceita zip de zips).
3. Abra uma conversa nova e rode `/rs-construtor` (ou `/sc-construtor`, etc.; `/construtor` é o base SC). O plano manda: a cidade é escolhida sozinha (ou passe uma do escopo).
4. Para o despertar diário, crie o agendamento chamando o comando `/SIGLA-construtor` (o próprio SKILL mantém um único aviso `ACORDAR <SIGLA>`).

## Testes feitos neste build
`unzip -t` OK nos 10 zips; frontmatter do SKILL válido (YAML) com nome/sigla/cor/hashtag de cada perfil e grep cruzado sem menção de outro perfil como seu; `checar_plano.py` testado com plano válido (aprovado, registra e é idempotente) e inválidos (curto <63 s, sem CTA, cenário/movimento/transição repetidos, nome da cidade depois de 4 s, cidade fora do escopo/perfil trocado, colisão de hash com plano anterior); `confere_cidade.py` OK em 0,3 s e erro em 4,6 s; `make_video.sh` recusa sem `plano_ok`; render de teste de 540x960 em RS/MT/NORTE (mapa, capa, bonecos, legenda, cor do perfil) com as texturas geradas e os modelos baixados. Exemplos de plano (estrutura sintética, NÃO usar fatos) em `motor/tools/exemplos/` de cada plugin.

## Limitações (honestas)
- **Não rodei um vídeo completo ponta a ponta** (voz Lax em CPU leva ~4 min por 10 s de fala e o render ~1 h): a voz e o `timing` reais não foram exercitados neste build; testei o plano, o conversor, a conferência da cidade (com timing simulado) e o render de quadros. Áudio e render são medidos, nunca ouvidos.
- `scene.js` de cada cidade é escrito pelo agente seguindo a tabela; `topics/_modelo.scene.js` mostra só a API. A qualidade visual dos 3D depende dessa escrita (a crítica 0 a 10 antes de postar é o freio).
- O `checar_plano.py` valida estrutura, tempo, repetição, escopo e fontes (presença/domínio); não consegue checar se o fato é verdadeiro.
- O sorteio de movimento/transição tem milhares de combinações, mas a variedade visual real depende de realizar cada uma na cena.
