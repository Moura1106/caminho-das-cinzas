"""Sprites em pixel art, criados por código (sem arquivos de imagem de terceiros).

Cada desenho é uma lista de textos: cada caractere é um pixel e a PALETA diz
a cor de cada letra ('.' = transparente). Depois o desenho é ampliado
(ESCALA = 2) para ficar com cara de pixel art e no tamanho do jogo.
"""
import math
import random

import pygame

from src import config

ESCALA = 2

PALETA = {
    "k": (28, 22, 26),      # contorno
    "h": (64, 56, 62),      # capuz
    "s": (214, 170, 130),   # pele
    "e": (255, 170, 60),    # olho (reflexo da brasa)
    "c": (118, 108, 112),   # manto
    "C": (84, 76, 82),      # manto (sombra)
    "b": (56, 42, 36),      # botas e cinto
    "w": (112, 74, 48),     # madeira
    "W": (76, 50, 34),      # madeira escura
    "r": (172, 124, 84),    # anel da madeira (corte)
    "o": (255, 140, 40),    # brasa acesa na lenha
}

# ----- Guardião (12 x 20 pixels -> 24 x 40 na tela) -----
# O corpo é igual em todos os quadros; só as pernas (4 últimas linhas) mudam.
_CORPO = [
    "....kkkk....",
    "...khhhhk...",
    "..khhhhhhk..",
    "..khhsssek..",
    "..khhsssk...",
    "..kkhhhhk...",
    "..kCccccCk..",
    ".kCccccccCk.",
    ".kCccccccCk.",
    ".kCbbbbbbCk.",
    ".kCccccccCk.",
    ".kCccccccCk.",
    "..kCccccCk..",
    "..kCccccCk..",
    "..kCCCCCCk..",
    "..kkkkkkkk..",
]
_PERNAS = {
    "parado": ["...kbk.kbk..", "...kbk.kbk..", "...kbk.kbk..", "..kbbk.kbbk."],
    "passo_a": ["...kbk.kbk..", "..kbk...kbk.", ".kbk.....kbk", "kbbk.....kbk"],
    "junto": ["....kbbk....", "....kbbk....", "....kbbk....", "...kbbbk...."],
    "passo_b": ["...kbk.kbk..", "..kbk...kbk.", ".kbk.....kbk", ".kbbk....kbk"],
    "pulo": ["...kbk.kbk..", "...kbbkbbk..", "............", "............"],
    "queda": ["..kbk...kbk.", ".kbk.....kbk", "kbk.......kb", "............"],
}

# ----- Lenha (10 x 8 -> 20 x 16) -----
LENHA = [
    ".kkkkkkkk.",
    "kWwwwwwwrk",
    "kWwwowwwrk",
    ".kkkkkkkk.",
    ".kkkkkkkk.",
    "kWwwwwowrk",
    "kWwwwwwwrk",
    ".kkkkkkkk.",
]


def criar_sprite(linhas, paleta=PALETA, escala=ESCALA):
    """Transforma um desenho em texto numa Surface do pygame."""
    largura = len(linhas[0])
    if any(len(linha) != largura for linha in linhas):
        raise ValueError("Todas as linhas do sprite precisam ter o mesmo tamanho.")
    sup = pygame.Surface((largura * escala, len(linhas) * escala), pygame.SRCALPHA)
    for y, linha in enumerate(linhas):
        for x, ch in enumerate(linha):
            if ch != ".":
                sup.fill(paleta[ch], (x * escala, y * escala, escala, escala))
    return sup


# Guarda os sprites já criados (são feitos uma vez só).
_cache = {}


def _guardado(nome, fabrica):
    if nome not in _cache:
        _cache[nome] = fabrica()
    return _cache[nome]


def limpar_cache():
    _cache.clear()


def guardiao():
    """Dicionário animação -> lista de quadros, para direita e esquerda.

    Ex.: guardiao()["andar"][True][2] = 3º quadro andando para a direita.
    """
    def fabrica():
        def quadro(pernas):
            return criar_sprite(_CORPO + _PERNAS[pernas])

        animacoes = {
            "parado": [quadro("parado")],
            "andar": [quadro("passo_a"), quadro("junto"), quadro("passo_b"), quadro("junto")],
            "pulo": [quadro("pulo")],
            "queda": [quadro("queda")],
        }
        # Para a esquerda, espelha horizontalmente (flip) cada quadro.
        return {
            nome: {True: quadros, False: [pygame.transform.flip(q, True, False) for q in quadros]}
            for nome, quadros in animacoes.items()
        }
    return _guardado("guardiao", fabrica)


def lenha():
    return _guardado("lenha", lambda: criar_sprite(LENHA))


