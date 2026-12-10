# Contexto de Handoff: Vinheta Oficial do Canal Mais Leads, Por Favor (MLPF)

> **Última atualização:** 01/12/2026 (manhã, PC do trabalho)
> **Status geral:** Visual **100% aprovado**. Novo áudio de coro celestial adicionado (`assets/floraphonic-heavenly-choir-transition-1-reverb-189875.mp3`) e projeto iniciado no **CapCut** (lembrar de consultar o CapCut em casa).
> **Pasta do projeto:** `Identidade Visual/Vinheta-Canal-MLPF/`

---

## 1. Visão Geral e Diretrizes Aprovadas pelo Pedro

### Identidade Visual (já validada e aprovada)
- **Referências oficiais:** `Identidade Visual/MANUAL_DA_MARCA_MLPF.md`, `Identidade Visual/OFICIAL/MLPF Oficial.png` (mão 2D estilo sticker fazendo "Eu Te Amo" em Libras com polegar aberto; nunca gesto chifrado) e `Identidade Visual/MLPF OFICIAL.png` (monograma).
- **Paleta aplicada:** Degradê radial suave do Verde Musgo (`#588048`) no centro para Verde Tático Escuro (`#2D3E2C`) nas bordas (NÃO é chroma key). Destaques sutis em Verde Limão (`#E4FD97`) e tipografia em Branco Puro (`#FFFFFF`).
- **Fonte oficial:** Montserrat (`Montserrat-Black.ttf` e `Montserrat-ExtraBold.ttf` já salvas em `assets/fonts/`).
- **Formato e duração:** `1920x1080` (16:9), `60 fps`, duração exata de **4,5 segundos** (270 frames).
- **Animação da mão (centro da tela):**
  1. Entra em **punho cerrado** (`assets/punho_fechado_clean.png`, criado fiel ao estilo sticker da logo oficial e alinhado pela base da palma).
  2. Faz leve antecipação/compressão (`0.38s - 0.56s`).
  3. Dispara no **bounce para frente** abrindo os dedos (troca seca 100% opaca: punho -> `assets/mao_abrindo_clean.png` -> `MLPF Oficial.png`), com anel sutil e risquinhos em Verde Limão no pico (`0.70s - 1.22s`).
  4. Recua em curva spring amortecida assentando no centro e mantém micro-flutuação viva + micro-pulso no encaixe do `MLPF` (`3.08s`).
- **Animação do texto (embaixo da mão):**
  1. `MAIS LEADS, POR FAVOR` entra em `0.85s - 1.30s`.
  2. Fica legível durante a parte celestial do jingle (`1.30s - 2.80s`).
  3. Em `2.80s - 3.32s` (sincronizado com a quebra do jingle), as letras intermediárias somem enquanto **`M`**, **`L`**, **`P`**, **`F`** deslizam para o centro formando **`MLPF`** com barra de destaque em Verde Limão embaixo.
- **Storyboard aprovado:** `storyboard/STORYBOARD_COMPLETO.png`.

---

## 2. Direção do Jingle e Histórico de Iterações (para não repetir erros!)

### A ideia central do Pedro
Um jingle de **4,5 segundos** com **quebra total de tom**:
1. **Parte 1 (`0.0s` a `2.7s`) — Clima Celestial / Divino:** Acorde aberto e luminoso ("céus se abrindo", positivo, ZERO clima de suspense/Halloween) com o vocal cantando `"Maaaaais Leeeeads..."` de forma angelical, arrastada e bem musicalizada (o vocal precisa aparecer, mas soando como música/coral celestial, sem parecer gravação crua de voz).
2. **Virada (`2.7s` a `2.8s`) — Quebra Seca de Tom:** Toda a sinfonia e o reverb de catedral cortam de uma vez para criar o contraste cômico.
3. **Parte 2 (`2.8s` a `4.5s`) — Brincalhão / Dinâmico:** Entra seco um som engraçadinho com batidinhas pop/saltitantes (`pá-pá-pá-PÁ!`) acompanhando o vocal `"por favor!"` bem rapidinho e ligeiro, fechando limpo no encaixe do `MLPF`.

