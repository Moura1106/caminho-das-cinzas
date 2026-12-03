"""Gerenciador de som: efeitos, música de fundo, crepitar da brasa e volume.

- Efeitos curtos: pygame.mixer.Sound (vários podem tocar ao mesmo tempo).
- Música: pygame.mixer.music (uma faixa por vez, lida aos poucos do disco).
- Crepitar da brasa: um Sound em loop num canal reservado, com volume
  ligado à força da brasa.

Se o computador não tiver saída de som (ou faltar um arquivo), o jogo
continua funcionando em silêncio: todo método vira "não faz nada".
"""
from pathlib import Path

import pygame

PASTA_SONS = Path(__file__).resolve().parent.parent / "assets" / "sons"

# Volume de cada efeito em relação aos outros (mixagem equilibrada).
# Ajustados medindo a intensidade (dB) de cada arquivo: sons frequentes (pulo)
# ficam mais baixos; recompensa (lenha) e perigo (dano) se destacam.
VOLUMES_EFEITOS = {
    "pulo": 0.22,
    "pouso": 0.25,
    "lenha": 0.60,
    "dano": 0.65,
    "vitoria": 0.70,
    "derrota": 0.70,
    "selecionar": 0.25,
    "confirmar": 0.28,
    "pausa": 0.20,
    # etapa 5
    "pisao": 0.45,
    "desabar": 0.40,
    "rugido": 0.55,
    "impacto": 0.55,
    "chefe_dano": 0.60,
    "chefe_derrota": 0.70,
}
MUSICAS = {"menu": "musica_menu.wav", "fase": "musica_fase.wav", "chefe": "musica_chefe.wav"}
VOLUME_MUSICA = 0.45
VOLUME_FOGO = 0.35
VOLUME_INICIAL = 0.7
PASSO_VOLUME = 0.1


class Audio:
    def __init__(self):
        self.volume = VOLUME_INICIAL   # volume geral escolhido pelo jogador (0 a 1)
        self.mudo = False
        self.musica_atual = None
        self.efeitos = {}
        self.fogo = None
        self.canal_fogo = None
        self.forca_fogo = 0.0
        self.pausado = False
        self.ativo = self._iniciar_mixer()
        if self.ativo:
            self._carregar()

    # ----- inicialização -----

    def _iniciar_mixer(self):
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.set_reserved(1)  # canal 0 fica só para o fogo
            return True
        except pygame.error as erro:
            print(f"[audio] Sem som neste computador: {erro}")
            return False

    def _carregar(self):
        for nome in VOLUMES_EFEITOS:
            caminho = PASTA_SONS / f"{nome}.wav"
            try:
                self.efeitos[nome] = pygame.mixer.Sound(str(caminho))
            except (pygame.error, FileNotFoundError):
                print(f"[audio] Arquivo não encontrado: {caminho.name}")
        try:
            self.fogo = pygame.mixer.Sound(str(PASTA_SONS / "fogo.wav"))
            self.canal_fogo = pygame.mixer.Channel(0)
        except (pygame.error, FileNotFoundError):
            print("[audio] Arquivo não encontrado: fogo.wav")

    # ----- volume -----

    @property
    def volume_efetivo(self):
        return 0.0 if self.mudo else self.volume

    def alternar_mudo(self):
        self.mudo = not self.mudo
        self._aplicar_volumes()

    def ajustar_volume(self, passos):
        """passos = +1 aumenta, -1 diminui (de 10 em 10%). Também tira do mudo."""
        self.volume = round(min(1.0, max(0.0, self.volume + passos * PASSO_VOLUME)), 2)
        self.mudo = False
        self._aplicar_volumes()

    def _volume_musica(self):
        fator_pausa = self.VOLUME_NA_PAUSA if self.pausado else 1.0
        return VOLUME_MUSICA * self.volume_efetivo * fator_pausa

    def _aplicar_volumes(self):
        if not self.ativo:
            return
        pygame.mixer.music.set_volume(self._volume_musica())
        self.volume_fogo(self.forca_fogo)

    def descricao_volume(self):
        """Texto para o aviso na tela."""
        return "Som desligado (M)" if self.mudo else f"Volume {round(self.volume * 100)}%"

    # ----- efeitos -----

    def tocar(self, nome):
        som = self.efeitos.get(nome)
        if som is None:
            return
        som.set_volume(VOLUMES_EFEITOS[nome] * self.volume_efetivo)
        som.play()

    # ----- música -----

    def musica(self, nome):
        """Troca a música de fundo (com fade). Não reinicia se já é a mesma."""
        if not self.ativo:
            return
        if self.musica_atual == nome and pygame.mixer.music.get_busy():
            return
        try:
            pygame.mixer.music.load(str(PASTA_SONS / MUSICAS[nome]))
            pygame.mixer.music.set_volume(self._volume_musica())
            pygame.mixer.music.play(loops=-1, fade_ms=800)
            self.musica_atual = nome
        except (pygame.error, FileNotFoundError):
            print(f"[audio] Música não encontrada: {MUSICAS[nome]}")

    def parar_musica(self, fade_ms=400):
        if self.ativo:
            pygame.mixer.music.fadeout(fade_ms)
        self.musica_atual = None

    # ----- crepitar da brasa -----

    def iniciar_fogo(self):
        if self.fogo and self.canal_fogo:
            self.canal_fogo.play(self.fogo, loops=-1, fade_ms=500)
            self.volume_fogo(1.0)

    def volume_fogo(self, forca):
        """forca: 0 (brasa apagada) a 1 (brasa cheia)."""
        self.forca_fogo = max(0.0, min(1.0, forca))
        if self.canal_fogo:
            # Nunca some de todo enquanto há brasa: mínimo de 25% do volume do fogo.
            nivel = 0.25 + 0.75 * self.forca_fogo if self.forca_fogo > 0 else 0.0
            if self.pausado:
                nivel = 0.0  # na pausa, o crepitar silencia
            self.canal_fogo.set_volume(VOLUME_FOGO * nivel * self.volume_efetivo)

    def parar_fogo(self):
        if self.canal_fogo:
            self.canal_fogo.fadeout(300)

    # ----- pausa -----
    # Em vez de pausar de fato (music.pause/unpause), a música só ABAIXA e o fogo
    # silencia. Motivo: no pygame, "unpause" pode travar o jogo se a música
    # for pausada durante o fade de entrada. Abaixar o volume é seguro e
    # ainda indica ao jogador que o jogo está em pausa.

    VOLUME_NA_PAUSA = 0.35   # fração da música mantida durante a pausa

    def pausar(self):
        self.pausado = True
        self._aplicar_volumes()

    def retomar(self):
        self.pausado = False
        self._aplicar_volumes()
