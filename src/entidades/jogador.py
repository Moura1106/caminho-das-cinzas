"""O guardião: movimento, pulo e colisão com o cenário."""
from dataclasses import dataclass

import pygame

from src import config


@dataclass
class Controle:
    """O que o jogador está apertando neste quadro.

    Separar a entrada da física deixa o Jogador testável: os testes montam um
    Controle à mão, sem precisar de teclado de verdade.
    """
    esquerda: bool = False
    direita: bool = False
    pulo_segurado: bool = False


def aproximar(valor, alvo, passo):
    """Move `valor` em direção a `alvo` sem passar dele."""
    if valor < alvo:
        return min(valor + passo, alvo)
    return max(valor - passo, alvo)


class Jogador:
    def __init__(self, posicao):
        # Posição guardada em float (precisão) e espelhada num Rect (colisão).
        self.x, self.y = float(posicao[0]), float(posicao[1])
        self.rect = pygame.Rect(round(self.x), round(self.y),
                                config.LARGURA_JOGADOR, config.ALTURA_JOGADOR)
        self.vx = 0.0
        self.vy = 0.0
        self.no_chao = False
        self.olhando_direita = True
        self.brasa = float(config.BRASA_MAX)

        # Cronômetros que deixam o pulo "justo" (ver docs/etapa2).
        self.tempo_coyote = 0.0   # tempo restante para ainda poder pular após sair da beirada
        self.tempo_buffer = 0.0   # tempo restante de um aperto de pulo "guardado"

        # Animação (etapa 3)
        self.tempo_animacao = 0.0
        self.tempo_piscar = 0.0   # > 0: acabou de levar dano e está piscando

        # "Avisos" do último quadro, lidos pela Fase para criar partículas.
        self.pulou = False
        self.aterrissou = False
        self.vel_aterrissagem = 0.0

    # ----- entrada -----

    def pedir_pulo(self):
        """Chamado no momento em que a tecla de pulo é apertada."""
        self.tempo_buffer = config.TEMPO_BUFFER_PULO

    # ----- atualização -----

    def atualizar(self, dt, controle, solidos, largura_nivel):
        self.pulou = self.aterrissou = False
        estava_no_chao = self.no_chao
        vy_antes = self.vy

        self._movimento_horizontal(dt, controle)
        self._pulo_e_gravidade(dt, controle)

        # Move e resolve colisões UM EIXO POR VEZ: primeiro x, depois y.
        # Assim sabemos de que lado bateu (parede ou chão/teto).
        self._mover_x(self.vx * dt, solidos, largura_nivel)
        self._mover_y(self.vy * dt, solidos)

        if self.no_chao and not estava_no_chao:
            self.aterrissou = True
            self.vel_aterrissagem = vy_antes

        self._atualizar_animacao(dt)

    # ----- animação -----

    def _atualizar_animacao(self, dt):
        self.tempo_piscar = max(0.0, self.tempo_piscar - dt)
        # Anda o "relógio" da animação proporcional à velocidade: devagar = passos lentos.
        if self.no_chao and abs(self.vx) > 20:
            self.tempo_animacao += dt * abs(self.vx) / config.VEL_ANDAR
        else:
            self.tempo_animacao = 0.0

    QUADROS_POR_SEG = 10

    def animacao(self):
        """Qual animação e qual quadro mostrar agora: (nome, índice)."""
        if not self.no_chao:
            return ("pulo" if self.vy < 0 else "queda"), 0
        if abs(self.vx) > 20:
            return "andar", int(self.tempo_animacao * self.QUADROS_POR_SEG) % 4
        return "parado", 0

    def visivel(self):
        """Piscando após dano: some e aparece a cada 0,1 s."""
        return self.tempo_piscar <= 0 or int(self.tempo_piscar * 10) % 2 == 0

    @property
    def posicao_brasa(self):
        """Onde fica a brasa que o guardião carrega (na mão da frente)."""
        lado = 1 if self.olhando_direita else -1
        return self.rect.centerx + lado * 13, self.rect.top + 21

    def _movimento_horizontal(self, dt, controle):
        direcao = controle.direita - controle.esquerda  # -1, 0 ou 1
        if direcao:
            self.olhando_direita = direcao > 0
            acel = config.ACEL_CHAO if self.no_chao else config.ACEL_AR
            self.vx = aproximar(self.vx, direcao * config.VEL_ANDAR, acel * dt)
        else:
            self.vx = aproximar(self.vx, 0, config.ATRITO * dt)

    def _pulo_e_gravidade(self, dt, controle):
        # Coyote time: recarrega enquanto pisa no chão e se esgota no ar.
        if self.no_chao:
            self.tempo_coyote = config.TEMPO_COYOTE
        else:
            self.tempo_coyote -= dt
        self.tempo_buffer -= dt

        # Pula se houver um pedido recente E (estiver no chão OU saiu dele há pouco).
        if self.tempo_buffer > 0 and self.tempo_coyote > 0:
            self.vy = -config.VEL_PULO
            self.no_chao = False
            self.pulou = True
            self.tempo_buffer = 0
            self.tempo_coyote = 0

        # Pulo variável: soltar a tecla durante a subida corta o pulo.
        if not controle.pulo_segurado and self.vy < -config.VEL_CORTE_PULO:
            self.vy = -config.VEL_CORTE_PULO

        self.vy = min(self.vy + config.GRAVIDADE * dt, config.VEL_QUEDA_MAX)

    def _mover_x(self, dx, solidos, largura_nivel):
        self.x += dx
        # Não deixa sair pelas laterais do mapa.
        self.x = max(0, min(self.x, largura_nivel - self.rect.width))
        self.rect.x = round(self.x)
        for bloco in solidos:
            if self.rect.colliderect(bloco):
                if dx > 0:
                    self.rect.right = bloco.left   # bateu andando para a direita
                elif dx < 0:
                    self.rect.left = bloco.right   # bateu andando para a esquerda
                self.x = self.rect.x
                self.vx = 0

    def _mover_y(self, dy, solidos):
        self.y += dy
        self.rect.y = round(self.y)
        self.no_chao = False
        for bloco in solidos:
            if self.rect.colliderect(bloco):
                if dy > 0:
                    self.rect.bottom = bloco.top   # caiu em cima do bloco
                    self.no_chao = True
                elif dy < 0:
                    self.rect.top = bloco.bottom   # bateu a cabeça
                self.y = self.rect.y
                self.vy = 0

    def reposicionar(self, posicao):
        """Coloca o jogador num ponto, parado (usado após cair num buraco)."""
        self.x, self.y = float(posicao[0]), float(posicao[1])
        self.rect.topleft = (round(self.x), round(self.y))
        self.vx = self.vy = 0.0

    @property
    def invulneravel(self):
        """Logo após um dano, fica piscando e não leva outro (evita "dano em
        cadeia" ao encostar num inimigo por vários quadros seguidos)."""
        return self.tempo_piscar > 0

    def levar_dano(self, quantidade, origem_x=None):
        """Perde brasa e pisca. Se `origem_x` for dado (inimigo), é empurrado
        para o lado oposto, para sair de perto do perigo."""
        self.brasa -= quantidade
        self.tempo_piscar = config.TEMPO_INVULNERAVEL
        if origem_x is not None:
            lado = 1 if self.rect.centerx >= origem_x else -1
            self.vx = lado * config.EMPURRAO
            self.vy = -config.EMPURRAO
            self.no_chao = False

    def quicar(self):
        """Quique ao pisar num inimigo."""
        self.vy = -config.VEL_PISAO
        self.no_chao = False
