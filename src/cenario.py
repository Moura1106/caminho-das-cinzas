"""Cenário de fundo (parallax), cinzas no ar e iluminação da brasa.

PARALLAX: camadas distantes andam mais devagar que as próximas quando a
câmera se move. Isso cria sensação de profundidade com imagens 2D.
"""
import math
import random

import pygame

from src import config
from src.particulas import SistemaParticulas

CHAO_Y = config.ALTURA - 2 * config.TILE  # linha do chão principal das fases


# Cores do céu (topo, horizonte) por tema de fase
CEUS = {
    "floresta": ((20, 16, 22), (78, 38, 32)),    # fumaça e brilho do incêndio
    "vila": ((18, 16, 24), (64, 40, 44)),        # noite fria
    "caverna": ((10, 6, 10), (92, 30, 18)),      # rocha escura, lava lá embaixo
    "arvore": ((30, 22, 44), (124, 70, 56)),     # amanhecer: a esperança chegando
}


def _ceu(tema="floresta"):
    """Gradiente vertical do céu, nas cores do tema."""
    sup = pygame.Surface((config.LARGURA, config.ALTURA))
    topo, horizonte = CEUS[tema]
    for y in range(config.ALTURA):
        t = min(1.0, y / CHAO_Y)
        sup.fill([int(a + (b - a) * t ** 1.6) for a, b in zip(topo, horizonte)],
                 (0, y, config.LARGURA, 1))
    return sup


