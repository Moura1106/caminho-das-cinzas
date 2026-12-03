"""Testes da etapa 3: sprites, animação, partículas, tremor, iluminação e telas."""
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

from src import config, sprites  # noqa: E402
from src.camera import Camera  # noqa: E402
from src.cenario import Iluminacao  # noqa: E402
from src.entidades.jogador import Controle, Jogador  # noqa: E402
from src.estados.fase import Fase  # noqa: E402
from src.estados.fim import Fim  # noqa: E402
from src.estados.menu import Menu  # noqa: E402
from src.estados.pausa import Pausa  # noqa: E402
from src.jogo import Jogo  # noqa: E402
from src.particulas import SistemaParticulas  # noqa: E402

DT = 1 / 60
T = config.TILE


class TesteSprites(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_quadros_do_guardiao_tem_o_tamanho_do_jogador(self):
        tamanho = (config.LARGURA_JOGADOR, config.ALTURA_JOGADOR)
        for nome, lados in sprites.guardiao().items():
            for quadros in lados.values():
                for q in quadros:
                    self.assertEqual(q.get_size(), tamanho, nome)

    def test_andar_tem_4_quadros(self):
        self.assertEqual(len(sprites.guardiao()["andar"][True]), 4)

    def test_esquerda_e_espelho_da_direita(self):
        dir_ = sprites.guardiao()["parado"][True][0]
        esq = sprites.guardiao()["parado"][False][0]
        self.assertEqual(dir_.get_at((0, 0)), esq.get_at((dir_.get_width() - 1, 0)))
        self.assertNotEqual(pygame.image.tobytes(dir_, "RGBA"),
                            pygame.image.tobytes(esq, "RGBA"))

    def test_sprite_com_linhas_desiguais_da_erro(self):
        with self.assertRaises(ValueError):
            sprites.criar_sprite(["k.", "k"])

    def test_tamanhos_dos_outros_sprites(self):
        self.assertEqual(sprites.lenha().get_size(), (20, 16))
        self.assertEqual(sprites.bloco_rocha(True, 0).get_size(), (T, T))
        self.assertEqual(sprites.prancha().get_size(), (T, config.ALTURA_PLATAFORMA))


class TesteAnimacao(unittest.TestCase):
    def setUp(self):
        self.chao = [pygame.Rect(c * T, 10 * T, T, T) for c in range(30)]
        self.j = Jogador((T, 10 * T - config.ALTURA_JOGADOR))
        self.rodar(2)

    def rodar(self, n, controle=Controle()):
        for _ in range(n):
            self.j.atualizar(DT, controle, self.chao, 30 * T)

    def test_parado(self):
        self.assertEqual(self.j.animacao(), ("parado", 0))

    def test_andando_passa_pelos_4_quadros(self):
        vistos = set()
        for _ in range(60):
            self.rodar(1, Controle(direita=True))
            nome, i = self.j.animacao()
            if nome == "andar":
                vistos.add(i)
        self.assertEqual(vistos, {0, 1, 2, 3})

    def test_pulo_e_queda(self):
        self.j.pedir_pulo()
        self.rodar(1, Controle(pulo_segurado=True))
        self.assertEqual(self.j.animacao()[0], "pulo")
        self.assertTrue(self.j.pulou)
        self.rodar(30, Controle(pulo_segurado=True))
        self.assertEqual(self.j.animacao()[0], "queda")

    def test_aterrissagem_avisada(self):
        self.j.pedir_pulo()
        aterrissou = False
        for _ in range(90):
            self.rodar(1, Controle(pulo_segurado=True))
            aterrissou = aterrissou or self.j.aterrissou
        self.assertTrue(aterrissou)

    def test_piscar_apos_dano(self):
        self.j.levar_dano(10)
        self.assertEqual(self.j.brasa, config.BRASA_MAX - 10)
        visibilidade = set()
        for _ in range(60):
            self.rodar(1)
            visibilidade.add(self.j.visivel())
        self.assertEqual(visibilidade, {True, False})
        self.rodar(10)
        self.assertTrue(self.j.visivel(), "deve parar de piscar após 1 s")


class TesteEfeitos(unittest.TestCase):
    def test_particulas_morrem(self):
        s = SistemaParticulas()
        s.emitir(0, 0, 50, (255, 0, 0), vida=(0.1, 0.3))
        self.assertEqual(len(s), 50)
        for _ in range(30):
            s.atualizar(DT)
        self.assertEqual(len(s), 0)

    def test_limite_de_particulas(self):
        s = SistemaParticulas()
        s.emitir(0, 0, 5000, (255, 0, 0))
        self.assertEqual(len(s), SistemaParticulas.LIMITE)

    def test_tremor_diminui_ate_parar(self):
        cam = Camera(3000)
        cam.tremer(9)
        alvo = pygame.Rect(0, 0, 10, 10)
        cam.atualizar(DT, alvo)
        self.assertGreater(cam.forca_tremor, 0)
        for _ in range(60):
            cam.atualizar(DT, alvo)
        self.assertEqual(cam.tremor, (0, 0))

    def test_escuridao_cresce_quando_a_brasa_apaga(self):
        luz = Iluminacao()
        self.assertLess(luz.escuridao(100), luz.escuridao(50))
        self.assertLess(luz.escuridao(50), luz.escuridao(0))
        self.assertEqual(luz.escuridao(0), Iluminacao.ESCURO_MAX)


class TesteFaseComEfeitos(unittest.TestCase):
    def setUp(self):
        self.jogo = Jogo()
        self.fase = Fase(self.jogo)
        self.jogo.trocar_estado(self.fase)
        self.fase.ler_controle = lambda: Controle()

    def tearDown(self):
        pygame.quit()

    def test_fagulhas_saem_da_brasa(self):
        for _ in range(30):
            self.jogo.passo(DT)
        self.assertGreater(len(self.fase.particulas), 0)

    def test_cair_no_buraco_treme_e_pisca(self):
        self.jogo.passo(DT)
        self.fase.jogador.reposicionar((23 * T, config.ALTURA + 10))
        self.jogo.passo(DT)
        self.assertGreater(self.fase.camera.forca_tremor, 0)
        self.assertGreater(self.fase.jogador.tempo_piscar, 0)

    def test_coletar_lenha_solta_faiscas(self):
        self.jogo.passo(DT)
        antes = len(self.fase.particulas)
        lenha = self.fase.lenhas[0]
        self.fase.jogador.reposicionar((lenha.x, lenha.bottom - config.ALTURA_JOGADOR))
        self.jogo.passo(DT)
        self.assertGreaterEqual(len(self.fase.particulas), antes + 20)

    def test_todas_as_telas_desenham_sem_erro(self):
        """Roda alguns quadros de cada tela (inclui desenho)."""
        telas = [Menu(self.jogo), Fim(self.jogo, True), Fim(self.jogo, False)]
        for tela in telas:
            self.jogo.trocar_estado(tela)
            for _ in range(20):
                self.jogo.passo(DT)
        self.jogo.trocar_estado(self.fase)
        self.jogo.empilhar(Pausa(self.jogo))
        for _ in range(5):
            self.jogo.passo(DT)
        self.fase.jogador.brasa = 1   # escuridão máxima
        self.jogo.desempilhar()
        self.jogo.passo(DT)


if __name__ == "__main__":
    unittest.main()