### Referência vocal gravada pelo Pedro
- **Arquivo versionado no Git:** `assets/vocal_original_ref.ogg` (8 KB, 3.29s).
- **Análise musical já feita:**
  - `"Maiiis"` (`0.15s - 0.55s`): **A4** (~446 Hz)
  - `"Leee-"` (`0.60s - 1.32s`): **C5** (~523 Hz)
  - `"-eads..."` (`1.40s - 2.38s`): **A4** (~444 Hz)
  - **Tom natural do vocal:** **Fá Maior (`Fmaj9`)**! A4 é a 3ª maior e C5 é a 5ª justa. Afinando `-0.18 semitons` crava perfeitamente em A4 = 440 Hz.
  - `"por favor!"` (`2.48s - 3.01s`): sílabas em `+0.03s` ("por"), `+0.13s` ("fa"), `+0.23s` ("vor").

### O que aconteceu em cada versão (lições aprendidas)
- **V1 (`gerar_jingle.py`):**
  - *Erro:* A Parte 1 tinha glissando contínuo + vibrato em sawtooth -> soou **Halloween/Theremin** (NUNCA fazer glissando no pad/coro).
  - *Acerto muito elogiado:* A **Parte 2** (`synth_playful_pop`, notas saltitantes com pitch-up fofo e corte seco após o coro) teve a quebra exata que o Pedro queria.
- **V2 / V3 (`gerar_jingle_v2.py` / `gerar_jingle_v3.py`):**
  - *Acerto:* Eliminou 100% o Halloween usando pad estável em **Fá Maior 9** + harpa pentatônica maior.
  - *Erros:* (1) O pad sustentou até 4.3s, virando uma "sinfonia contínua" sem quebra de tom; (2) O vocal foi filtrado em `1700 Hz` com `filtfilt` + 66% reverb, sumindo completamente na mix.
- **V4 (`gerar_jingle_v4.py`):**
  - *Acerto:* Juntou a abertura celestial da V3 + corte limpo em `2.7s` + batidinhas `pá-pá-pá-PÁ!` estilo V1 em Fá Maior (`F5 -> G5 -> A5 -> F6`).
  - *Erro:* O vocal ainda estava escondido demais atrás do reverb/filtro.
- **V5 (`gerar_jingle_v5.py`) — ESTADO ATUAL ("quase lá!"):**
  - Trouxe o vocal real do Pedro para a frente com EQ vocal limpo (até `4.4 kHz` na Parte 1 e `5.2 kHz` na Parte 2), abraçado por harmonias corais (`+5st` e `+12st`) + reverb na Parte 1, corte limpo em `2.70s - 2.79s`, e `"por favor!"` colado nas 4 batidinhas estilo V1 na Parte 2.
  - **Feedback do Pedro após ouvir a V5:** *"quase la, amanha a gnt continuar!"*

---

## 3. Próximos Passos para Amanhã (no Trabalho)

1. **Perguntar ao Pedro o ajuste fino exato na V5** (exemplos prováveis: equilíbrio de volume entre voz e música, deixar o vocal ainda mais musicalizado/cantado vs. natural, testar timbre ou ritmo das batidinhas da Parte 2, ou testar áudio gerado externamente via Suno/Udio usando o `prompt_jingle_ia.md`).
2. **Iterar rápido no `gerar_jingle_v5.py`** (ou criar `v6`) e sempre **auditar o `.wav` gerado com `read_file`** antes de mostrar ao usuário.
3. **Quando o jingle for aprovado:**
   - Renderizar o vídeo final oficial definitivo (ex: `Vinheta_MLPF_OFICIAL_16x9.mp4`) e conferir sincronia exata com a animação em `render_vinheta.py`.
   - Perguntar se deseja também a versão vertical `9:16` (Shorts/Reels).
   - Limpar arquivos/scripts de versões intermediárias (deixando a pasta limpa com o pacote oficial) e marcar a tarefa como `[x]` em `TAREFAS.md`.

---

## 4. Como Rodar Tudo do Zero no PC do Trabalho

Os arquivos `.mp4` e `.wav` ficam fora do GitHub por causa do `.gitignore`. Porém **todos os scripts, fontes, sprites recortados e o áudio original `.ogg` estão versionados!**

### Pré-requisitos (já usados em casa)
- Python 3 com `Pillow`, `numpy`, `scipy`
- `ffmpeg` no PATH (com suporte a `librubberband`)

### Comandos para reconstruir localmente em ~1 minuto
```powershell
# 1. Gerar o jingle V5 (converte automaticamente assets/vocal_original_ref.ogg -> .wav se não existir)
python "Identidade Visual\Vinheta-Canal-MLPF\gerar_jingle_v5.py"

# 2. Renderizar os 270 frames (4.5s @ 60fps) + Storyboard + MP4 final com áudio
python "Identidade Visual\Vinheta-Canal-MLPF\render_vinheta.py"
```

