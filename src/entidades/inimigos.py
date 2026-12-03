"""Inimigos e perigos: espectro de cinza, tábua rachada, bola de cinza e o chefe.

Cada classe só cuida da PRÓPRIA lógica (andar, mudar de estado). Quem decide
o que acontece quando o jogador encosta (dano, pisão, som, partículas) é a
Fase, que conhece todos os elementos.
"""
import math
import random

import pygame

from src import config

T = config.TILE


def pisou_em_cima(jogador, alvo):
    """True se o jogador está CAINDO e os pés dele estão no topo do alvo.

    A tolerância de 16 px cobre o quanto o jogador desce num quadro
    (velocidade máxima de queda 900 px/s / 60 quadros = 15 px).
    """
    return jogador.vy > 0 and jogador.rect.bottom - alvo.top <= 16


# --------------------------------------------------------------------------

class Espectro:
    """Espírito de cinza que flutua patrulhando para lá e para cá."""
    LARGURA, ALTURA = 28, 30

    def __init__(self, centro):
        cx, cy = centro
        self.x = float(cx)
        self.y_base = cy
        self.direcao = random.choice([-1, 1])
        self.limite_esq = cx - config.PATRULHA_ESPECTRO * T
        self.limite_dir = cx + config.PATRULHA_ESPECTRO * T
        self.tempo = random.uniform(0, 6.28)   # fase da flutuação (cada um diferente)
        self.rect = pygame.Rect(0, 0, self.LARGURA, self.ALTURA)
        self.velocidade = config.VEL_ESPECTRO
        self._posicionar()

    def _posicionar(self):
        # Flutua para cima e para baixo (seno), sem sair da altura em que nasceu.
        self.rect.center = (round(self.x), round(self.y_base + math.sin(self.tempo * 3) * 4))

    def atualizar(self, dt, solidos):
        self.tempo += dt
        self.x += self.direcao * self.velocidade * dt
        self._posicionar()
        bateu = any(self.rect.colliderect(s) for s in solidos)
        if bateu or self.x < self.limite_esq or self.x > self.limite_dir:
            self.direcao *= -1                      # vira para o outro lado
            self.x += self.direcao * self.velocidade * dt * 2
            self._posicionar()


# --------------------------------------------------------------------------

class TabuaFragil:
    """Tábua rachada: treme ao ser pisada, desaba e reaparece depois."""
    FIRME, TREMENDO, CAIDA = "firme", "tremendo", "caida"

    def __init__(self, rect):
        self.rect = rect.copy()
        self.estado = self.FIRME
        self.tempo = 0.0
        self.queda_y = 0.0       # deslocamento do desenho enquanto cai
        self.vel_queda = 0.0

    @property
    def solida(self):
        return self.estado != self.CAIDA

    def pisar(self):
        """Chamado quando o jogador está em cima. True se começou a tremer agora."""
        if self.estado == self.FIRME:
            self.estado = self.TREMENDO
            self.tempo = config.TEMPO_TABUA_TREMER
            return True
        return False

    def atualizar(self, dt, rect_jogador):
        """Devolve "desabou" no quadro em que cai, "voltou" quando reaparece."""
        if self.estado == self.TREMENDO:
            self.tempo -= dt
            if self.tempo <= 0:
                self.estado = self.CAIDA
                self.tempo = config.TEMPO_TABUA_VOLTAR
                self.queda_y = self.vel_queda = 0.0
                return "desabou"
        elif self.estado == self.CAIDA:
            self.vel_queda += 1500 * dt
            self.queda_y += self.vel_queda * dt
            self.tempo -= dt
            # Só reaparece se o jogador não estiver no lugar (senão ficaria preso).
            if self.tempo <= 0 and not self.rect.colliderect(rect_jogador):
                self.estado = self.FIRME
                return "voltou"
        return None

    def deslocamento_desenho(self):
        """Tremida (antes de cair) ou queda, só para o desenho."""
        if self.estado == self.TREMENDO:
            return random.randint(-2, 2), random.randint(0, 1)
        if self.estado == self.CAIDA:
            return 0, round(self.queda_y)
        return 0, 0


# --------------------------------------------------------------------------

class BolaDeCinza:
    """Projétil que o chefe solta: cai com gravidade e se desfaz no chão."""
    TAMANHO = 16

    def __init__(self, x, y, vx=0.0):
        self.rect = pygame.Rect(0, 0, self.TAMANHO, self.TAMANHO)
        self.x, self.y = float(x), float(y)
        self.vx, self.vy = vx, 60.0
        self.ativa = True
        self.rect.center = (round(self.x), round(self.y))

    def atualizar(self, dt, solidos, altura_nivel):
        self.vy += 900 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rect.center = (round(self.x), round(self.y))
        if self.y > altura_nivel or any(self.rect.colliderect(s) for s in solidos):
            self.ativa = False


# --------------------------------------------------------------------------

