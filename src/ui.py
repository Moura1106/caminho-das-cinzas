"""Peças de interface reaproveitadas em todas as telas: texto e lista de opções."""
import pygame

from src import config

# Guarda as fontes já criadas para não recriá-las a cada quadro.
_fontes = {}


def limpar_fontes():
    """Esquece as fontes guardadas. Necessário quando o pygame é reiniciado,
    porque fontes criadas antes do reinício deixam de funcionar."""
    _fontes.clear()


def fonte(tamanho):
    """Devolve a fonte padrão no tamanho pedido (criada uma única vez)."""
    if tamanho not in _fontes:
        _fontes[tamanho] = pygame.font.Font(None, tamanho)
    return _fontes[tamanho]


def desenhar_texto(tela, texto, tamanho, cor, centro, sombra=True):
    """Escreve um texto centralizado na posição `centro` (x, y).

    A sombra preta deslocada mantém o texto legível sobre o cenário.
    """
    superficie = fonte(tamanho).render(texto, True, cor)
    retangulo = superficie.get_rect(center=centro)
    if sombra:
        deslocamento = max(2, tamanho // 24)
        tela.blit(fonte(tamanho).render(texto, True, (0, 0, 0)),
                  retangulo.move(deslocamento, deslocamento))
    tela.blit(superficie, retangulo)


def quebrar_linhas(texto, tamanho, largura_max):
    """Divide um texto em linhas que cabem em `largura_max` pixels
    (quebra entre palavras, como um editor de texto)."""
    linhas, atual = [], ""
    for palavra in texto.split():
        teste = f"{atual} {palavra}".strip()
        if fonte(tamanho).size(teste)[0] <= largura_max:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


class ListaOpcoes:
    """Lista vertical de opções navegável pelo teclado.

    Usada no menu, na pausa e na tela de fim. Setas/W/S mudam a seleção e
    Enter/Espaço confirmam. `tratar_evento` devolve o texto da opção
    escolhida ou None se nada foi confirmado.
    """

    TECLAS_CIMA = (pygame.K_UP, pygame.K_w)
    TECLAS_BAIXO = (pygame.K_DOWN, pygame.K_s)
    TECLAS_CONFIRMAR = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)

    def __init__(self, opcoes, centro_x, topo_y, espacamento=48, audio=None):
        self.opcoes = opcoes
        self.selecionada = 0
        self.centro_x = centro_x
        self.topo_y = topo_y
        self.espacamento = espacamento
        self.audio = audio  # opcional: toca "selecionar"/"confirmar"

    def _som(self, nome):
        if self.audio:
            self.audio.tocar(nome)

    def tratar_evento(self, evento):
        if evento.type != pygame.KEYDOWN:
            return None
        if evento.key in self.TECLAS_CIMA:
            # O % faz a seleção "dar a volta": do primeiro vai para o último.
            self.selecionada = (self.selecionada - 1) % len(self.opcoes)
            self._som("selecionar")
        elif evento.key in self.TECLAS_BAIXO:
            self.selecionada = (self.selecionada + 1) % len(self.opcoes)
            self._som("selecionar")
        elif evento.key in self.TECLAS_CONFIRMAR:
            self._som("confirmar")
            return self.opcoes[self.selecionada]
        return None

    def desenhar(self, tela):
        for i, texto in enumerate(self.opcoes):
            y = self.topo_y + i * self.espacamento
            if i == self.selecionada:
                # Feedback visual: a opção selecionada fica laranja e com setas.
                desenhar_texto(tela, f"> {texto} <", 44, config.COR_BRASA, (self.centro_x, y))
            else:
                desenhar_texto(tela, texto, 38, config.COR_CINZA_CLARO, (self.centro_x, y))
