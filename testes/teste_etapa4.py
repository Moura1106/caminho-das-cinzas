"""Testes da etapa 4: arquivos de som, volume, mudo, pausa e gatilhos de som."""
import array
import os
import unittest
import wave

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

from src import config  # noqa: E402
from src.audio import MUSICAS, PASTA_SONS, VOLUMES_EFEITOS  # noqa: E402
from src.entidades.jogador import Controle  # noqa: E402
from src.estados.fase import Fase  # noqa: E402
from src.estados.fim import Fim  # noqa: E402
from src.jogo import Jogo  # noqa: E402

DT = 1 / 60
T = config.TILE


def ler_wav(nome):
    with wave.open(str(PASTA_SONS / nome), "rb") as w:
        taxa = w.getframerate()
        amostras = array.array("h", w.readframes(w.getnframes()))
    return taxa, amostras


class TesteArquivosDeSom(unittest.TestCase):
    TODOS = [f"{n}.wav" for n in VOLUMES_EFEITOS] + list(MUSICAS.values()) + ["fogo.wav"]

    def test_todos_os_arquivos_existem(self):
        for nome in self.TODOS:
            self.assertTrue((PASTA_SONS / nome).exists(), nome)

    def test_sem_distorcao_e_sem_silencio(self):
        for nome in self.TODOS:
            _, a = ler_wav(nome)
            pico = max(abs(x) for x in a)
            self.assertLess(pico, 32000, f"{nome} pode distorcer")
            self.assertGreater(pico, 10000, f"{nome} está baixo demais")

    def test_efeitos_curtos_musicas_longas(self):
        for nome in VOLUMES_EFEITOS:
            taxa, a = ler_wav(f"{nome}.wav")
            self.assertLess(len(a) / taxa, 3, nome)
        for nome in MUSICAS.values():
            taxa, a = ler_wav(nome)
            self.assertGreater(len(a) / taxa, 10, nome)

    def test_loops_sem_clique_na_emenda(self):
        """O fim e o começo de um loop devem "se encaixar" (sem salto brusco)."""
        for nome in list(MUSICAS.values()) + ["fogo.wav"]:
            _, a = ler_wav(nome)
            salto = abs(a[-1] - a[0])
            self.assertLess(salto, 6000, f"{nome}: emenda com clique ({salto})")