# Cores dos blocos por tema de fase: (base, manchas, topo, topo claro)
TEMAS_BLOCO = {
    "floresta": ((50, 44, 50), [(40, 35, 40), (62, 56, 62), (44, 38, 44)],
                 (128, 122, 124), (170, 164, 162)),
    "vila": ((76, 66, 62), [(58, 50, 48), (90, 80, 74)], (128, 122, 124), (170, 164, 162)),
    "caverna": ((38, 32, 38), [(28, 24, 28), (52, 44, 50)], (70, 60, 66), (96, 84, 88)),
    "arvore": ((48, 44, 48), [(38, 34, 38), (60, 56, 58)], (120, 120, 116), (160, 166, 150)),
}


def bloco_rocha(topo_exposto, variante, tema="floresta"):
    """Bloco do chão. Se o topo está exposto, recebe uma camada de cinza.

    Cada tema muda as cores e um detalhe: tijolos na vila, rachaduras em
    brasa na caverna, brotinhos verdes perto da Árvore-Mãe.
    """
    def fabrica():
        t = config.TILE
        base, manchas, topo, topo_claro = TEMAS_BLOCO[tema]
        sup = pygame.Surface((t, t))
        sup.fill(base)
        rnd = random.Random(variante)  # semente fixa: o mesmo bloco sai sempre igual
        # Manchas e pedrinhas (textura)
        for _ in range(9):
            x, y = rnd.randrange(0, t, 2), rnd.randrange(0, t, 2)
            sup.fill(rnd.choice(manchas), (x, y, 4, 2))
        if tema == "vila":      # tijolos: linhas de argamassa
            for y in (11, 23, 35):
                sup.fill(manchas[0], (0, y, t, 2))
            for y, x in ((0, 16), (12, 6), (12, 28), (24, 16)):
                sup.fill(manchas[0], (x, y, 2, 11))
        if tema == "caverna" and variante % 2 == 0:   # rachadura ainda em brasa
            x = rnd.randrange(6, t - 10, 2)
            for k in range(5):
                sup.fill((150, 50, 24), (x + k * 2, 14 + (k % 2) * 2 + k * 2, 2, 2))
        if topo_exposto:
            # Camada de cinza irregular no topo
            sup.fill(topo, (0, 0, t, 4))
            for x in range(0, t, 2):
                sup.fill(topo, (x, 4, 2, rnd.choice([0, 2, 2, 4])))
            sup.fill(topo_claro, (0, 0, t, 2))
            if tema == "arvore" and variante % 2:    # a vida começando a voltar
                sup.fill((110, 170, 90), (rnd.randrange(4, t - 6, 2), 0, 2, 2))
        return sup
    return _guardado(f"rocha_{tema}_{topo_exposto}_{variante}", fabrica)


def prancha():
    """Plataforma de madeira queimada (altura igual à colisão da plataforma)."""
    def fabrica():
        t, alt = config.TILE, config.ALTURA_PLATAFORMA
        sup = pygame.Surface((t, alt), pygame.SRCALPHA)
        sup.fill(PALETA["w"], (0, 2, t, alt - 4))
        sup.fill(PALETA["r"], (0, 2, t, 2))           # borda de cima iluminada
        sup.fill(PALETA["W"], (0, alt - 6, t, 4))     # parte de baixo, sombra
        for y in (8, 13):                              # veios da madeira
            sup.fill(PALETA["W"], (4, y, t - 12, 2))
        sup.fill((30, 22, 22), (0, alt - 2, t, 2))     # borda queimada
        sup.fill((255, 120, 40), (t - 8, alt - 4, 2, 2))  # brasinha restante
        return sup
    return _guardado("prancha", fabrica)


def prancha_rachada():
    """Tábua frágil: mais clara (podre) e com rachaduras escuras bem visíveis,
    para o jogador reconhecer o perigo antes de pisar."""
    def fabrica():
        sup = prancha().copy()
        t, alt = config.TILE, config.ALTURA_PLATAFORMA
        sup.fill((140, 104, 70), (0, 4, t, alt - 10))
        racha = (24, 16, 16)
        for x, y in ((6, 4), (8, 6), (8, 8), (10, 10), (22, 4), (20, 6), (22, 8), (24, 10), (24, 12)):
            sup.fill(racha, (x, y, 2, 2))
        sup.fill(racha, (16, 2, 2, alt - 4))          # emenda quebrada no meio
        return sup
    return _guardado("prancha_rachada", fabrica)


