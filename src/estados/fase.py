"""Partida: junta jogador, mapa, inimigos, câmera, regras, efeitos e HUD.

Regras:
- A brasa apaga aos poucos (é a vida E o tempo ao mesmo tempo); cada fase
  gasta mais rápido que a anterior.
- Cada lenha coletada reaviva a brasa.
- Cair num buraco ou na lava custa brasa e o guardião volta ao último chão firme.
- Espectros e o chefe drenam brasa ao encostar; pular na cabeça deles é o ataque.
- Brasa zerada = derrota. Chegar ao fim do mapa = fase vencida
  (na fase 4, só depois de vencer o Devorador de Cinzas).
"""
import math
import random

import pygame

from src import campanha as fluxo
from src import config, sprites
from src.camera import Camera
from src.campanha import Campanha
from src.cenario import Cenario, Iluminacao
from src.entidades.inimigos import BolaDeCinza, Chefe, Espectro, TabuaFragil, pisou_em_cima
from src.entidades.jogador import Controle, Jogador
from src.estados.base import Estado
from src.fases import FASES, Nivel
from src.hud import desenhar_hud
from src.particulas import SistemaParticulas

TECLAS_PAUSA = (pygame.K_ESCAPE, pygame.K_p)
TECLAS_PULO = (pygame.K_SPACE, pygame.K_w, pygame.K_UP)
TECLAS_ESQUERDA = (pygame.K_a, pygame.K_LEFT)
TECLAS_DIREITA = (pygame.K_d, pygame.K_RIGHT)

T = config.TILE

# Cores dos efeitos
AMARELO_FOGO = (255, 220, 120)
VERMELHO_FOGO = (180, 40, 20)
CINZA_POEIRA = (150, 142, 140)
CINZA_ESCURO = (70, 64, 66)
MADEIRA = (140, 104, 70)


def alguma_apertada(teclas, lista):
    return any(teclas[k] for k in lista)