### Mapa de Arquivos Versionados em `Identidade Visual/Vinheta-Canal-MLPF/`
- `CONTEXTO_VINHETA_MLPF.md` — Este documento de continuidade.
- `render_vinheta.py` — Renderizador 1080p 60fps (4,5s) + gerador do storyboard.
- `gerar_jingle_v5.py` — Gerador atual do jingle (versão "quase lá", com auto-conversão do `.ogg`).
- `gerar_jingle.py`, `gerar_jingle_v2.py`, `gerar_jingle_v3.py`, `gerar_jingle_v4.py` — Histórico de referência sonora.
- `prompt_jingle_ia.md` — Prompts prontos (Suno/Udio/campo único) caso o Pedro queira testar IA musical externa.
- `assets/vocal_original_ref.ogg` — Áudio original enviado pelo Pedro (base de pitch e voz).
- `assets/punho_fechado_clean.png` e `assets/mao_abrindo_clean.png` — Sprites recortados da animação da mão.
- `assets/fonts/Montserrat-*.ttf` — Fontes oficiais da marca.
- `storyboard/STORYBOARD_COMPLETO.png` + 6 frames individuais.


---

## 5. Registro Consolidado dos Chats do Trabalho (10/12/2026)

### Chat: `Vinheta e Logo Sonora` (01/12/2026 | ID: `50da89f6-e518-4c8e-9486-a2a1768e9baf` | 5 turnos)
**Principais pedidos e decisões do usuário:**
- (2026-12-01) ONTEM EU TAVA FAZENDO A VINHETA DO CANAL E PAREI NA PARTE DO JINGLE, CONSULTA A PASTA LOCAL PARA PUXAR O CONTEXTO!
- (2026-12-01) TEM NA PASTA TODOS OS JINGLES QUE VOCE FEZ?
- (2026-12-01) CONSEGUE FAZER OS AUDIOS ENTAO?
- (2026-12-01) CONSEGUE FAZER OS AUDIOS ENTAO?
- (2026-12-01) nao tem o render da vinheta nao?

**Última resposta consolidada do agente:**
Agora tem! Acabou de sair do forno:

* [Vinheta_MLPF_4.5s_V2_Celestial.mp4](file:///C:/Users/Jcluz/Antigravity/ss-Mais-Leads-Por-Favor/Identidade%20Visual/Vinheta-Canal-MLPF/Vinheta_MLPF_4.5s_V2_Celestial.mp4)

*(Não repara no `V2_Celestial` do nome do arquivo, que era só o nome fixo no script: ele já foi montado com a animação aprovada + o **jingle V5**.)*

E o melhor: como os 270 frames já ficaram gerados aí na máquina, qualquer ajuste que a gente fizer no áudio agora vira um `.mp4` novo em 2 segundos, sem precisar renderizar a imagem toda de novo. Assiste aí e me fala o que achou!
### Chat: `Montar Vinheta Para Casa` (30/11/2026 | ID: `a922c3c3-38f1-458b-80d9-bcb5d62b6d9a` | 2 turnos)
**Principais pedidos e decisões do usuário:**
- (2026-11-30) cara, tem uma tarefa pra voce anotar ai, pra eu fazer em casa! Eu tenho que montar a vinheta. Animação da mãozinha, depois o nome entrando em cena e uma trilha sonora!
- (2026-11-30) deixa no esquema ai pra quando eu puxar os arquivos em casa ele me lembrar de fazer isso!

**Última resposta consolidada do agente:**
Tudo no esquema e já subido pro GitHub!

Fiz duas coisas no projeto **Mais Leads Por Favor**:
1. Criei a regra [lembrete-tarefas-casa.md](file:///C:/Users/Jcluz/Antigravity/ss-Mais-Leads-Por-Favor/.agents/rules/lembrete-tarefas-casa.md) para eu checar automaticamente o [TAREFAS.md](file:///C:/Users/Jcluz/Antigravity/ss-Mais-Leads-Por-Favor/TAREFAS.md) sempre que você puxar os arquivos ou abrir uma conversa nova lá em casa, te lembrando na hora do que está pendente.
2. Fiz o commit e o push desses dois arquivos para a `main` (`fcd7d60`).

Assim que você der `git pull` em casa e me chamar no projeto, eu já te dou o toque da vinheta! (Ah, deixei a pasta `Producao-de-Conteudo/Roteiros Youtube/02_network_bni/` de fora do commit para não subir nada que você não pediu.)
