"""Testes da etapa 2: física do jogador, colisões, brasa, lenha, câmera e fim da fase."""
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

from src import config  # noqa: E402
from src.camera import Camera  # noqa: E402
from src.entidades.jogador import Controle, Jogador  # noqa: E402
from src.estados.fase import Fase  # noqa: E402
from src.estados.fim import Fim  # noqa: E402
from src.estados.historia import Historia  # noqa: E402
from src.estados.pausa import Pausa  # noqa: E402
from src.fases import FASES, Nivel  # noqa: E402
from src.jogo import Jogo  # noqa: E402

DT = 1 / 60
T = config.TILE
PARADO = Controle()


def chao(largura_tiles=20, linha=10):
    """Uma faixa de chão simples para testar a física isolada."""
    return [pygame.Rect(c * T, linha * T, T, T) for c in range(largura_tiles)]


def rodar(jogador, quadros, controle=PARADO, solidos=None):
    solidos = chao() if solidos is None else solidos
    for _ in range(quadros):
        jogador.atualizar(DT, controle, solidos, 20 * T)


class TesteFisica(unittest.TestCase):
    def test_cai_e_para_no_chao(self):
        j = Jogador((T, 2 * T))
        rodar(j, 120)
        self.assertTrue(j.no_chao)
        self.assertEqual(j.rect.bottom, 10 * T)

    def test_anda_para_a_direita(self):
        j = Jogador((T, 10 * T - config.ALTURA_JOGADOR))
        rodar(j, 60, Controle(direita=True))
        self.assertGreater(j.rect.x, T + 150)
        self.assertLessEqual(abs(j.vx), config.VEL_ANDAR)

    def test_pulo_so_no_chao(self):
        j = Jogador((T, 2 * T))   # começa no ar
        j.pedir_pulo()
        rodar(j, 1)
        self.assertGreaterEqual(j.vy, 0, "não pode pular no ar")

    def test_pulo_alcanca_altura_esperada(self):
        j = Jogador((T, 10 * T - config.ALTURA_JOGADOR))
        rodar(j, 2)
        base = j.rect.bottom
        j.pedir_pulo()
        maior = 0
        for _ in range(60):
            rodar(j, 1, Controle(pulo_segurado=True))
            maior = max(maior, base - j.rect.bottom)
        # Precisa passar de 3 blocos (degraus/muros do mapa) e não chegar a 4.
        self.assertGreater(maior, 3 * T)
        self.assertLess(maior, 4 * T)

    def test_soltar_pulo_cedo_faz_pulo_curto(self):
        def altura(segurando):
            j = Jogador((T, 10 * T - config.ALTURA_JOGADOR))
            rodar(j, 2)
            base = j.rect.bottom
            j.pedir_pulo()
            maior = 0
            for _ in range(60):
                rodar(j, 1, Controle(pulo_segurado=segurando))
                maior = max(maior, base - j.rect.bottom)
            return maior
        self.assertLess(altura(False), altura(True) / 2)

    def test_parede_bloqueia(self):
        solidos = chao() + [pygame.Rect(5 * T, 9 * T, T, T), pygame.Rect(5 * T, 8 * T, T, T)]
        j = Jogador((2 * T, 10 * T - config.ALTURA_JOGADOR))
        rodar(j, 120, Controle(direita=True), solidos)
        self.assertEqual(j.rect.right, 5 * T)

    def test_bate_a_cabeca_no_teto(self):
        solidos = chao() + [pygame.Rect(c * T, 7 * T, T, T) for c in range(20)]
        j = Jogador((2 * T, 10 * T - config.ALTURA_JOGADOR))
        rodar(j, 2, solidos=solidos)
        j.pedir_pulo()
        rodar(j, 60, Controle(pulo_segurado=True), solidos)
        self.assertTrue(j.no_chao)
        self.assertGreaterEqual(j.rect.top, 8 * T)

    def test_coyote_time(self):
        # Chão só até a coluna 3: o jogador sai da beirada e pula logo depois.
        solidos = chao(largura_tiles=4)
        j = Jogador((3 * T, 10 * T - config.ALTURA_JOGADOR))
        rodar(j, 2, solidos=solidos)
        while j.no_chao:
            rodar(j, 1, Controle(direita=True), solidos)
        rodar(j, 2, Controle(direita=True), solidos)   # ~0,03 s no ar
        j.pedir_pulo()
        rodar(j, 1, Controle(direita=True, pulo_segurado=True), solidos)
        self.assertLess(j.vy, 0, "deveria pular logo após sair da beirada")

    def test_nao_sai_pela_esquerda(self):
        j = Jogador((5, 10 * T - config.ALTURA_JOGADOR))
        rodar(j, 60, Controle(esquerda=True))
        self.assertEqual(j.rect.left, 0)


