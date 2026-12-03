"""Câmera: decide qual pedaço do mapa aparece na tela, e faz o tremor.

O mapa é mais largo que a janela. Tudo é desenhado com a posição
"descontada" do deslocamento da câmera (`x - camera.x`).
"""
import random

from src import config


class Camera:
    SUAVIDADE = 8           # quanto maior, mais rápido a câmera alcança o jogador
    QUEDA_TREMOR = 30       # pixels de força de tremor perdidos por segundo

    def __init__(self, largura_nivel):
        self.largura_nivel = largura_nivel
        self.x = 0.0
        self.forca_tremor = 0.0
        self.tremor = (0, 0)   # deslocamento sorteado neste quadro

    def _alvo(self, alvo_rect):
        # Centraliza o jogador, mas sem mostrar o "vazio" além das bordas do mapa.
        desejado = alvo_rect.centerx - config.LARGURA / 2
        return max(0, min(desejado, self.largura_nivel - config.LARGURA))

    def centralizar(self, alvo_rect):
        """Vai direto ao alvo, sem suavizar (início da fase)."""
        self.x = self._alvo(alvo_rect)

    def tremer(self, forca):
        """Sacode a tela (feedback de impacto/dano). `forca` em pixels."""
        self.forca_tremor = max(self.forca_tremor, forca)

    def atualizar(self, dt, alvo_rect):
        # Interpolação: anda uma fração da distância a cada quadro (movimento suave).
        fracao = min(1.0, self.SUAVIDADE * dt)
        self.x += (self._alvo(alvo_rect) - self.x) * fracao

        # Tremor: sorteia um deslocamento pequeno que vai diminuindo até parar.
        self.forca_tremor = max(0.0, self.forca_tremor - self.QUEDA_TREMOR * dt)
        f = self.forca_tremor
        self.tremor = (round(random.uniform(-f, f)), round(random.uniform(-f, f))) if f else (0, 0)

    @property
    def desloc_x(self):
        """Quanto o mundo é empurrado para a esquerda na tela (com tremor)."""
        return round(self.x) - self.tremor[0]

    @property
    def desloc_y(self):
        return -self.tremor[1]

    def aplicar(self, rect):
        """Converte um retângulo do mundo para a posição na tela."""
        return rect.move(-self.desloc_x, -self.desloc_y)
