"""Testes da etapa 6: recorde salvo em arquivo e dificuldade."""
import json
import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

from src import config, dados  # noqa: E402
from src.campanha import Campanha  # noqa: E402
from src.entidades.jogador import Controle  # noqa: E402
from src.estados.fase import Fase  # noqa: E402
from src.estados.fim import Fim  # noqa: E402
from src.estados.menu import Menu  # noqa: E402
from src.jogo import Jogo  # noqa: E402

DT = 1 / 60


def tecla(jogo, k):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k))
    jogo.passo(DT)


class ComArquivoLimpo(unittest.TestCase):
    """Cada teste começa sem arquivo de dados (o caminho é temporário,
    definido em testes/__init__.py)."""

    def setUp(self):
        self.arquivo = dados.caminho()
        self.assertNotEqual(self.arquivo, dados.ARQUIVO_PADRAO, "testes não podem usar o arquivo real")
        if self.arquivo.exists():
            self.arquivo.unlink()


class TesteDados(ComArquivoLimpo):
    def test_sem_arquivo_usa_padrao(self):
        self.assertEqual(dados.dificuldade_salva(), config.DIFICULDADE_PADRAO)
        self.assertIsNone(dados.recorde("normal"))

    def test_arquivo_corrompido_nao_quebra(self):
        self.arquivo.write_text("{isto não é json", encoding="utf-8")
        self.assertEqual(dados.carregar(), {"dificuldade": "normal", "recordes": {}})

    def test_valores_invalidos_sao_ignorados(self):
        self.arquivo.write_text(json.dumps({
            "dificuldade": "impossivel",
            "recordes": {"normal": {"tempo": "rapido", "lenha": 3},
                         "facil": {"tempo": 100, "lenha": 5},
                         "inventado": {"tempo": 1, "lenha": 1}},
        }), encoding="utf-8")
        carregado = dados.carregar()
        self.assertEqual(carregado["dificuldade"], "normal")
        self.assertEqual(carregado["recordes"], {"facil": {"tempo": 100.0, "lenha": 5}})

    def test_recorde_so_melhora(self):
        self.assertTrue(dados.registrar_vitoria("normal", 300, 20))
        self.assertFalse(dados.registrar_vitoria("normal", 350, 40), "tempo pior não é recorde")
        self.assertTrue(dados.registrar_vitoria("normal", 250, 10))
        self.assertEqual(dados.recorde("normal"), {"tempo": 250.0, "lenha": 10})

    def test_recorde_separado_por_dificuldade(self):
        dados.registrar_vitoria("facil", 200, 30)
        self.assertIsNone(dados.recorde("dificil"))
        self.assertTrue(dados.registrar_vitoria("dificil", 500, 10))

    def test_arquivo_e_json_legivel(self):
        dados.registrar_vitoria("normal", 123.456, 7)
        conteudo = json.loads(self.arquivo.read_text(encoding="utf-8"))
        self.assertEqual(conteudo["recordes"]["normal"], {"tempo": 123.46, "lenha": 7})

    def test_formatar_tempo(self):
        self.assertEqual(dados.formatar_tempo(412.9), "06:52")
        self.assertEqual(dados.formatar_tempo(5), "00:05")