class TesteMapa(unittest.TestCase):
    def test_fase1_tem_tudo(self):
        nivel = Nivel(FASES[0])
        self.assertEqual(nivel.altura, config.ALTURA)
        self.assertGreater(nivel.largura, config.LARGURA)
        self.assertEqual(len(nivel.lenhas), 13)
        self.assertIsNotNone(nivel.objetivo)

    def test_linhas_do_mapa_com_mesmo_tamanho(self):
        tamanhos = {len(linha) for linha in FASES[0]["mapa"]}
        self.assertEqual(len(tamanhos), 1)

    def test_mapa_sem_fim_da_erro(self):
        with self.assertRaises(ValueError):
            Nivel({"nome": "x", "mapa": ["P..", "###"]})


class TesteCamera(unittest.TestCase):
    def test_nao_passa_das_bordas(self):
        cam = Camera(3000)
        cam.centralizar(pygame.Rect(10, 0, 10, 10))
        self.assertEqual(cam.x, 0)
        cam.centralizar(pygame.Rect(2990, 0, 10, 10))
        self.assertEqual(cam.x, 3000 - config.LARGURA)


class TesteRegrasDaFase(unittest.TestCase):
    def setUp(self):
        self.jogo = Jogo()
        self.fase = Fase(self.jogo)
        self.jogo.trocar_estado(self.fase)
        self.controle = Controle()
        self.fase.ler_controle = lambda: self.controle

    def tearDown(self):
        pygame.quit()

    def quadros(self, n):
        for _ in range(n):
            self.jogo.passo(DT)

    def test_brasa_apaga_com_o_tempo(self):
        self.quadros(120)  # 2 segundos
        esperado = config.BRASA_MAX - 2 * config.BRASA_GASTO_POR_SEG
        self.assertAlmostEqual(self.fase.jogador.brasa, esperado, delta=0.2)

    def test_coletar_lenha_reaviva_brasa(self):
        self.fase.jogador.brasa = 50
        lenha = self.fase.lenhas[0]
        self.fase.jogador.reposicionar((lenha.x, lenha.bottom - config.ALTURA_JOGADOR))
        self.quadros(1)
        self.assertEqual(self.fase.lenha_coletada, 1)
        self.assertEqual(len(self.fase.lenhas), self.fase.lenha_total - 1)
        self.assertGreater(self.fase.jogador.brasa, 50 + config.BRASA_POR_LENHA - 1)

    def test_brasa_nao_passa_do_maximo(self):
        lenha = self.fase.lenhas[0]
        self.fase.jogador.reposicionar((lenha.x, lenha.bottom - config.ALTURA_JOGADOR))
        self.quadros(1)
        self.assertLessEqual(self.fase.jogador.brasa, config.BRASA_MAX)

    def test_cair_no_buraco_custa_brasa_e_volta(self):
        self.quadros(10)  # pisa no chão e registra o ponto seguro
        seguro = self.fase.ponto_seguro
        antes = self.fase.jogador.brasa
        self.fase.jogador.reposicionar((23 * T, config.ALTURA + 10))  # dentro do buraco
        self.quadros(1)
        self.assertLess(self.fase.jogador.brasa, antes - config.BRASA_PERDA_QUEDA + 1)
        self.assertEqual(self.fase.jogador.rect.topleft, seguro)
        self.assertIs(self.jogo.estado_atual, self.fase)

    def test_brasa_zerada_e_derrota(self):
        self.fase.jogador.brasa = 0.01
        self.quadros(2)
        self.assertIsInstance(self.jogo.estado_atual, Fim)
        self.assertFalse(self.jogo.estado_atual.venceu)

    def test_chegar_ao_fim_e_vitoria(self):
        obj = self.fase.nivel.objetivo
        self.fase.jogador.reposicionar((obj.x, obj.bottom - config.ALTURA_JOGADOR))
        self.quadros(1)
        # Desde a etapa 5, vencer a fase 1 abre o cartão da fase 2
        self.assertIsInstance(self.jogo.estado_atual, Historia)

    def test_pausa_congela_brasa_e_jogador(self):
        self.quadros(10)
        self.jogo.empilhar(Pausa(self.jogo))
        brasa, pos = self.fase.jogador.brasa, self.fase.jogador.rect.topleft
        self.controle = Controle(direita=True)
        self.quadros(60)
        self.assertEqual(self.fase.jogador.brasa, brasa)
        self.assertEqual(self.fase.jogador.rect.topleft, pos)

    def test_atravessar_a_fase_correndo_e_pulando(self):
        """Robô simples: corre para a direita e pula sempre que bate numa
        parede ou chega perto de um buraco. Prova que a fase é vencível."""
        nivel = self.fase.nivel
        solidos = nivel.retangulos_solidos
        self.controle = Controle(direita=True, pulo_segurado=True)
        for _ in range(60 * 90):  # até 90 s de jogo
            if self.jogo.estado_atual is not self.fase:
                break
            j = self.fase.jogador
            frente = pygame.Rect(j.rect.right + 30, j.rect.bottom + 2, 4, 4)
            sem_chao_a_frente = not any(frente.colliderect(s) for s in solidos)
            parado = abs(j.vx) < 5
            if j.no_chao and (sem_chao_a_frente or parado):
                j.pedir_pulo()
            self.jogo.passo(DT)
        self.assertIsInstance(self.jogo.estado_atual, Historia,
                              "o robô não terminou a fase (ou perdeu)")


if __name__ == "__main__":
    unittest.main()
