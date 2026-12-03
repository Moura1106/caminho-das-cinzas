"""Testes da etapa 1: fluxo entre as telas (menu, fase, pausa, fim).

Roda sem abrir janela (driver de vídeo "dummy").
Para rodar:  python -m unittest discover -s testes -p "teste_*.py"
"""
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

from src.jogo import Jogo  # noqa: E402
from src.estados.menu import Menu  # noqa: E402
from src.estados.fase import Fase  # noqa: E402
from src.estados.pausa import Pausa  # noqa: E402
from src.estados.historia import Historia  # noqa: E402


def apertar(jogo, tecla, quadros=1):
    """Simula o jogador apertando uma tecla e roda alguns quadros."""
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=tecla))
    for _ in range(quadros):
        jogo.passo(1 / 60)


def entrar_na_fase(jogo):
    """Do menu até a Fase 1: Enter (Jogar) e ESC (pula a introdução).
    Desde a etapa 5 o menu leva primeiro à história."""
    apertar(jogo, pygame.K_RETURN)
    apertar(jogo, pygame.K_ESCAPE)
    return jogo.estado_atual


class TesteFluxoDeTelas(unittest.TestCase):
    def setUp(self):
        self.jogo = Jogo()

    def tearDown(self):
        pygame.quit()

    def test_comeca_no_menu(self):
        self.assertIsInstance(self.jogo.estado_atual, Menu)

    def test_menu_jogar_abre_historia_e_depois_fase(self):
        apertar(self.jogo, pygame.K_RETURN)
        self.assertIsInstance(self.jogo.estado_atual, Historia)
        apertar(self.jogo, pygame.K_ESCAPE)
        self.assertIsInstance(self.jogo.estado_atual, Fase)
        self.assertEqual(self.jogo.estado_atual.indice, 0)

    def test_menu_sair_encerra(self):
        apertar(self.jogo, pygame.K_UP)       # "Sair" é a última opção
        apertar(self.jogo, pygame.K_RETURN)
        self.assertFalse(self.jogo.rodando)

    def test_selecao_do_menu_da_a_volta(self):
        apertar(self.jogo, pygame.K_UP)  # do primeiro vai para o último
        self.assertEqual(self.jogo.estado_atual.opcoes.selecionada, 2)

    def test_pausa_congela_o_tempo_e_volta(self):
        fase = entrar_na_fase(self.jogo)
        for _ in range(30):
            self.jogo.passo(1 / 60)
        apertar(self.jogo, pygame.K_ESCAPE)
        self.assertIsInstance(self.jogo.estado_atual, Pausa)
        tempo_pausado = fase.tempo
        for _ in range(60):
            self.jogo.passo(1 / 60)
        self.assertEqual(fase.tempo, tempo_pausado, "o tempo não pode andar na pausa")
        apertar(self.jogo, pygame.K_p)
        self.assertIs(self.jogo.estado_atual, fase, "deve voltar para a MESMA fase")
        self.assertGreater(fase.tempo, tempo_pausado)

    def test_pausa_reiniciar_cria_fase_nova(self):
        fase_antiga = entrar_na_fase(self.jogo)
        apertar(self.jogo, pygame.K_ESCAPE)
        apertar(self.jogo, pygame.K_DOWN)
        apertar(self.jogo, pygame.K_RETURN)
        self.assertIsInstance(self.jogo.estado_atual, Fase)
        self.assertIsNot(self.jogo.estado_atual, fase_antiga)
        self.assertEqual(len(self.jogo.pilha), 1)

    def test_pausa_menu_volta_ao_menu(self):
        entrar_na_fase(self.jogo)
        apertar(self.jogo, pygame.K_ESCAPE)
        apertar(self.jogo, pygame.K_UP)  # dá a volta até "Menu principal"
        apertar(self.jogo, pygame.K_RETURN)
        self.assertIsInstance(self.jogo.estado_atual, Menu)

    def test_vencer_fase_leva_a_proxima(self):
        entrar_na_fase(self.jogo).terminar(venceu=True)
        self.assertIsInstance(self.jogo.estado_atual, Historia)   # cartão da fase 2
        apertar(self.jogo, pygame.K_ESCAPE)
        self.assertIsInstance(self.jogo.estado_atual, Fase)
        self.assertEqual(self.jogo.estado_atual.indice, 1)

    def test_derrota_e_voltar_ao_menu(self):
        entrar_na_fase(self.jogo).terminar(venceu=False)
        self.assertFalse(self.jogo.estado_atual.venceu)
        apertar(self.jogo, pygame.K_DOWN)
        apertar(self.jogo, pygame.K_RETURN)
        self.assertIsInstance(self.jogo.estado_atual, Menu)

    def test_fechar_janela_encerra(self):
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        self.jogo.passo(1 / 60)
        self.assertFalse(self.jogo.rodando)


if __name__ == "__main__":
    unittest.main()