def _camada_morros(largura, semente):
    """Camada distante: morros e árvores secas finas."""
    rnd = random.Random(semente)
    sup = pygame.Surface((largura, config.ALTURA), pygame.SRCALPHA)
    cor = (44, 30, 36)
    pontos = [(0, config.ALTURA)]
    for x in range(0, largura + 80, 80):
        pontos.append((x, rnd.randint(300, 370)))
    pontos.append((largura, config.ALTURA))
    pygame.draw.polygon(sup, cor, pontos)
    for _ in range(largura // 70):
        x, alt = rnd.randrange(largura), rnd.randint(40, 110)
        base = 360
        pygame.draw.line(sup, cor, (x, base), (x, base - alt), 3)
        pygame.draw.line(sup, cor, (x, base - alt // 2), (x + rnd.choice([-12, 12]), base - alt // 2 - 14), 2)
    return sup


def _camada_troncos(largura, semente):
    """Camada próxima: troncos queimados grossos, com galhos quebrados."""
    rnd = random.Random(semente)
    sup = pygame.Surface((largura, config.ALTURA), pygame.SRCALPHA)
    cor, brasa = (30, 22, 26), (150, 60, 30)
    x = rnd.randint(20, 120)
    while x < largura:
        grossura, alt = rnd.randint(10, 18), rnd.randint(170, 330)
        topo = CHAO_Y - alt
        pygame.draw.rect(sup, cor, (x, topo, grossura, config.ALTURA - topo))
        # Ponta quebrada em diagonal
        pygame.draw.polygon(sup, cor, [(x, topo), (x + grossura, topo), (x + grossura // 2, topo - 14)])
        for _ in range(rnd.randint(1, 3)):
            gy = rnd.randint(topo + 20, CHAO_Y - 60)
            lado = rnd.choice([-1, 1])
            inicio = (x + (grossura if lado > 0 else 0), gy)
            pygame.draw.line(sup, cor, inicio, (inicio[0] + lado * rnd.randint(20, 45), gy - rnd.randint(10, 30)), 4)
        if rnd.random() < 0.5:  # fenda ainda em brasa
            sup.fill(brasa, (x + grossura // 2 - 1, rnd.randint(topo + 30, CHAO_Y - 30), 2, 8))
        x += rnd.randint(110, 240)
    return sup


def _camada_casas(largura, semente):
    """Vila: casas em ruínas (paredes quebradas, telhados caídos, janelas em brasa)."""
    rnd = random.Random(semente)
    sup = pygame.Surface((largura, config.ALTURA), pygame.SRCALPHA)
    cor, brasa = (32, 24, 28), (170, 70, 30)
    x = rnd.randint(10, 80)
    while x < largura:
        larg, alt = rnd.randint(90, 150), rnd.randint(90, 160)
        topo = CHAO_Y - alt
        pygame.draw.rect(sup, cor, (x, topo, larg, config.ALTURA - topo))
        # Telhado: triângulo, às vezes com um pedaço faltando (caído)
        meio = x + larg // 2
        if rnd.random() < 0.6:
            pygame.draw.polygon(sup, cor, [(x - 8, topo), (meio, topo - rnd.randint(40, 60)), (x + larg + 8, topo)])
        else:
            pygame.draw.polygon(sup, cor, [(x - 8, topo), (meio - 10, topo - 45), (meio + 6, topo - 10), (x + larg // 2, topo)])
        # Parede quebrada: "mordida" irregular no canto
        pygame.draw.polygon(sup, (0, 0, 0, 0), [(x + larg - 30, topo), (x + larg, topo), (x + larg, topo + 40)])
        # Janelas: algumas ainda iluminadas por brasas lá dentro
        for jx in (x + 18, x + larg - 36):
            cor_janela = brasa if rnd.random() < 0.4 else (14, 10, 12)
            pygame.draw.rect(sup, cor_janela, (jx, topo + 30, 16, 20))
        x += larg + rnd.randint(60, 180)
    return sup


def _camada_paredes_caverna(largura, semente):
    """Caverna, fundo: colunas e paredes de rocha."""
    rnd = random.Random(semente)
    sup = pygame.Surface((largura, config.ALTURA), pygame.SRCALPHA)
    cor = (34, 20, 24)
    pontos = [(0, config.ALTURA)]
    for x in range(0, largura + 60, 60):
        pontos.append((x, rnd.randint(260, 360)))
    pontos.append((largura, config.ALTURA))
    pygame.draw.polygon(sup, cor, pontos)
    for _ in range(largura // 160):  # colunas do teto ao chão
        x, larg = rnd.randrange(largura), rnd.randint(30, 60)
        pygame.draw.polygon(sup, cor, [(x, 0), (x + larg, 0), (x + larg // 2 + 8, config.ALTURA),
                                       (x + larg // 2 - 8, config.ALTURA)])
    return sup


def _camada_estalactites(largura, semente):
    """Caverna, frente: estalactites pendendo do teto e estalagmites no chão."""
    rnd = random.Random(semente)
    sup = pygame.Surface((largura, config.ALTURA), pygame.SRCALPHA)
    cor = (22, 14, 18)
    x = 0
    while x < largura:
        larg, alt = rnd.randint(16, 40), rnd.randint(50, 150)
        pygame.draw.polygon(sup, cor, [(x, 60), (x + larg, 60), (x + larg // 2, 60 + alt)])
        if rnd.random() < 0.5:
            alt2 = rnd.randint(40, 110)
            pygame.draw.polygon(sup, cor, [(x, CHAO_Y + 10), (x + larg, CHAO_Y + 10), (x + larg // 2, CHAO_Y - alt2)])
        x += larg + rnd.randint(30, 140)
    sup.fill(cor, (0, 0, largura, 62))
    return sup


# Camadas (distante, próxima) de cada tema
CAMADAS = {
    "floresta": (_camada_morros, _camada_troncos),
    "vila": (_camada_morros, _camada_casas),
    "caverna": (_camada_paredes_caverna, _camada_estalactites),
    "arvore": (_camada_morros, _camada_troncos),
}


class CinzasNoAr:
    """Flocos presos à tela (não ao mundo). Por padrão, cinza caindo devagar;
    com `sobe=True`, viram fagulhas subindo (usado na caverna de lava)."""

    def __init__(self, quantidade=45, semente=7, cor=(140, 132, 134), sobe=False):
        rnd = random.Random(semente)
        self.flocos = [[rnd.uniform(0, config.LARGURA), rnd.uniform(0, config.ALTURA),
                        rnd.uniform(14, 40), rnd.uniform(0, 6.28), rnd.choice([2, 2, 3])]
                       for _ in range(quantidade)]
        self.tempo = 0.0
        self.cor = cor
        self.sentido = -1 if sobe else 1

    def atualizar(self, dt):
        self.tempo += dt
        for f in self.flocos:
            f[1] += f[2] * dt * self.sentido
            if f[1] > config.ALTURA or f[1] < -6:
                f[1] = -4 if self.sentido > 0 else config.ALTURA + 4
                f[0] = random.uniform(0, config.LARGURA)

    def desenhar(self, tela, desloc_x=0.0):
        for x, y, vel, fase, tam in self.flocos:
            # Balança de lado (seno) e se move um pouco com a câmera (parallax)
            px = (x + math.sin(self.tempo * 1.3 + fase) * 10 - desloc_x * 0.6) % config.LARGURA
            tela.fill(self.cor, (round(px), round(y), tam, tam))


class Cenario:
    """Fundo completo de uma fase: céu + camada distante + camada próxima + flocos."""
    FATOR_MORROS = 0.15
    FATOR_TRONCOS = 0.4

    def __init__(self, largura_nivel, semente=1, tema="floresta"):
        extra = largura_nivel - config.LARGURA
        distante, proxima = CAMADAS[tema]
        self.ceu = _ceu(tema)
        self.morros = distante(int(config.LARGURA + extra * self.FATOR_MORROS) + 20, semente)
        self.troncos = proxima(int(config.LARGURA + extra * self.FATOR_TRONCOS) + 20, semente + 1)
        if tema == "caverna":
            self.cinzas = CinzasNoAr(cor=(230, 110, 40), sobe=True)
        else:
            self.cinzas = CinzasNoAr()

    def atualizar(self, dt):
        self.cinzas.atualizar(dt)

    def desenhar_fundo(self, tela, cam_x):
        tela.blit(self.ceu, (0, 0))
        tela.blit(self.morros, (-round(cam_x * self.FATOR_MORROS), 0))
        tela.blit(self.troncos, (-round(cam_x * self.FATOR_TRONCOS), 0))

    def desenhar_frente(self, tela, cam_x):
        self.cinzas.desenhar(tela, cam_x)


class Iluminacao:
    """Escuridão que aumenta conforme a brasa apaga, com um "furo" de luz
    em volta da brasa.

    Técnica: uma película preta semitransparente cobre a tela; dela é
    SUBTRAÍDO um círculo em degradê (BLEND_RGBA_SUB), deixando o centro claro.
    """
    RAIO = 240
    ESCURO_MIN = 50    # com a brasa cheia (clima de fim de tarde)
    ESCURO_MAX = 215   # com a brasa quase apagada

    # A caverna é mais escura mesmo com a brasa cheia.
    ESCURO_MIN_POR_TEMA = {"floresta": 50, "vila": 65, "caverna": 105, "arvore": 40}

    def __init__(self, tema="floresta"):
        self.escuro_min = self.ESCURO_MIN_POR_TEMA.get(tema, self.ESCURO_MIN)
        self.pelicula = pygame.Surface((config.LARGURA, config.ALTURA), pygame.SRCALPHA)
        self.furo = pygame.Surface((self.RAIO * 2, self.RAIO * 2), pygame.SRCALPHA)
        for r in range(self.RAIO, 0, -2):
            alfa = min(255, int(255 * (1 - r / self.RAIO) * 1.8))
            pygame.draw.circle(self.furo, (0, 0, 0, alfa), (self.RAIO, self.RAIO), r)

    def escuridao(self, brasa):
        apagado = 1 - max(0.0, min(1.0, brasa / config.BRASA_MAX))
        return int(self.escuro_min + (self.ESCURO_MAX - self.escuro_min) * apagado)

    def desenhar(self, tela, centro, brasa):
        self.pelicula.fill((6, 3, 8, self.escuridao(brasa)))
        self.pelicula.blit(self.furo, (centro[0] - self.RAIO, centro[1] - self.RAIO),
                           special_flags=pygame.BLEND_RGBA_SUB)
        tela.blit(self.pelicula, (0, 0))


class FundoMenu:
    """Fundo das telas de menu e fim: mesmo cenário da partida, parado,
    com partículas subindo (fagulhas, folhas verdes ou cinza)."""

    def __init__(self, cor_ini=(255, 200, 90), cor_fim=(200, 50, 20), tema="floresta"):
        distante, proxima = CAMADAS[tema]
        self.ceu = _ceu(tema)
        self.morros = distante(config.LARGURA, 3)
        self.troncos = proxima(config.LARGURA, 4)
        self.cinzas = CinzasNoAr(30)
        self.particulas = SistemaParticulas()
        self.cores = (cor_ini, cor_fim)
        self.acumulado = 0.0
        # Película escura para o texto se destacar sobre o cenário
        self.veu = pygame.Surface((config.LARGURA, config.ALTURA), pygame.SRCALPHA)
        self.veu.fill((0, 0, 0, 110))

    def atualizar(self, dt):
        self.cinzas.atualizar(dt)
        self.particulas.atualizar(dt)
        self.acumulado += dt * 25  # ~25 partículas por segundo
        while self.acumulado >= 1:
            self.acumulado -= 1
            self.particulas.emitir(random.uniform(0, config.LARGURA), config.ALTURA + 4, 1,
                                   *self.cores, vel=(30, 80), angulo=(75, 105),
                                   vida=(3, 6), tamanho=(2, 4))

    def desenhar(self, tela):
        tela.blit(self.ceu, (0, 0))
        tela.blit(self.morros, (0, 0))
        tela.blit(self.troncos, (0, 0))
        self.particulas.desenhar(tela)
        self.cinzas.desenhar(tela)
        tela.blit(self.veu, (0, 0))