# ----- Espectro de cinza (14 x 15 -> 28 x 30), 2 quadros de "cauda" -----
PALETA_ESPECTRO = {
    "k": (40, 34, 38), "g": (128, 120, 124), "G": (92, 86, 90), "o": (255, 110, 50),
}
_ESPECTRO_CORPO = [
    "....kkkkkk....",
    "...kggggggk...",
    "..kggggggggk..",
    ".kggggggggggk.",
    ".kggoogggoogk.",
    ".kggoogggoogk.",
    ".kggggggggggk.",
    ".kgggGGGGgggk.",
    ".kggggggggggk.",
    ".kGggggggggGk.",
    ".kGGggggggGGk.",
    ".kGGGggggGGGk.",
    "..kGGGGGGGGk..",
]
_ESPECTRO_CAUDA = [
    ["..kGk.kGk.kGk.", "...k...k...k.."],
    [".kGk.kGk.kGk..", "..k...k...k..."],
]
OLHOS_ESPECTRO = ((9, 10), (19, 10))   # centro dos olhos (px) no sprite virado p/ direita


def espectro():
    """Quadros do espectro: espectro()[olhando_direita][quadro]."""
    def fabrica():
        quadros = [criar_sprite(_ESPECTRO_CORPO + cauda, PALETA_ESPECTRO)
                   for cauda in _ESPECTRO_CAUDA]
        return {True: quadros, False: [pygame.transform.flip(q, True, False) for q in quadros]}
    return _guardado("espectro", fabrica)


# ----- Lava animada -----
QUADROS_LAVA = 8


def lava(topo, quadro, coluna):
    """Bloco de lava. O de cima tem ondas: a altura da onda depende do quadro
    da animação E da coluna, para as ondas "andarem" de um bloco ao outro."""
    def fabrica():
        t = config.TILE
        sup = pygame.Surface((t, t), pygame.SRCALPHA)
        if not topo:
            sup.fill((190, 60, 20))
            for k in range(4):
                sup.fill((230, 100, 30), ((k * 9 + quadro * 3) % t, 6 + k * 8, 4, 2))
            return sup
        for x in range(0, t, 2):
            onda = math.sin(2 * math.pi * ((x + coluna * t) / 144 + quadro / QUADROS_LAVA))
            y_onda = 8 + round(onda * 3)
            sup.fill((255, 210, 90), (x, y_onda, 2, 2))          # crista brilhante
            sup.fill((245, 130, 40), (x, y_onda + 2, 2, 8))
            sup.fill((190, 60, 20), (x, y_onda + 10, 2, t - y_onda - 10))
        return sup
    return _guardado(f"lava_{topo}_{quadro}_{coluna % 4}", fabrica)


# ----- Árvore-Mãe (fim da fase 4) -----

