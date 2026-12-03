"""Tela inicial: jogar, escolher a dificuldade, ver o recorde ou sair."""
import pygame

from src import config, dados
from src.cenario import FundoMenu
from src.estados.base import Estado
from src.ui import ListaOpcoes, desenhar_texto

TECLAS_ESQUERDA = (pygame.K_LEFT, pygame.K_a)
TECLAS_DIREITA = (pygame.K_RIGHT, pygame.K_d)


class Menu(Estado):
    JOGAR, DIFICULDADE, SAIR = 0, 1, 2   # posição de cada opção na lista

    def __init__(self, jogo):
        super().__init__(jogo)
        self.opcoes = ListaOpcoes(["Jogar", "", "Sair"], config.LARGURA // 2, 290,
                                  audio=jogo.audio)
        self._atualizar_texto_dificuldade()
        self.fundo = FundoMenu()  # fagulhas subindo sobre a floresta queimada
        jogo.audio.parar_fogo()
        jogo.audio.musica("menu")

    def _atualizar_texto_dificuldade(self):
        nome = config.DIFICULDADES[self.jogo.dificuldade]["nome"]
        self.opcoes.opcoes[self.DIFICULDADE] = f"Dificuldade: < {nome} >"

    def _mudar_dificuldade(self, passo):
        ordem = config.ORDEM_DIFICULDADES
        i = (ordem.index(self.jogo.dificuldade) + passo) % len(ordem)
        self.jogo.dificuldade = ordem[i]
        dados.salvar_dificuldade(self.jogo.dificuldade)   # lembra na próxima vez
        self._atualizar_texto_dificuldade()
        self.jogo.audio.tocar("selecionar")

    def tratar_evento(self, evento):
        # Setas para os lados mudam a dificuldade quando ela está selecionada
        if (evento.type == pygame.KEYDOWN and self.opcoes.selecionada == self.DIFICULDADE
                and evento.key in TECLAS_ESQUERDA + TECLAS_DIREITA):
            self._mudar_dificuldade(1 if evento.key in TECLAS_DIREITA else -1)
            return
        if self.opcoes.tratar_evento(evento) is None:
            return
        escolhida = self.opcoes.selecionada
        if escolhida == self.JOGAR:
            from src.campanha import novo_jogo
            self.jogo.trocar_estado(novo_jogo(self.jogo))   # começa pela introdução
        elif escolhida == self.DIFICULDADE:
            self._mudar_dificuldade(1)                      # Enter também troca
        elif escolhida == self.SAIR:
            self.jogo.sair()

    def atualizar(self, dt):
        self.fundo.atualizar(dt)

    def desenhar(self, tela):
        self.fundo.desenhar(tela)
        cx = config.LARGURA // 2
        desenhar_texto(tela, config.TITULO, 84, config.COR_BRASA, (cx, 140))
        desenhar_texto(tela, "Leve a última brasa até a Árvore-Mãe", 30,
                       config.COR_CINZA_CLARO, (cx, 200))
        self.opcoes.desenhar(tela)

        # Recorde da dificuldade escolhida
        nome = config.DIFICULDADES[self.jogo.dificuldade]["nome"]
        melhor = dados.recorde(self.jogo.dificuldade)
        if melhor:
            texto = (f"Recorde ({nome}): {dados.formatar_tempo(melhor['tempo'])}"
                     f"  -  {melhor['lenha']} lenhas")
        else:
            texto = f"Recorde ({nome}): ainda não há. Vença o jogo para marcar o seu!"
        desenhar_texto(tela, texto, 26, config.COR_CINZA_CLARO, (cx, 450))

        desenhar_texto(tela, "Setas ou W/S: escolher   Enter: confirmar   M: som   -/+: volume", 24,
                       config.COR_CINZA_CLARO, (cx, config.ALTURA - 30))
