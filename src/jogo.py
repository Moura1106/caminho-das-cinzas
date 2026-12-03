"""Classe Jogo: abre a janela, roda o laço principal e gerencia os estados.

LAÇO PRINCIPAL (game loop), repetido ~60 vezes por segundo:
    1. entrada     -> lê teclado/janela e repassa ao estado atual
    2. atualização -> o estado atual avança a lógica (movimento, regras)
    3. desenho     -> o estado atual pinta a tela

ESTADOS ficam numa PILHA. O estado do topo é o que recebe a entrada e é
atualizado. Isso permite a pausa: ela é "empilhada" por cima da fase, que
continua guardada embaixo, congelada, e volta exatamente de onde parou
quando a pausa é "desempilhada".
"""
import pygame

from src import config, dados, sprites, ui
from src.audio import Audio

# Teclas que funcionam em QUALQUER tela (consistência para o jogador).
TECLAS_MUDO = (pygame.K_m,)
TECLAS_VOLUME_MAIS = (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS)
TECLAS_VOLUME_MENOS = (pygame.K_MINUS, pygame.K_KP_MINUS)
TEMPO_AVISO = 1.5


class Jogo:
    def __init__(self):
        # Configura o mixer ANTES do init: buffer pequeno = som sem atraso.
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        ui.limpar_fontes()
        sprites.limpar_cache()
        pygame.display.set_caption(config.TITULO)
        self.tela = pygame.display.set_mode((config.LARGURA, config.ALTURA))
        self.relogio = pygame.time.Clock()
        self.rodando = True
        self.pilha = []
        self.audio = Audio()
        self.dificuldade = dados.dificuldade_salva()   # lembrada entre partidas
        self.aviso = ""          # mensagem curta no topo (ex.: "Volume 70%")
        self.tempo_aviso = 0.0

        # Import aqui dentro para evitar import circular (o menu usa o Jogo).
        from src.estados.menu import Menu
        self.trocar_estado(Menu(self))

    # ----- gerenciamento de estados -----

    @property
    def estado_atual(self):
        return self.pilha[-1]

    def trocar_estado(self, novo_estado):
        """Esvazia a pilha e começa um estado novo (ex.: menu -> fase)."""
        self.pilha.clear()
        self.pilha.append(novo_estado)

    def empilhar(self, estado):
        """Coloca um estado por cima do atual, sem apagá-lo (ex.: pausa)."""
        self.pilha.append(estado)

    def desempilhar(self):
        """Remove o estado do topo e volta para o que estava embaixo."""
        self.pilha.pop()

    def sair(self):
        self.rodando = False

    # ----- som (teclas globais) -----

    def _tecla_global(self, evento):
        """Trata M e -/+ em qualquer tela. Devolve True se a tecla foi usada."""
        if evento.type != pygame.KEYDOWN:
            return False
        if evento.key in TECLAS_MUDO:
            self.audio.alternar_mudo()
        elif evento.key in TECLAS_VOLUME_MAIS:
            self.audio.ajustar_volume(+1)
            self.audio.tocar("selecionar")   # amostra do novo volume
        elif evento.key in TECLAS_VOLUME_MENOS:
            self.audio.ajustar_volume(-1)
            self.audio.tocar("selecionar")
        else:
            return False
        self.mostrar_aviso(self.audio.descricao_volume())
        return True

    def mostrar_aviso(self, texto):
        self.aviso = texto
        self.tempo_aviso = TEMPO_AVISO

    def _desenhar_aviso(self):
        if self.tempo_aviso <= 0:
            return
        sup = ui.fonte(28).render(self.aviso, True, config.COR_TEXTO)
        caixa = sup.get_rect(midtop=(config.LARGURA // 2, 96)).inflate(24, 12)
        fundo = pygame.Surface(caixa.size, pygame.SRCALPHA)
        pygame.draw.rect(fundo, (0, 0, 0, 180), fundo.get_rect(), border_radius=8)
        self.tela.blit(fundo, caixa)
        self.tela.blit(sup, sup.get_rect(center=caixa.center))

    # ----- laço principal -----

    def passo(self, dt):
        """Executa UM quadro: entrada, atualização e desenho.

        Separado de `executar` para que os testes possam rodar quadro a quadro.
        """
        # 1. Entrada
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                self.sair()
            elif not self._tecla_global(evento):
                self.estado_atual.tratar_evento(evento)

        # 2. Atualização (só o estado do topo; a fase fica parada durante a pausa)
        self.estado_atual.atualizar(dt)
        self.tempo_aviso -= dt

        # 3. Desenho: se o topo é "transparente" (pausa), desenha antes o que
        #    está embaixo, para a fase continuar visível atrás do menu de pausa.
        if self.estado_atual.transparente and len(self.pilha) > 1:
            self.pilha[-2].desenhar(self.tela)
        self.estado_atual.desenhar(self.tela)
        self._desenhar_aviso()
        pygame.display.flip()

    def executar(self):
        while self.rodando:
            # tick limita o FPS e devolve quantos ms passaram desde o último quadro.
            # Convertemos para segundos: é o "dt" (delta time).
            dt = self.relogio.tick(config.FPS) / 1000
            # Limite de segurança: se a janela travar (ex.: ao arrastá-la),
            # um dt gigante faria o personagem atravessar paredes.
            dt = min(dt, 0.05)
            self.passo(dt)
        pygame.mixer.quit()
        pygame.quit()