def arvore_mae(viva):
    """A Árvore-Mãe: tronco enorme e seco. Depois do chefe vencido ("viva"),
    ganha uma aura verde e brotos: o sinal de que a brasa pode chegar."""
    def fabrica():
        larg, alt = 260, 330
        sup = pygame.Surface((larg, alt), pygame.SRCALPHA)
        cx = larg // 2
        tronco, sombra = (66, 48, 40), (44, 32, 28)
        if viva:  # aura verde atrás da copa
            for r in range(120, 0, -6):
                a = int(70 * (1 - r / 120))
                pygame.draw.circle(sup, (90, 200, 100, a), (cx, 110), r)
        # Raízes
        for dx, w in ((-70, 14), (-40, 12), (40, 12), (72, 14)):
            pygame.draw.line(sup, sombra, (cx + dx // 3, alt - 40), (cx + dx, alt - 2), w)
        # Tronco (mais largo embaixo)
        pygame.draw.polygon(sup, tronco, [(cx - 44, alt), (cx - 26, 120), (cx + 26, 120), (cx + 44, alt)])
        pygame.draw.polygon(sup, sombra, [(cx + 10, alt), (cx + 8, 130), (cx + 26, 120), (cx + 44, alt)])
        # Galhos
        galhos = [((cx - 20, 150), (cx - 110, 60)), ((cx + 20, 140), (cx + 115, 50)),
                  ((cx - 10, 125), (cx - 40, 15)), ((cx + 8, 125), (cx + 50, 10)),
                  ((cx - 70, 95), (cx - 125, 100)), ((cx + 75, 85), (cx + 125, 95))]
        for ini, fim in galhos:
            pygame.draw.line(sup, tronco, ini, fim, 10)
        # Oco no tronco onde a brasa será colocada
        cor_oco = (120, 220, 120) if viva else (20, 14, 14)
        pygame.draw.ellipse(sup, cor_oco, (cx - 12, alt - 80, 24, 34))
        if viva:  # brotos verdes nas pontas dos galhos
            for _, (fx, fy) in galhos:
                pygame.draw.circle(sup, (120, 200, 100), (fx, fy), 6)
                pygame.draw.circle(sup, (170, 235, 140), (fx - 2, fy - 2), 3)
        return sup
    return _guardado(f"arvore_{viva}", fabrica)


# ----- Devorador de Cinzas (chefe): desenhado a cada quadro -----

def chefe(tempo, tonto, flash, alfa=255):
    """Massa de cinza com coroa de "chamas" mortas, olhos e boca em brasa.

    Não fica em cache porque se mexe todo quadro (a coroa ondula com seno).
    """
    larg, alt = 110, 100
    sup = pygame.Surface((larg, alt), pygame.SRCALPHA)
    cx, base = larg // 2, alt - 4
    corpo, escuro = (70, 62, 68), (44, 38, 44)
    # Coroa de cinza (picos que ondulam)
    pontos = [(cx - 44, base - 40)]
    for i in range(9):
        x = cx - 40 + i * 10
        altura = 34 + (i % 2) * 18 + math.sin(tempo * 6 + i) * 6
        pontos.append((x, base - 40 - altura if i % 2 else base - 50))
    pontos.append((cx + 44, base - 40))
    pygame.draw.polygon(sup, escuro, pontos)
    # Corpo
    pygame.draw.ellipse(sup, corpo, (cx - 40, base - 66, 80, 66))
    pygame.draw.ellipse(sup, escuro, (cx - 40, base - 30, 80, 30))
    # Rachaduras em brasa
    brasa = (120, 110, 110) if tonto else (230, 90, 30)
    for x1, y1, x2, y2 in ((-28, -50, -16, -36), (20, -54, 30, -40), (-6, -20, 6, -10)):
        pygame.draw.line(sup, brasa, (cx + x1, base + y1), (cx + x2, base + y2), 3)
    # Olhos e boca
    if tonto:  # olhos em "X": está atordoado (momento de atacar!)
        for ox in (-16, 16):
            pygame.draw.line(sup, (200, 200, 200), (cx + ox - 5, base - 46), (cx + ox + 5, base - 36), 3)
            pygame.draw.line(sup, (200, 200, 200), (cx + ox - 5, base - 36), (cx + ox + 5, base - 46), 3)
    else:
        for ox in (-16, 16):
            pygame.draw.polygon(sup, (255, 150, 50), [(cx + ox - 7, base - 46), (cx + ox + 7, base - 42),
                                                      (cx + ox - 5, base - 37)] if ox < 0 else
                                [(cx + ox + 7, base - 46), (cx + ox - 7, base - 42), (cx + ox + 5, base - 37)])
        pygame.draw.polygon(sup, (255, 120, 30), [(cx - 14, base - 24), (cx - 6, base - 18), (cx, base - 25),
                                                  (cx + 6, base - 18), (cx + 14, base - 24), (cx, base - 12)])
    if flash > 0:  # pisca branco ao ser atingido (só onde há desenho: máscara)
        mascara = pygame.mask.from_surface(sup)
        sup.blit(mascara.to_surface(setcolor=(255, 255, 255, 200), unsetcolor=(0, 0, 0, 0)), (0, 0))
    if alfa < 255:
        sup.set_alpha(alfa)
    return sup


def arco():
    """Passagem de pedra no fim da fase, com luz verde (a vida adiante)."""
    def fabrica():
        t = config.TILE
        larg, alt = t + 16, 2 * t + 8
        sup = pygame.Surface((larg, alt), pygame.SRCALPHA)
        # Brilho verde no vão
        for i in range(10, 0, -1):
            cor = (40 + i * 6, 80 + i * 12, 50 + i * 5, 18 * (11 - i))
            pygame.draw.ellipse(sup, cor, (8 + i, 12 + i, larg - 16 - 2 * i, alt - 12 - i))
        pedra, sombra = (120, 114, 118), (70, 64, 70)
        pygame.draw.rect(sup, sombra, (0, 14, 10, alt - 14))
        pygame.draw.rect(sup, sombra, (larg - 10, 14, 10, alt - 14))
        pygame.draw.arc(sup, pedra, (0, 0, larg, 40), 0, 3.15, 10)
        pygame.draw.rect(sup, pedra, (2, 18, 6, alt - 18))
        pygame.draw.rect(sup, pedra, (larg - 8, 18, 6, alt - 18))
        return sup
    return _guardado("arco", fabrica)


def brilho(raio, cor):
    """Círculo de luz que esmaece para as bordas. Desenhado com mistura
    aditiva (BLEND_RGB_ADD): soma luz à tela, sem escurecer nada."""
    def fabrica():
        sup = pygame.Surface((raio * 2, raio * 2))
        for r in range(raio, 0, -1):
            f = (1 - r / raio) ** 2
            pygame.draw.circle(sup, [int(c * f) for c in cor], (raio, raio), r)
        return sup
    return _guardado(f"brilho_{raio}_{cor}", fabrica)