class Fase(Estado):
    def __init__(self, jogo, indice=0, campanha=None):
        super().__init__(jogo)
        self.indice = indice
        # Progresso ao COMEÇAR esta fase (usado para "tentar de novo" e somar o total)
        self.campanha = campanha or Campanha(indice)
        self.nivel = Nivel(FASES[indice])
        self.jogador = Jogador(self.nivel.inicio)
        self.ponto_seguro = self.nivel.inicio   # onde volta após cair num buraco/lava
        self.lenhas = list(self.nivel.lenhas)   # cópia: as coletadas são removidas
        self.lenha_total = len(self.lenhas)
        self.lenha_coletada = 0
        self.espectros_dissipados = 0
        self.tempo = 0.0
        self.terminou = False
        self.camera = Camera(self.nivel.largura)
        self.camera.centralizar(self.jogador.rect)

        # Inimigos e perigos (etapa 5)
        self.espectros = [Espectro(pos) for pos in self.nivel.espectros]
        self.tabuas = [TabuaFragil(r) for r in self.nivel.frageis]
        self.projeteis = []
        self.chefe = None
        if self.nivel.chefe:
            cx = self.nivel.chefe[0]
            chao_y = self.nivel.altura - 2 * T
            self.chefe = Chefe(self.nivel.chefe, chao_y, arena=(cx - 13 * T, cx + 15 * T))

        # Visual
        self.cenario = Cenario(self.nivel.largura, semente=indice + 1, tema=self.nivel.tema)
        self.iluminacao = Iluminacao(self.nivel.tema)
        self.particulas = SistemaParticulas()
        self.acumulado_fagulhas = 0.0

        # Som: música tensa + crepitar da brasa em loop
        self.audio = jogo.audio
        self.audio.musica("fase")
        self.audio.iniciar_fogo()

    def nova_tentativa(self):
        """A mesma fase, do começo (usado por "Reiniciar" e "Tentar de novo")."""
        return Fase(self.jogo, self.indice, self.campanha)

    @property
    def objetivo_liberado(self):
        """Na fase do chefe, a Árvore-Mãe só aceita a brasa depois da vitória."""
        return self.chefe is None or self.chefe.estado == Chefe.DERROTADO

    # ----- entrada -----

    def tratar_evento(self, evento):
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key in TECLAS_PAUSA:
            from src.estados.pausa import Pausa
            self.jogo.empilhar(Pausa(self.jogo))
        elif evento.key in TECLAS_PULO:
            # O pulo é um EVENTO (momento do aperto), não "tecla segurada":
            # segurar a tecla não deve fazer o guardião pular sem parar.
            self.jogador.pedir_pulo()

    def ler_controle(self):
        """Lê as teclas seguradas agora. Os testes substituem este método."""
        teclas = pygame.key.get_pressed()
        return Controle(
            esquerda=alguma_apertada(teclas, TECLAS_ESQUERDA),
            direita=alguma_apertada(teclas, TECLAS_DIREITA),
            pulo_segurado=alguma_apertada(teclas, TECLAS_PULO),
        )

    # ----- regras -----

    def solidos_atuais(self):
        """Blocos fixos + tábuas que ainda não caíram."""
        return self.nivel.retangulos_solidos + [t.rect for t in self.tabuas if t.solida]

    def atualizar(self, dt):
        self.tempo += dt
        jogador = self.jogador
        jogador.atualizar(dt, self.ler_controle(), self.solidos_atuais(), self.nivel.largura)

        pes = pygame.Rect(jogador.rect.left, jogador.rect.bottom, jogador.rect.width, 2)
        # Ponto seguro só em chão FIXO (se fosse numa tábua, ela poderia ter caído).
        if jogador.no_chao and pes.collidelist(self.nivel.retangulos_solidos) != -1:
            self.ponto_seguro = jogador.rect.topleft

        self._atualizar_tabuas(dt, pes)
        self._verificar_queda_e_lava()
        self._atualizar_espectros(dt)
        self._atualizar_chefe(dt)
        self._atualizar_projeteis(dt)

        # A brasa apaga com o tempo (mais rápido a cada fase e na dificuldade maior).
        jogador.brasa -= self.nivel.gasto_brasa * self.campanha.ajustes["gasto"] * dt
        self._coletar_lenha()

        self._efeitos_de_movimento(dt)
        # O crepitar acompanha a força da brasa: o som também "apaga".
        self.audio.volume_fogo(jogador.brasa / config.BRASA_MAX)
        self.particulas.atualizar(dt)
        self.cenario.atualizar(dt)
        self.camera.atualizar(dt, jogador.rect)

        if jogador.brasa <= 0:
            jogador.brasa = 0
            self.terminar(venceu=False)
        elif self.objetivo_liberado and jogador.rect.colliderect(self.nivel.objetivo):
            self.terminar(venceu=True)

    def _dano(self, base):
        """Dano ajustado pela dificuldade escolhida."""
        return base * self.campanha.ajustes["dano"]

    def _voltar_ao_chao_firme(self, dano):
        j = self.jogador
        j.levar_dano(self._dano(dano))
        j.reposicionar(self.ponto_seguro)
        self.camera.tremer(9)
        self.audio.tocar("dano")
        # A brasa "engasga": soltando fumaça escura ao voltar
        x, y = j.posicao_brasa
        self.particulas.emitir(x, y, 25, CINZA_POEIRA, CINZA_ESCURO, vel=(40, 140),
                               vida=(0.5, 1.0), tamanho=(3, 6), gravidade=-60)

    def _verificar_queda_e_lava(self):
        j = self.jogador
        if j.rect.top > self.nivel.altura:
            self._voltar_ao_chao_firme(config.BRASA_PERDA_QUEDA)
            return
        # Lava: a área perigosa começa um pouco abaixo da superfície (onda)
        for lava in self.nivel.lava:
            if j.rect.colliderect(lava.move(0, 8)):
                self.particulas.emitir(j.rect.centerx, lava.top + 8, 30, AMARELO_FOGO,
                                       VERMELHO_FOGO, vel=(60, 200), angulo=(30, 150),
                                       vida=(0.3, 0.8), gravidade=300)
                self._voltar_ao_chao_firme(config.DANO_LAVA)
                return

    def _atualizar_tabuas(self, dt, pes):
        for tabua in self.tabuas:
            if self.jogador.no_chao and tabua.solida and pes.colliderect(tabua.rect):
                if tabua.pisar():
                    self.audio.tocar("desabar")
            if tabua.atualizar(dt, self.jogador.rect) == "desabou":
                self.particulas.emitir(tabua.rect.centerx, tabua.rect.centery, 14, MADEIRA,
                                       CINZA_ESCURO, vel=(30, 120), vida=(0.4, 0.8),
                                       tamanho=(2, 5), gravidade=500)

    def _dano_de_inimigo(self, quantidade, origem_x):
        self.jogador.levar_dano(self._dano(quantidade), origem_x)
        self.camera.tremer(6)
        self.audio.tocar("dano")

    def _atualizar_espectros(self, dt):
        j = self.jogador
        for espectro in self.espectros[:]:
            espectro.atualizar(dt, self.nivel.retangulos_solidos)
            if not j.rect.colliderect(espectro.rect):
                continue
            if pisou_em_cima(j, espectro.rect):
                # Pisão: o espectro se desfaz em cinza e o guardião quica
                self.espectros.remove(espectro)
                self.espectros_dissipados += 1
                j.quicar()
                self.audio.tocar("pisao")
                self.particulas.emitir(*espectro.rect.center, 30, CINZA_POEIRA, CINZA_ESCURO,
                                       vel=(40, 160), vida=(0.4, 0.9), tamanho=(2, 5),
                                       gravidade=-30)
            elif not j.invulneravel:
                self._dano_de_inimigo(config.DANO_ESPECTRO, espectro.rect.centerx)

    def _atualizar_chefe(self, dt):
        chefe = self.chefe
        if chefe is None or chefe.sumiu:
            return
        for evento in chefe.atualizar(dt, self.jogador):
            if evento == "ativou":
                self.audio.musica("chefe")
                self.audio.tocar("rugido")
                self.jogo.mostrar_aviso("O Devorador de Cinzas desperta!")
            elif evento == "rugido":
                self.audio.tocar("rugido")
            elif evento == "impacto":
                self.camera.tremer(10)
                self.audio.tocar("impacto")
                for lado in ((150, 180), (0, 30)):
                    self.particulas.emitir(chefe.rect.centerx, chefe.rect.bottom, 18, CINZA_POEIRA,
                                           CINZA_ESCURO, vel=(80, 260), angulo=lado,
                                           vida=(0.4, 0.9), tamanho=(3, 6), gravidade=200)
            elif evento[0] == "tiro":
                _, x, y = evento
                self.projeteis.append(BolaDeCinza(x, y, vx=random.uniform(-70, 70)))

        j = self.jogador
        if not (chefe.ativo and j.rect.colliderect(chefe.rect)):
            return
        if chefe.vulneravel and pisou_em_cima(j, chefe.rect):
            resultado = chefe.atingir()
            j.quicar()
            self.camera.tremer(8)
            self.particulas.emitir(chefe.rect.centerx, chefe.rect.top, 40, AMARELO_FOGO,
                                   CINZA_ESCURO, vel=(80, 260), vida=(0.4, 1.0), tamanho=(2, 5))
            if resultado == "derrotado":
                self.audio.tocar("chefe_derrota")
                self.audio.musica("menu")   # paz: a música calma volta
                self.jogo.mostrar_aviso("A Árvore-Mãe aguarda a brasa!")
                self.particulas.emitir(*chefe.rect.center, 120, CINZA_POEIRA, CINZA_ESCURO,
                                       vel=(60, 300), vida=(0.8, 1.8), tamanho=(3, 7),
                                       gravidade=-40)
            else:
                self.audio.tocar("chefe_dano")
                self._soltar_lenha(chefe.rect.centerx)
        elif chefe.perigoso and not j.invulneravel:
            self._dano_de_inimigo(config.DANO_CHEFE, chefe.rect.centerx)

    def _soltar_lenha(self, x):
        """A cada acerto, o chefe deixa cair uma lenha (ajuda a luta a durar)."""
        lado = random.choice([-1, 1])
        x = max(self.chefe.arena[0], min(self.chefe.arena[1], x + lado * 3 * T))
        self.lenhas.append(pygame.Rect(x, self.chefe.chao_y - 50, 20, 16))
        self.lenha_total += 1

    def _atualizar_projeteis(self, dt):
        j = self.jogador
        for bola in self.projeteis[:]:
            bola.atualizar(dt, self.nivel.retangulos_solidos, self.nivel.altura)
            acertou = bola.ativa and j.rect.colliderect(bola.rect) and not j.invulneravel
            if acertou:
                self._dano_de_inimigo(config.DANO_PROJETIL, bola.rect.centerx)
            if acertou or not bola.ativa:
                self.projeteis.remove(bola)
                self.particulas.emitir(*bola.rect.center, 10, CINZA_POEIRA, CINZA_ESCURO,
                                       vel=(30, 120), vida=(0.3, 0.6), gravidade=200)

    def _coletar_lenha(self):
        j = self.jogador
        # Percorre uma cópia porque removemos da lista original.
        for lenha in self.lenhas[:]:
            if j.rect.colliderect(lenha):
                self.lenhas.remove(lenha)
                self.lenha_coletada += 1
                j.brasa = min(config.BRASA_MAX, j.brasa + config.BRASA_POR_LENHA)
                self.audio.tocar("lenha")
                # Feedback: explosão de faíscas no lugar da lenha
                self.particulas.emitir(lenha.centerx, lenha.centery, 22, AMARELO_FOGO,
                                       VERMELHO_FOGO, vel=(80, 220), vida=(0.3, 0.7),
                                       tamanho=(2, 4), gravidade=400)

    def _efeitos_de_movimento(self, dt):
        j = self.jogador
        pe_esq, pe_dir = (j.rect.left + 4, j.rect.bottom), (j.rect.right - 4, j.rect.bottom)

        if j.pulou:  # poeira ao sair do chão
            self.audio.tocar("pulo")
            self.particulas.emitir(j.rect.centerx, j.rect.bottom, 6, CINZA_POEIRA, CINZA_ESCURO,
                                   vel=(20, 70), angulo=(20, 160), vida=(0.2, 0.4))
        if j.aterrissou and j.vel_aterrissagem > 350:  # nuvem de cinza ao pousar
            self.audio.tocar("pouso")
            for pe, ang in ((pe_esq, (150, 180)), (pe_dir, (0, 30))):
                self.particulas.emitir(*pe, 5, CINZA_POEIRA, CINZA_ESCURO,
                                       vel=(40, 110), angulo=ang, vida=(0.25, 0.5))

        # Fagulhas contínuas da brasa: quanto mais forte a brasa, mais fagulhas.
        self.acumulado_fagulhas += dt * (4 + 16 * j.brasa / config.BRASA_MAX)
        while self.acumulado_fagulhas >= 1:
            self.acumulado_fagulhas -= 1
            x, y = j.posicao_brasa
            self.particulas.emitir(x, y - 3, 1, AMARELO_FOGO, VERMELHO_FOGO, vel=(20, 70),
                                   angulo=(60, 120), vida=(0.4, 1.0), tamanho=(1, 3),
                                   gravidade=-40)

    def terminar(self, venceu):
        if self.terminou:   # evita trocar de tela duas vezes no mesmo quadro
            return
        self.terminou = True
        if venceu:
            self.audio.tocar("vitoria")   # comemoração ao vencer cada fase
            self.jogo.trocar_estado(fluxo.fase_concluida(self.jogo, self))
        else:
            self.jogo.trocar_estado(fluxo.fase_perdida(self.jogo, self))

    # ----- desenho -----

    def desenhar(self, tela):
        cam = self.camera
        self.cenario.desenhar_fundo(tela, cam.x)
        area_visivel = pygame.Rect(cam.desloc_x - T, 0, config.LARGURA + 2 * T, config.ALTURA)

        # Blocos fixos (só os visíveis)
        tema = self.nivel.tema
        for bloco, tipo in self.nivel.solidos:
            if not bloco.colliderect(area_visivel):
                continue
            r = cam.aplicar(bloco)
            if tipo == "#":
                variante = (bloco.x // T * 7 + bloco.y // T) % 4
                tela.blit(sprites.bloco_rocha(self.nivel.topo_exposto(bloco), variante, tema), r)
            else:
                tela.blit(sprites.prancha(), r)

        # Tábuas rachadas (tremem antes de cair)
        img_tabua = sprites.prancha_rachada()
        for tabua in self.tabuas:
            if tabua.rect.colliderect(area_visivel):
                dx, dy = tabua.deslocamento_desenho()
                if dy < config.ALTURA:
                    tela.blit(img_tabua, cam.aplicar(tabua.rect).move(dx, dy))

        self._desenhar_objetivo(tela)

        # Lenhas flutuando (seno) com um brilho quente
        img_lenha = sprites.lenha()
        luz_lenha = sprites.brilho(22, (90, 45, 10))
        for lenha in self.lenhas:
            r = cam.aplicar(lenha).move(0, round(math.sin(self.tempo * 3 + lenha.x) * 3))
            tela.blit(luz_lenha, luz_lenha.get_rect(center=r.center),
                      special_flags=pygame.BLEND_RGB_ADD)
            tela.blit(img_lenha, r)

        # Espectros (corpo)
        quadro_esp = int(self.tempo * 5) % 2
        for esp in self.espectros:
            if esp.rect.colliderect(area_visivel):
                tela.blit(sprites.espectro()[esp.direcao > 0][quadro_esp], cam.aplicar(esp.rect))

        # Guardião
        j = self.jogador
        if j.visivel():
            nome, indice = j.animacao()
            quadro = sprites.guardiao()[nome][j.olhando_direita][indice]
            tela.blit(quadro, cam.aplicar(j.rect))

        self.particulas.desenhar(tela, cam.desloc_x, cam.desloc_y)
        self.cenario.desenhar_frente(tela, cam.x)

        # Escuridão (cresce conforme a brasa apaga) com luz em volta da brasa
        bx, by = j.posicao_brasa
        centro_tela = (bx - cam.desloc_x, by - cam.desloc_y)
        self.iluminacao.desenhar(tela, centro_tela, j.brasa)

        # --- Depois da escuridão: o que precisa ficar SEMPRE visível ---
        self._desenhar_lava(tela, area_visivel)
        self._desenhar_olhos_dos_espectros(tela, area_visivel)
        self._desenhar_chefe_e_projeteis(tela)

        # A brasa por cima da escuridão: brilho aditivo + núcleo que tremula
        if j.visivel():
            luz = sprites.brilho(34, (150, 70, 20))
            tela.blit(luz, luz.get_rect(center=centro_tela), special_flags=pygame.BLEND_RGB_ADD)
            raio = 4 + round(math.sin(self.tempo * 18) * 0.8 + 0.5)
            pygame.draw.circle(tela, config.COR_BRASA, centro_tela, raio)
            pygame.draw.circle(tela, AMARELO_FOGO, centro_tela, max(1, raio - 2))

        desenhar_hud(tela, self)

    def _desenhar_objetivo(self, tela):
        obj = self.camera.aplicar(self.nivel.objetivo)
        if self.nivel.tema == "arvore":
            arvore = sprites.arvore_mae(self.objetivo_liberado)
            tela.blit(arvore, arvore.get_rect(midbottom=obj.midbottom))
        else:
            arco = sprites.arco()
            tela.blit(arco, arco.get_rect(midbottom=obj.midbottom))

    def _desenhar_lava(self, tela, area_visivel):
        quadro = int(self.tempo * 8) % sprites.QUADROS_LAVA
        luz = sprites.brilho(30, (110, 40, 10))
        ocupados = {(r.x, r.y) for r in self.nivel.lava}
        for lava in self.nivel.lava:
            if not lava.colliderect(area_visivel):
                continue
            topo = (lava.x, lava.y - T) not in ocupados
            r = self.camera.aplicar(lava)
            tela.blit(sprites.lava(topo, quadro, lava.x // T), r)
            if topo:  # a lava ilumina em volta
                tela.blit(luz, luz.get_rect(center=r.midtop), special_flags=pygame.BLEND_RGB_ADD)

    def _desenhar_olhos_dos_espectros(self, tela, area_visivel):
        """Os olhos brilham no escuro: dá para ver o perigo chegando."""
        luz = sprites.brilho(8, (170, 70, 20))
        largura = Espectro.LARGURA
        for esp in self.espectros:
            if not esp.rect.colliderect(area_visivel):
                continue
            r = self.camera.aplicar(esp.rect)
            for ox, oy in sprites.OLHOS_ESPECTRO:
                x = r.x + (ox if esp.direcao > 0 else largura - ox)
                tela.blit(luz, luz.get_rect(center=(x, r.y + oy)), special_flags=pygame.BLEND_RGB_ADD)

    def _desenhar_chefe_e_projeteis(self, tela):
        cam = self.camera
        chefe = self.chefe
        if chefe and not chefe.sumiu:
            alfa = 255
            if chefe.estado == Chefe.DERROTADO:
                alfa = int(255 * max(0.0, chefe.tempo_estado / Chefe.TEMPO_SUMIR))
            img = sprites.chefe(chefe.tempo, chefe.vulneravel, chefe.tempo_flash, alfa)
            dx, dy = chefe.tremida()
            r = cam.aplicar(chefe.rect)
            tela.blit(img, img.get_rect(midbottom=(r.centerx + dx, r.bottom + 4 + dy)))
        for bola in self.projeteis:
            r = cam.aplicar(bola.rect)
            pygame.draw.circle(tela, (90, 84, 88), r.center, bola.TAMANHO // 2)
            pygame.draw.circle(tela, (255, 120, 40), r.center, 3)
