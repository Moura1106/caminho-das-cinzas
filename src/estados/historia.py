"""Tela de história: quadros de texto (introdução, abertura de fase, epílogo).

O texto aparece letra por letra ("máquina de escrever").
- Enter/Espaço: se o texto ainda está aparecendo, mostra tudo de uma vez;
  se já apareceu, vai para o próximo quadro.
- ESC: pula a história inteira.
"""
import pygame

from src import config
from src.cenario import FundoMenu
from src.estados.base import Estado
from src.ui import desenhar_texto, fonte, quebrar_linhas

TECLAS_AVANCAR = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
LETRAS_POR_SEGUNDO = 45
LARGURA_TEXTO = 760


class Historia(Estado):
    def __init__(self, jogo, quadros, ao_terminar):
        """quadros: lista de dicionários com "titulo", "texto" e, opcionais,
        "dica" e "tema" (cenário de fundo). ao_terminar: função que devolve
        o estado seguinte."""
        super().__init__(jogo)
        self.quadros = quadros
        self.ao_terminar = ao_terminar
        self.indice = 0
        self.tempo = 0.0
        self._fundos = {}   # um fundo por tema, criado só quando precisa
        jogo.audio.parar_fogo()
        jogo.audio.musica("menu")

    @property
    def quadro(self):
        return self.quadros[self.indice]

    @property
    def letras_visiveis(self):
        return int(self.tempo * LETRAS_POR_SEGUNDO)

    @property
    def texto_completo(self):
        return self.letras_visiveis >= len(self.quadro["texto"])

    def _fundo(self):
        tema = self.quadro.get("tema", "floresta")
        if tema not in self._fundos:
            cores = ((170, 230, 120), (50, 130, 60)) if tema == "arvore" else ((255, 200, 90), (200, 50, 20))
            self._fundos[tema] = FundoMenu(*cores, tema=tema)
        return self._fundos[tema]

    def _encerrar(self):
        self.jogo.trocar_estado(self.ao_terminar())

    def tratar_evento(self, evento):
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key == pygame.K_ESCAPE:
            self.jogo.audio.tocar("confirmar")
            self._encerrar()
        elif evento.key in TECLAS_AVANCAR:
            if not self.texto_completo:
                self.tempo = len(self.quadro["texto"]) / LETRAS_POR_SEGUNDO  # mostra tudo
            elif self.indice + 1 < len(self.quadros):
                self.jogo.audio.tocar("selecionar")
                self.indice += 1
                self.tempo = 0.0
            else:
                self.jogo.audio.tocar("confirmar")
                self._encerrar()

    def atualizar(self, dt):
        self.tempo += dt
        self._fundo().atualizar(dt)

    def desenhar(self, tela):
        self._fundo().desenhar(tela)
        cx = config.LARGURA // 2
        q = self.quadro
        desenhar_texto(tela, q["titulo"], 60, config.COR_BRASA, (cx, 110))

        # Texto com efeito máquina de escrever, quebrado em linhas
        visivel = q["texto"][:self.letras_visiveis]
        linhas_completas = quebrar_linhas(q["texto"], 36, LARGURA_TEXTO)
        restante = len(visivel)
        y = 200
        for linha in linhas_completas:  # mantém a posição das linhas fixa enquanto digita
            pedaco = linha[:max(0, restante)]
            restante -= len(linha) + 1
            sup = fonte(36).render(pedaco, True, config.COR_TEXTO)
            x = cx - fonte(36).size(linha)[0] // 2
            tela.blit(fonte(36).render(pedaco, True, (0, 0, 0)), (x + 2, y + 2))
            tela.blit(sup, (x, y))
            y += 44

        if q.get("dica") and self.texto_completo:
            caixa = pygame.Rect(0, 0, 820, 48)
            caixa.center = (cx, 410)
            fundo = pygame.Surface(caixa.size, pygame.SRCALPHA)
            pygame.draw.rect(fundo, (0, 0, 0, 170), fundo.get_rect(), border_radius=10)
            tela.blit(fundo, caixa)
            pygame.draw.rect(tela, config.COR_BRASA, caixa, 2, border_radius=10)
            desenhar_texto(tela, "Dica: " + q["dica"], 26, config.COR_BRASA, caixa.center)

        # Bolinhas: em qual quadro está
        n = len(self.quadros)
        if n > 1:
            for i in range(n):
                cor = config.COR_BRASA if i == self.indice else config.COR_CINZA
                pygame.draw.circle(tela, cor, (cx - (n - 1) * 12 + i * 24, 470), 5)
        desenhar_texto(tela, "Enter: continuar     ESC: pular", 24, config.COR_CINZA_CLARO,
                       (cx, config.ALTURA - 30))