class TesteMenuEFim(ComArquivoLimpo):
    def setUp(self):
        super().setUp()
        self.jogo = Jogo()

    def tearDown(self):
        pygame.quit()

    def test_trocar_dificuldade_no_menu_e_lembrar(self):
        menu = self.jogo.estado_atual
        self.assertIsInstance(menu, Menu)
        tecla(self.jogo, pygame.K_DOWN)          # seleciona "Dificuldade"
        tecla(self.jogo, pygame.K_RIGHT)
        self.assertEqual(self.jogo.dificuldade, "dificil")
        self.assertIn("Difícil", menu.opcoes.opcoes[Menu.DIFICULDADE])
        tecla(self.jogo, pygame.K_RIGHT)         # dá a volta
        self.assertEqual(self.jogo.dificuldade, "facil")
        tecla(self.jogo, pygame.K_RETURN)        # Enter também troca
        self.assertEqual(self.jogo.dificuldade, "normal")
        tecla(self.jogo, pygame.K_LEFT)
        self.assertEqual(dados.dificuldade_salva(), "facil", "a escolha fica salva")
        pygame.quit()
        self.assertEqual(Jogo().dificuldade, "facil", "e é lembrada ao abrir o jogo de novo")

    def test_setas_laterais_so_mexem_na_dificuldade(self):
        tecla(self.jogo, pygame.K_RIGHT)         # "Jogar" selecionado: nada muda
        self.assertEqual(self.jogo.dificuldade, "normal")

    def test_nova_partida_usa_a_dificuldade_escolhida(self):
        self.jogo.dificuldade = "dificil"
        tecla(self.jogo, pygame.K_RETURN)
        tecla(self.jogo, pygame.K_ESCAPE)
        fase = self.jogo.estado_atual
        self.assertIsInstance(fase, Fase)
        self.assertEqual(fase.campanha.dificuldade, "dificil")

    def _gasto_em(self, dificuldade, segundos=2):
        fase = Fase(self.jogo, 0, Campanha(dificuldade=dificuldade))
        self.jogo.trocar_estado(fase)
        fase.ler_controle = lambda: Controle()
        for _ in range(int(segundos / DT)):
            self.jogo.passo(DT)
        return config.BRASA_MAX - fase.jogador.brasa

    def test_dificuldade_muda_o_gasto_da_brasa(self):
        facil, normal, dificil = (self._gasto_em(d) for d in ("facil", "normal", "dificil"))
        self.assertLess(facil, normal)
        self.assertLess(normal, dificil)
        self.assertAlmostEqual(facil / normal, 0.75, delta=0.02)

    def test_dificuldade_muda_o_dano(self):
        perdas = {}
        for dif in ("facil", "dificil"):
            fase = Fase(self.jogo, 0, Campanha(dificuldade=dif))
            self.jogo.trocar_estado(fase)
            fase.ler_controle = lambda: Controle()
            self.jogo.passo(DT)
            antes = fase.jogador.brasa
            fase.jogador.reposicionar((23 * config.TILE, config.ALTURA + 10))   # buraco
            self.jogo.passo(DT)
            perdas[dif] = antes - fase.jogador.brasa
        self.assertAlmostEqual(perdas["facil"], config.BRASA_PERDA_QUEDA * 0.6, delta=0.2)
        self.assertAlmostEqual(perdas["dificil"], config.BRASA_PERDA_QUEDA * 1.4, delta=0.2)

    def test_vitoria_registra_recorde(self):
        fim = Fim(self.jogo, True, Campanha(3, lenha=25, tempo=400, dificuldade="normal"))
        self.assertTrue(fim.novo_recorde)
        self.assertEqual(dados.recorde("normal")["tempo"], 400)
        fim2 = Fim(self.jogo, True, Campanha(3, lenha=30, tempo=450, dificuldade="normal"))
        self.assertFalse(fim2.novo_recorde)

    def test_derrota_nao_registra_recorde(self):
        Fim(self.jogo, False, Campanha(2, lenha=25, tempo=100))
        self.assertIsNone(dados.recorde("normal"))

    def test_jogar_de_novo_mantem_a_dificuldade(self):
        self.jogo.trocar_estado(Fim(self.jogo, True, Campanha(3, 10, 300, "facil")))
        tecla(self.jogo, pygame.K_RETURN)
        tecla(self.jogo, pygame.K_ESCAPE)
        self.assertEqual(self.jogo.estado_atual.campanha.dificuldade, "facil")

    def test_telas_desenham_com_e_sem_recorde(self):
        for _ in range(5):
            self.jogo.passo(DT)                   # menu sem recorde
        dados.registrar_vitoria("normal", 300, 20)
        self.jogo.trocar_estado(Menu(self.jogo))
        for _ in range(5):
            self.jogo.passo(DT)                   # menu com recorde
        self.jogo.trocar_estado(Fim(self.jogo, True, Campanha(3, 20, 200)))
        for _ in range(30):
            self.jogo.passo(DT)                   # "NOVO RECORDE!" piscando


if __name__ == "__main__":
    unittest.main()
