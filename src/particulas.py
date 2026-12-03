"""Sistema de partículas: fagulhas, faíscas, poeira e cinzas.

Partícula = ponto com posição, velocidade, tempo de vida e cor. A cada
quadro ela anda, sofre gravidade, encolhe e muda de cor; quando a vida
acaba, sai da lista. Com dezenas delas surgem efeitos como fogo e poeira.
"""
import random

import pygame


def misturar(cor_a, cor_b, t):
    """Cor intermediária entre a e b (t=0 -> a, t=1 -> b)."""
    return tuple(int(a + (b - a) * t) for a, b in zip(cor_a, cor_b))


class Particula:
    __slots__ = ("x", "y", "vx", "vy", "vida", "vida_max", "cor_ini", "cor_fim",
                 "tamanho", "gravidade")

    def __init__(self, x, y, vx, vy, vida, cor_ini, cor_fim, tamanho, gravidade):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.vida = self.vida_max = vida
        self.cor_ini, self.cor_fim = cor_ini, cor_fim
        self.tamanho = tamanho
        self.gravidade = gravidade


class SistemaParticulas:
    LIMITE = 600  # segurança: nunca passa disso (desempenho)

    def __init__(self):
        self.particulas = []

    def emitir(self, x, y, quantidade, cor_ini, cor_fim=None, vel=(40, 120),
               angulo=(0, 360), vida=(0.4, 0.9), tamanho=(2, 4), gravidade=0.0):
        """Cria `quantidade` partículas no ponto (x, y).

        `angulo` em graus (0 = direita, 90 = para cima); cada partícula sorteia
        velocidade, ângulo, vida e tamanho dentro das faixas dadas.
        """
        cor_fim = cor_fim or cor_ini
        for _ in range(quantidade):
            if len(self.particulas) >= self.LIMITE:
                return
            ang = pygame.math.Vector2(1, 0).rotate(-random.uniform(*angulo))
            v = ang * random.uniform(*vel)
            self.particulas.append(Particula(
                x, y, v.x, v.y, random.uniform(*vida), cor_ini, cor_fim,
                random.uniform(*tamanho), gravidade))

    def atualizar(self, dt):
        vivas = []
        for p in self.particulas:
            p.vida -= dt
            if p.vida <= 0:
                continue
            p.vy += p.gravidade * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            vivas.append(p)
        self.particulas = vivas

    def desenhar(self, tela, desloc_x=0, desloc_y=0):
        for p in self.particulas:
            restante = p.vida / p.vida_max          # 1 no nascimento, 0 no fim
            lado = max(1, round(p.tamanho * restante))
            cor = misturar(p.cor_fim, p.cor_ini, restante)
            tela.fill(cor, (round(p.x - desloc_x), round(p.y - desloc_y), lado, lado))

    def __len__(self):
        return len(self.particulas)