class TesteAudio(unittest.TestCase):
    def setUp(self):
        self.jogo = Jogo()
        self.audio = self.jogo.audio

    def tearDown(self):
        pygame.quit()

    def tecla(self, k):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k))
        self.jogo.passo(DT)

    def test_mixer_carregou_tudo(self):
        if not self.audio.ativo:
            self.skipTest("sem dispositivo de som")
        self.assertEqual(set(self.audio.efeitos), set(VOLUMES_EFEITOS))
        self.assertIsNotNone(self.audio.fogo)

    def test_menu_toca_musica_do_menu(self):
        self.assertEqual(self.audio.musica_atual, "menu")

    def test_tecla_m_silencia_em_qualquer_tela(self):
        self.tecla(pygame.K_m)
        self.assertTrue(self.audio.mudo)
        self.assertEqual(self.audio.volume_efetivo, 0)
        self.assertIn("desligado", self.jogo.aviso)
        self.tecla(pygame.K_RETURN)   # vai para a fase
        self.tecla(pygame.K_m)
        self.assertFalse(self.audio.mudo)

    def test_volume_sobe_desce_e_tem_limites(self):
        inicial = self.audio.volume
        self.tecla(pygame.K_EQUALS)
        self.assertAlmostEqual(self.audio.volume, inicial + 0.1)
        for _ in range(20):
            self.tecla(pygame.K_MINUS)
        self.assertEqual(self.audio.volume, 0.0)
        for _ in range(20):
            self.tecla(pygame.K_EQUALS)
        self.assertEqual(self.audio.volume, 1.0)
        self.assertIn("100%", self.jogo.aviso)

    def test_teclas_de_som_nao_vazam_para_a_tela(self):
        """M/-/+ não podem ser tratadas também pelo menu."""
        self.tecla(pygame.K_MINUS)
        self.assertEqual(self.jogo.estado_atual.opcoes.selecionada, 0)

    def test_aviso_some_depois_de_um_tempo(self):
        self.tecla(pygame.K_m)
        for _ in range(120):
            self.jogo.passo(DT)
        self.assertLessEqual(self.jogo.tempo_aviso, 0)

    def entrar_na_fase(self):
        self.tecla(pygame.K_RETURN)   # Jogar -> introdução
        self.tecla(pygame.K_ESCAPE)   # pula a introdução -> Fase 1

    def test_pausa_abaixa_e_retoma(self):
        self.entrar_na_fase()
        self.assertEqual(self.audio.musica_atual, "fase")
        self.tecla(pygame.K_ESCAPE)
        self.assertTrue(self.audio.pausado)
        self.tecla(pygame.K_ESCAPE)
        self.assertFalse(self.audio.pausado)

    def test_sair_da_pausa_pelo_menu_retoma_o_som(self):
        self.entrar_na_fase()
        self.tecla(pygame.K_ESCAPE)
        self.tecla(pygame.K_UP)       # "Menu principal"
        self.tecla(pygame.K_RETURN)
        self.assertFalse(self.audio.pausado)
        self.assertEqual(self.audio.musica_atual, "menu")

    def test_fim_volta_a_musica_do_menu(self):
        self.jogo.trocar_estado(Fim(self.jogo, venceu=True))
        self.assertIsNone(self.audio.musica_atual)
        for _ in range(int(Fim.TEMPO_ATE_MUSICA / DT) + 5):
            self.jogo.passo(DT)
        self.assertEqual(self.audio.musica_atual, "menu")

    def test_fogo_acompanha_a_brasa(self):
        fase = Fase(self.jogo)
        self.jogo.trocar_estado(fase)
        fase.ler_controle = lambda: Controle()
        fase.jogador.brasa = 40
        self.jogo.passo(DT)
        self.assertAlmostEqual(self.audio.forca_fogo, 0.4, delta=0.01)


class TesteGatilhosDeSom(unittest.TestCase):
    """Verifica QUAL som toca em cada ação (trocando `tocar` por um gravador)."""

    def setUp(self):
        self.jogo = Jogo()
        self.tocados = []
        self.jogo.audio.tocar = self.tocados.append
        self.fase = Fase(self.jogo)
        self.jogo.trocar_estado(self.fase)
        self.controle = Controle()
        self.fase.ler_controle = lambda: self.controle

    def tearDown(self):
        pygame.quit()

    def quadros(self, n):
        for _ in range(n):
            self.jogo.passo(DT)

    def test_pulo_e_pouso(self):
        self.quadros(5)
        self.fase.jogador.pedir_pulo()
        self.controle = Controle(pulo_segurado=True)
        self.quadros(90)
        self.assertIn("pulo", self.tocados)
        self.assertIn("pouso", self.tocados)

    def test_lenha(self):
        lenha = self.fase.lenhas[0]
        self.fase.jogador.reposicionar((lenha.x, lenha.bottom - config.ALTURA_JOGADOR))
        self.quadros(1)
        self.assertIn("lenha", self.tocados)

    def test_dano_ao_cair(self):
        self.quadros(2)
        self.fase.jogador.reposicionar((23 * T, config.ALTURA + 10))
        self.quadros(1)
        self.assertIn("dano", self.tocados)

    def test_vitoria_e_derrota(self):
        self.fase.terminar(venceu=True)
        self.jogo.trocar_estado(Fase(self.jogo))
        self.jogo.estado_atual.terminar(venceu=False)
        self.assertEqual(self.tocados[-2:], ["vitoria", "derrota"])

    def test_menus_fazem_som(self):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        self.quadros(1)
        for k in (pygame.K_DOWN, pygame.K_UP, pygame.K_RETURN):
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k))
            self.quadros(1)
        self.assertEqual(self.tocados[-4:], ["pausa", "selecionar", "selecionar", "confirmar"])


if __name__ == "__main__":
    unittest.main()
