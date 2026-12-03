"""Pausa: fica por cima da fase (empilhada), que continua visível e congelada."""
import pygame

from src import config
from src.estados.base import Estado
from src.hud import TEXTO_CONTROLES, TEXTO_SOM
from src.ui import ListaOpcoes, desenhar_texto

TECLAS_VOLTAR = (pygame.K_ESCAPE, pygame.K_p)


class Pausa(Estado):
    transparente = True  # a fase continua aparecendo atrás

    CONTINUAR = "Continuar"
    REINICIAR = "Reiniciar"
    MENU = "Menu principal"

    def __init__(self, jogo):
        super().__init__(jogo)
        self.opcoes = ListaOpcoes([self.CONTINUAR, self.REINICIAR, self.MENU],
                                  config.LARGURA // 2, 260, audio=jogo.audio)
        # Película escura semitransparente (o 4º número é a opacidade, 0 a 255).
        self.pelicula = pygame.Surface((config.LARGURA, config.ALTURA), pygame.SRCALPHA)
        self.pelicula.fill((0, 0, 0, 215))
        # Som: música e crepitar congelam junto com a partida.
        jogo.audio.pausar()
        jogo.audio.tocar("pausa")

    def _sair_da_pausa(self):
        self.jogo.audio.retomar()

    def tratar_evento(self, evento):
        # ESC/P de novo também despausa, para não obrigar a usar o menu.
        if evento.type == pygame.KEYDOWN and evento.key in TECLAS_VOLTAR:
            self._sair_da_pausa()
            self.jogo.audio.tocar("pausa")
            self.jogo.desempilhar()
            return
        escolha = self.opcoes.tratar_evento(evento)
        if escolha is None:
            return
        self._sair_da_pausa()
        if escolha == self.CONTINUAR:
            self.jogo.desempilhar()
        elif escolha == self.REINICIAR:
            fase = self.jogo.pilha[-2]          # a fase que está embaixo da pausa
            self.jogo.trocar_estado(fase.nova_tentativa())
        elif escolha == self.MENU:
            from src.estados.menu import Menu
            self.jogo.trocar_estado(Menu(self.jogo))

    def desenhar(self, tela):
        tela.blit(self.pelicula, (0, 0))
        desenhar_texto(tela, "Pausado", 72, config.COR_BRASA, (config.LARGURA // 2, 160))
        self.opcoes.desenhar(tela)
        # Lembrete dos controles: o jogador pode consultá-los a qualquer momento.
        desenhar_texto(tela, TEXTO_CONTROLES, 24, config.COR_CINZA_CLARO,
                       (config.LARGURA // 2, 430))
        desenhar_texto(tela, TEXTO_SOM, 24, config.COR_CINZA_CLARO,
                       (config.LARGURA // 2, 462))
