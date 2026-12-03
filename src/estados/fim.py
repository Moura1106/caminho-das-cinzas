"""Tela de fim de jogo: os dois finais da história (vitória e derrota)."""
from src import config, dados
from src.campanha import Campanha, abrir_fase
from src.cenario import FundoMenu
from src.estados.base import Estado
from src.fases import FASES
from src.ui import ListaOpcoes, desenhar_texto

# Vitória: folhas verdes subindo (a vida que volta). Derrota: só cinza.
CORES_VITORIA = ((170, 230, 120), (50, 130, 60))
CORES_DERROTA = ((150, 142, 140), (60, 56, 58))


class Fim(Estado):
    JOGAR_DE_NOVO = "Jogar de novo"
    TENTAR_DE_NOVO = "Tentar de novo"
    MENU = "Menu principal"
    TEMPO_ATE_MUSICA = 2.6  # segundos (o tema de fim dura ~2,4 s)

    def __init__(self, jogo, venceu, campanha=None):
        super().__init__(jogo)
        self.venceu = venceu
        self.campanha = campanha or Campanha()
        primeira = self.JOGAR_DE_NOVO if venceu else self.TENTAR_DE_NOVO
        self.opcoes = ListaOpcoes([primeira, self.MENU], config.LARGURA // 2, 340,
                                  audio=jogo.audio)
        tema = "arvore" if venceu else FASES[self.campanha.indice]["tema"]
        self.fundo = FundoMenu(*(CORES_VITORIA if venceu else CORES_DERROTA), tema=tema)

        # Som: a partida silencia, toca o tema de vitória/derrota e,
        # depois que ele termina, a música calma do menu volta.
        jogo.audio.parar_fogo()
        jogo.audio.parar_musica()
        jogo.audio.tocar("vitoria" if venceu else "derrota")
        self.tempo = 0.0
        self.musica_retomada = False

        # Recorde: só vale para quem venceu o jogo inteiro
        self.novo_recorde = False
        if venceu:
            self.novo_recorde = dados.registrar_vitoria(
                self.campanha.dificuldade, self.campanha.tempo, self.campanha.lenha)
        self.recorde = dados.recorde(self.campanha.dificuldade)

    def tratar_evento(self, evento):
        escolha = self.opcoes.tratar_evento(evento)
        if escolha == self.JOGAR_DE_NOVO:
            nova = Campanha(dificuldade=self.campanha.dificuldade)
            self.jogo.trocar_estado(abrir_fase(self.jogo, nova))
        elif escolha == self.TENTAR_DE_NOVO:
            # Recomeça a MESMA fase em que a brasa apagou (sem voltar ao início).
            from src.estados.fase import Fase
            self.jogo.trocar_estado(Fase(self.jogo, self.campanha.indice, self.campanha))
        elif escolha == self.MENU:
            from src.estados.menu import Menu
            self.jogo.trocar_estado(Menu(self.jogo))

    def atualizar(self, dt):
        self.fundo.atualizar(dt)
        self.tempo += dt
        if not self.musica_retomada and self.tempo >= self.TEMPO_ATE_MUSICA:
            self.jogo.audio.musica("menu")
            self.musica_retomada = True

    def desenhar(self, tela):
        self.fundo.desenhar(tela)
        cx = config.LARGURA // 2
        if self.venceu:
            nome_dif = config.DIFICULDADES[self.campanha.dificuldade]["nome"]
            desenhar_texto(tela, "A vida renasce", 72, config.COR_VIDA, (cx, 110))
            desenhar_texto(tela, "A brasa chegou à Árvore-Mãe. A floresta vai voltar.", 32,
                           config.COR_CINZA_CLARO, (cx, 170))
            desenhar_texto(tela, f"Lenha recolhida: {self.campanha.lenha}     "
                                 f"Tempo total: {dados.formatar_tempo(self.campanha.tempo)}"
                                 f"     ({nome_dif})", 30, config.COR_BRASA, (cx, 225))
            if self.novo_recorde:
                # Pisca para chamar atenção (feedback de conquista)
                if int(self.tempo * 3) % 2 == 0:
                    desenhar_texto(tela, "NOVO RECORDE!", 40, config.COR_VIDA, (cx, 275))
            elif self.recorde:
                desenhar_texto(tela, f"Recorde: {dados.formatar_tempo(self.recorde['tempo'])}", 30,
                               config.COR_CINZA_CLARO, (cx, 275))
        else:
            lugar = FASES[self.campanha.indice]["titulo"]
            desenhar_texto(tela, "O caminho virou cinza", 72, config.COR_FOGO, (cx, 130))
            desenhar_texto(tela, f"A brasa se apagou na {lugar}.", 32,
                           config.COR_CINZA_CLARO, (cx, 195))
            desenhar_texto(tela, "O Devorador de Cinzas venceu... por enquanto.", 30,
                           config.COR_CINZA, (cx, 240))
        self.opcoes.desenhar(tela)