class Chefe:
    """O Devorador de Cinzas: uma MÁQUINA DE ESTADOS.

        espera -> flutuar -> preparar -> mergulho -> tonto -> subir -> flutuar ...
                                                      |
                                        (pisão) atingido -> subir   (vida 0 -> derrotado)

    - flutuar: segue o jogador no alto e solta bolas de cinza;
    - preparar: tremendo, avisa que vai mergulhar (dá tempo de fugir);
    - mergulho: desce rápido até o chão;
    - tonto: fica no chão, VULNERÁVEL a um pisão na cabeça;
    - a cada acerto fica mais rápido (dificuldade cresce durante a luta).
    """
    LARGURA, ALTURA = 76, 64
    ESPERA, FLUTUAR, PREPARAR, MERGULHO, TONTO, SUBIR, DERROTADO = (
        "espera", "flutuar", "preparar", "mergulho", "tonto", "subir", "derrotado")

    TEMPO_FLUTUAR = 2.8
    TEMPO_PREPARAR = 0.7
    TEMPO_TONTO = 1.9
    VEL_SEGUIR = 130
    VEL_MERGULHO = 760
    VEL_SUBIR = 220
    INTERVALO_TIRO = 1.0
    TEMPO_SUMIR = 1.5

    def __init__(self, centro, chao_y, arena):
        self.x, self.y = float(centro[0]), float(centro[1])
        self.chao_y = chao_y
        self.altura_voo = chao_y - 200        # centro do chefe quando flutua
        self.arena = arena                    # (x mínimo, x máximo) por onde anda
        self.vida = config.VIDA_CHEFE
        self.ritmo = 1.0                      # aumenta a cada acerto
        self.estado = self.ESPERA
        self.tempo_estado = 0.0
        self.tempo_tiro = self.INTERVALO_TIRO
        self.tempo_flash = 0.0                # pisca branco ao ser atingido
        self.tempo = 0.0
        self.rect = pygame.Rect(0, 0, self.LARGURA, self.ALTURA)
        self._posicionar()

    def _posicionar(self):
        self.rect.center = (round(self.x), round(self.y))

    @property
    def ativo(self):
        return self.estado not in (self.ESPERA, self.DERROTADO)

    @property
    def vulneravel(self):
        return self.estado == self.TONTO

    @property
    def perigoso(self):
        """Encostar machuca? (no chão tonto ou derrotado, não)."""
        return self.ativo and not self.vulneravel

    @property
    def sumiu(self):
        return self.estado == self.DERROTADO and self.tempo_estado <= 0

    def _mudar(self, estado, tempo=0.0):
        self.estado = estado
        self.tempo_estado = tempo

    def atualizar(self, dt, jogador):
        """Avança a máquina de estados. Devolve uma lista de EVENTOS
        (ex.: "ativou", "rugido", ("tiro", x, y), "impacto") para a Fase
        transformar em som, partículas e projéteis."""
        eventos = []
        self.tempo += dt
        self.tempo_flash = max(0.0, self.tempo_flash - dt)
        self.tempo_estado -= dt * (self.ritmo if self.estado != self.DERROTADO else 1)

        if self.estado == self.ESPERA:
            self.y = self.altura_voo + math.sin(self.tempo * 2) * 6
            if jogador.rect.centerx > self.arena[0]:
                self._mudar(self.FLUTUAR, self.TEMPO_FLUTUAR)
                eventos.append("ativou")

        elif self.estado == self.FLUTUAR:
            # Segue o jogador pelo alto (sem sair da arena)
            alvo_x = max(self.arena[0], min(jogador.rect.centerx, self.arena[1]))
            passo = self.VEL_SEGUIR * self.ritmo * dt
            self.x += max(-passo, min(passo, alvo_x - self.x))
            self.y += (self.altura_voo + math.sin(self.tempo * 3) * 8 - self.y) * min(1, 4 * dt)
            self.tempo_tiro -= dt * self.ritmo
            if self.tempo_tiro <= 0:
                self.tempo_tiro = self.INTERVALO_TIRO
                eventos.append(("tiro", self.rect.centerx, self.rect.bottom))
            if self.tempo_estado <= 0:
                self._mudar(self.PREPARAR, self.TEMPO_PREPARAR)
                eventos.append("rugido")

        elif self.estado == self.PREPARAR:
            if self.tempo_estado <= 0:
                self._mudar(self.MERGULHO)

        elif self.estado == self.MERGULHO:
            self.y += self.VEL_MERGULHO * dt
            if self.y + self.ALTURA / 2 >= self.chao_y:
                self.y = self.chao_y - self.ALTURA / 2
                self._mudar(self.TONTO, self.TEMPO_TONTO)
                eventos.append("impacto")

        elif self.estado == self.TONTO:
            if self.tempo_estado <= 0:
                self._mudar(self.SUBIR)

        elif self.estado == self.SUBIR:
            self.y -= self.VEL_SUBIR * self.ritmo * dt
            if self.y <= self.altura_voo:
                self.y = self.altura_voo
                self._mudar(self.FLUTUAR, self.TEMPO_FLUTUAR)

        self._posicionar()
        return eventos

    def atingir(self):
        """Pisão na cabeça. Devolve "derrotado", "atingido" ou None (se imune)."""
        if not self.vulneravel:
            return None
        self.vida -= 1
        self.tempo_flash = 0.4
        if self.vida <= 0:
            self._mudar(self.DERROTADO, self.TEMPO_SUMIR)
            return "derrotado"
        self.ritmo *= 1.25
        self._mudar(self.SUBIR)
        return "atingido"

    def tremida(self):
        """Deslocamento do desenho: treme ao se preparar para mergulhar."""
        if self.estado == self.PREPARAR:
            return random.randint(-3, 3), random.randint(-2, 2)
        return 0, 0
