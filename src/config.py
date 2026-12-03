"""Configurações gerais: tamanho da janela, velocidade do jogo e paleta de cores.

Tudo que é "número mágico" usado em mais de um lugar fica aqui, para ser
ajustado num único ponto.
"""

TITULO = "Caminho das Cinzas"

# Resolução da janela (16:9)
LARGURA = 960
ALTURA = 540

# Quadros por segundo. O jogo é atualizado com base no tempo (dt),
# então rodar a 30 ou 144 FPS não muda a velocidade das coisas.
FPS = 60

# Paleta: preto, cinza, laranja e vermelho. Cores do fogo e das cinzas.
COR_FUNDO = (18, 16, 20)         # quase preto
COR_CINZA_ESCURO = (52, 48, 54)
COR_CINZA = (120, 114, 118)
COR_CINZA_CLARO = (196, 190, 186)
COR_TEXTO = (236, 228, 216)       # branco amarelado, bom contraste com o fundo
COR_BRASA = (255, 140, 40)        # laranja: destaque, opção selecionada
COR_FOGO = (220, 60, 30)          # vermelho: perigo, derrota
COR_VIDA = (120, 200, 110)        # verde: vitória (a vida que renasce)
COR_MADEIRA = (96, 64, 44)        # madeira queimada (plataformas, lenha)
COR_FUNDO_FASE = (34, 28, 32)     # céu enfumaçado da fase

# ----- Mundo -----
TILE = 36  # tamanho de cada bloco do mapa, em pixels (15 linhas x 36 = 540)
ALTURA_PLATAFORMA = 22  # plataformas de madeira (=) são mais finas que um bloco
LARGURA_JOGADOR = 24
ALTURA_JOGADOR = 40

# ----- Física do jogador (pixels e segundos) -----
GRAVIDADE = 2000          # aceleração para baixo (px/s²)
VEL_QUEDA_MAX = 900       # velocidade máxima de queda
VEL_ANDAR = 260           # velocidade máxima andando
ACEL_CHAO = 2400          # quão rápido acelera no chão
ACEL_AR = 1600            # controle menor no ar
ATRITO = 2800             # quão rápido para ao soltar a tecla
VEL_PULO = 720            # impulso do pulo (alcança ~3,6 blocos de altura)
VEL_CORTE_PULO = 260      # ao soltar o pulo cedo, a subida é cortada (pulo curto)
TEMPO_COYOTE = 0.10       # pode pular até 0,1 s depois de sair da beirada
TEMPO_BUFFER_PULO = 0.12  # aperto de pulo um pouco antes de tocar o chão vale

# ----- Brasa (vida e tempo ao mesmo tempo) -----
BRASA_MAX = 100
BRASA_GASTO_POR_SEG = 2.0   # a brasa vai apagando sozinha
BRASA_POR_LENHA = 20        # cada lenha reaviva a brasa
BRASA_PERDA_QUEDA = 25      # cair num buraco custa brasa
BRASA_ALERTA = 30           # abaixo disso a barra fica vermelha

# ----- Perigos e inimigos (etapa 5) -----
DANO_ESPECTRO = 15          # encostar num espectro de cinza
DANO_LAVA = 25              # encostar na lava (volta ao último chão firme)
DANO_PROJETIL = 10          # bola de cinza do chefe
DANO_CHEFE = 20             # encostar no chefe
TEMPO_INVULNERAVEL = 1.0    # após levar dano, fica piscando e não leva outro
VEL_PISAO = 520             # quique ao pular na cabeça de um inimigo
EMPURRAO = 280              # empurrão para trás ao levar dano de um inimigo
VEL_ESPECTRO = 70           # px/s
PATRULHA_ESPECTRO = 3       # blocos para cada lado a partir de onde nasce
TEMPO_TABUA_TREMER = 0.45   # tábua rachada: tempo até desabar depois de pisada
TEMPO_TABUA_VOLTAR = 3.0    # tempo até a tábua reaparecer
VIDA_CHEFE = 3

# ----- Dificuldade (etapa 6) -----
# "gasto": multiplica a velocidade com que a brasa apaga.
# "dano": multiplica o dano de quedas, lava e inimigos.
DIFICULDADES = {
    "facil": {"nome": "Fácil", "gasto": 0.75, "dano": 0.6},
    "normal": {"nome": "Normal", "gasto": 1.0, "dano": 1.0},
    "dificil": {"nome": "Difícil", "gasto": 1.25, "dano": 1.4},
}
ORDEM_DIFICULDADES = ["facil", "normal", "dificil"]
DIFICULDADE_PADRAO = "normal"
