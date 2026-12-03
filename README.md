# Caminho das Cinzas

Jogo de plataforma 2D em **Python + pygame-ce**, com pixel art, 4 fases, inimigos, uma luta contra chefe e história contada dentro do jogo. **Todos os gráficos e sons foram criados por código**: não há nenhum arquivo de imagem ou áudio de terceiros.

![Jogando Caminho das Cinzas](docs/capturas/jogando.gif)

Você é o último guardião de uma floresta destruída pelo fogo e carrega a única brasa que restou. Ela é ao mesmo tempo a sua **vida**, o seu **tempo** e a sua **luz**: apaga sozinha, a tela escurece junto e o crepitar do fogo enfraquece. Recolha lenha, desvie de buracos, lava e espíritos de cinza, vença o Devorador de Cinzas e leve a brasa até a Árvore-Mãe.

Projeto acadêmico (A3) feito em grupo para a disciplina de Usabilidade, desenvolvimento web, mobile e jogos.

<p>
  <img src="docs/capturas/04_fase2_vila.png" width="400" alt="Fase 2: Vila em Ruínas">
  <img src="docs/capturas/05_fase3_caverna.png" width="400" alt="Fase 3: Caverna de Lava">
</p>
<p>
  <img src="docs/capturas/06_fase4_chefe.png" width="400" alt="Fase 4: luta contra o Devorador de Cinzas">
  <img src="docs/capturas/01_menu.png" width="400" alt="Menu com dificuldade e recorde">
</p>

## Destaques técnicos

- **Arquitetura de jogo:** laço principal com *delta time* e máquina de estados em pilha (menu, história, fase, pausa por cima da fase, fim).
- **Física de plataforma:** aceleração e atrito, colisão eixo a eixo, *coyote time*, *buffer* de pulo e pulo de altura variável.
- **Chefe como máquina de estados:** espera, flutua atirando, avisa, mergulha, fica vulnerável e acelera a cada acerto.
- **Pixel art em texto:** sprites escritos como texto (cada letra é um pixel) e ampliados. Cenários em parallax gerados com semente fixa.
- **Efeitos:** partículas, tremor de tela e iluminação dinâmica com mistura de cores (`BLEND_RGBA_SUB` e `BLEND_RGB_ADD`).
- **Áudio sintetizado em Python puro:** 15 efeitos, 3 músicas em loop sem emenda e o crepitar do fogo, gerados por ondas, envelopes e ruído filtrado.
- **Fases em texto (tilemap)**, validadas por "robôs" nos testes, que provam que cada fase e o chefe podem ser vencidos.
- **Persistência:** recorde e dificuldade salvos em JSON, com gravação segura e tolerância a arquivo corrompido.
- **115 testes automáticos** (`unittest`), rodando sem abrir janela.

## Jogar

Precisa do [Python 3.10 ou mais novo](https://www.python.org/downloads/). Na instalação, marque "Add python.exe to PATH".

**1. Baixe o código** para uma pasta de caminho curto, como `C:\projetos`. Use o botão **Code → Download ZIP** (e extraia) ou:

```powershell
git clone https://github.com/Moura1106/caminho-das-cinzas.git C:\projetos\caminho-das-cinzas
```

**2a. Jeito mais fácil (Windows):** dê dois cliques em **`iniciar_jogo.bat`**. Na primeira vez ele cria o ambiente e instala o pygame-ce. Depois disso, só abre o jogo.

**2b. Ou passo a passo** (PowerShell, dentro da pasta do projeto):

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python main.py
```

No Linux/macOS, troque `.\.venv\Scripts\` por `.venv/bin/`.

### Controles

| Tecla | Ação |
|---|---|
| **A / D** ou **← / →** | Andar |
| **Espaço**, **W** ou **↑** | Pular (segurar = pulo mais alto) |
| **ESC** ou **P** | Pausar |
| **M** | Ligar / desligar o som |
| **-** e **+** | Volume |
| **Enter** / **ESC** | Avançar / pular a história |

### Como se joga

- A **brasa** apaga com o tempo, e mais rápido a cada fase. Cada **lenha** recolhida a reaviva.
- Buracos, lava, espectros e o chefe tiram brasa. Com ela em zero, a fase é perdida, mas dá para **tentar de novo a mesma fase**.
- **Pule na cabeça** dos espectros para dissipá-los. O Devorador de Cinzas só pode ser atingido quando fica tonto no chão, depois de mergulhar.
- **Dificuldade** Fácil, Normal ou Difícil, escolhida no menu. O **recorde** é o menor tempo para vencer o jogo em cada dificuldade.

### Se der erro

- **`No such file or directory` ou aviso sobre "Long Path" no `pip install`:** o caminho da pasta é longo demais para o Windows. Mova o projeto para algo como `C:\projetos\caminho-das-cinzas`, apague a pasta `.venv` e rode de novo.
- **`python` não é reconhecido ou abre a Microsoft Store:** instale o Python pelo site e marque "Add python.exe to PATH".

## Testes

```powershell
.\.venv\Scripts\python -m unittest discover -s testes -p "teste_*.py" -t .
```

São 115 testes: física, colisões, regras da brasa, inimigos, chefe, história, som, recorde e um "robô" que atravessa cada fase. Os testes usam um arquivo de recorde temporário e não mexem no seu.

## Estrutura do código

| Pasta / arquivo | O que tem |
|---|---|
| `main.py` | Ponto de entrada. |
| `src/jogo.py` | Laço principal, pilha de estados e teclas globais de som. |
| `src/estados/` | Telas: menu, história, fase, pausa e fim. |
| `src/entidades/` | Jogador e inimigos (espectro, tábua que desaba, bola de cinza, chefe). |
| `src/fases.py` | Os 4 mapas em texto e os textos de cada fase. |
| `src/campanha.py` | História (introdução e epílogo) e fluxo entre fases. |
| `src/sprites.py`, `src/cenario.py`, `src/particulas.py` | Arte, fundos, iluminação e efeitos. |
| `src/audio.py`, `src/dados.py` | Som e música; recorde e preferências. |
| `ferramentas/` | Geradores dos sons (`gerar_sons.py`), dos PNG dos sprites e das capturas de tela. |
| `docs/` | Um guia por etapa do desenvolvimento, explicando os conceitos e as decisões. |

## Equipe

| Integrante | Área |
|---|---|
| Pedro Henrique da Costa Moura | Jogabilidade e fases: física, mapas, inimigos, chefe e campanha. |
| Lucca Masseto | Gráfico: sprites, cenários, partículas, iluminação e HUD. |
| Andrey Gava Sardinha | Som e documentação: síntese de áudio, testes e guias. |

## Créditos e uso de IA

- **Imagens e sons:** criados pela equipe, por código (`src/sprites.py`, `src/cenario.py` e `ferramentas/gerar_sons.py`).
- **Fonte:** `freesansbold.ttf`, fonte padrão do pygame (GNU FreeFont, licença GPL com exceção para fontes).
- **Biblioteca:** [pygame-ce](https://pyga.me/) (LGPL).
- **Uso de IA:** o desenvolvimento foi feito com o **Claude (Anthropic), pelo Claude Code**, no planejamento, código, sprites, sons, testes e documentação. A equipe definiu o conceito do jogo e validou cada etapa.

## Licença

[MIT](LICENSE)
