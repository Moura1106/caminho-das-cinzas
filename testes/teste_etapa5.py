"""Testes da etapa 5: fases 2 a 4, inimigos, perigos, chefe, história e campanha."""
import os
import random
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

from src import config  # noqa: E402
from src.campanha import EPILOGO, INTRODUCAO, Campanha  # noqa: E402
from src.entidades.inimigos import Chefe, Espectro, TabuaFragil  # noqa: E402
from src.entidades.jogador import Controle, Jogador  # noqa: E402
from src.estados.fase import Fase  # noqa: E402
from src.estados.fim import Fim  # noqa: E402
from src.estados.historia import LETRAS_POR_SEGUNDO, Historia  # noqa: E402
from src.estados.pausa import Pausa  # noqa: E402
from src.fases import FASES, Nivel  # noqa: E402
from src.jogo import Jogo  # noqa: E402

DT = 1 / 60
T = config.TILE


def tecla(jogo, k, quadros=1):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k))
    for _ in range(quadros):
        jogo.passo(DT)


def colocar_em_cima(jogador, alvo):
    """Põe o jogador logo acima do alvo, caindo (para testar o pisão)."""
    jogador.reposicionar((alvo.centerx - jogador.rect.width // 2, alvo.top - jogador.rect.height + 6))
    jogador.vy = 300


class TesteMapas(unittest.TestCase):
    def test_todas_as_fases_bem_formadas(self):
        for dados in FASES:
            mapa = dados["mapa"]
            self.assertEqual(len(mapa), 15, dados["nome"])
            self.assertEqual(len({len(linha) for linha in mapa}), 1, dados["nome"])
            texto = "".join(mapa)
            self.assertEqual(texto.count("P"), 1, dados["nome"])
            self.assertEqual(texto.count("F"), 1, dados["nome"])
            for chave in ("titulo", "texto", "dica", "tema"):
                self.assertTrue(dados[chave], f"{dados['nome']} sem {chave}")

    def test_so_a_ultima_fase_tem_chefe(self):
        chefes = [Nivel(d).chefe is not None for d in FASES]
        self.assertEqual(chefes, [False, False, False, True])

    def test_elementos_novos_aparecem_nas_fases_certas(self):
        n2, n3 = Nivel(FASES[1]), Nivel(FASES[2])
        self.assertTrue(n2.espectros and n2.frageis)
        self.assertTrue(n3.lava and n3.espectros)
        self.assertFalse(Nivel(FASES[0]).espectros)   # fase 1 é o "tutorial"

    def test_dificuldade_cresce(self):
        gastos = [d["gasto_brasa"] for d in FASES[:3]]
        self.assertEqual(gastos, sorted(gastos))
        self.assertLess(gastos[0], gastos[2])

    def test_lenha_e_inimigos_fora_das_paredes(self):
        for dados in FASES:
            n = Nivel(dados)
            for lenha in n.lenhas:
                self.assertEqual(lenha.collidelist(n.retangulos_solidos), -1, dados["nome"])
            for pos in n.espectros:
                r = pygame.Rect(0, 0, Espectro.LARGURA, Espectro.ALTURA)
                r.center = pos
                self.assertEqual(r.collidelist(n.retangulos_solidos), -1, dados["nome"])


class BaseFase(unittest.TestCase):
    INDICE = 0

    def setUp(self):
        random.seed(2026)   # inimigos/partículas sorteiam coisas: fixa para repetir igual
        self.jogo = Jogo()
        self.fase = Fase(self.jogo, self.INDICE)
        self.jogo.trocar_estado(self.fase)
        self.controle = Controle()
        self.fase.ler_controle = lambda: self.controle

    def tearDown(self):
        pygame.quit()

    def quadros(self, n):
        for _ in range(n):
            self.jogo.passo(DT)

    def robo(self, segundos=90):
        """Corre para a direita e pula diante de buraco, lava ou parede."""
        self.controle = Controle(direita=True, pulo_segurado=True)
        for _ in range(60 * segundos):
            if self.jogo.estado_atual is not self.fase:
                break
            j = self.fase.jogador
            frente = pygame.Rect(j.rect.right + 30, j.rect.bottom + 2, 4, 4)
            sem_chao = frente.collidelist(self.fase.solidos_atuais()) == -1
            lava = frente.collidelist(self.fase.nivel.lava) != -1
            if j.no_chao and (sem_chao or lava or abs(j.vx) < 5):
                j.pedir_pulo()
            self.jogo.passo(DT)
        return self.jogo.estado_atual


class TesteFasesVenciveis(unittest.TestCase):
    """Um robô simples atravessa as fases 1 a 3 (prova que dá para vencer)."""

    def _rodar(self, indice, com_inimigos):
        caso = BaseFase()
        caso.INDICE = indice
        caso.setUp()
        try:
            if not com_inimigos:
                caso.fase.espectros = []
            estado = caso.robo()
            self.assertIsInstance(estado, Historia, f"fase {indice + 1}: robô não chegou ao fim")
        finally:
            caso.tearDown()

    def test_fases_1_a_3_sem_inimigos(self):
        for i in range(3):
            self._rodar(i, com_inimigos=False)

    def test_fases_2_e_3_com_inimigos(self):
        for i in (1, 2):
            self._rodar(i, com_inimigos=True)


class TesteEspectro(BaseFase):
    INDICE = 1

    def test_patrulha_vai_e_volta(self):
        esp = Espectro((20 * T, 5 * T))
        xs = []
        for _ in range(60 * 12):
            esp.atualizar(DT, [])
            xs.append(esp.x)
        self.assertGreaterEqual(min(xs), esp.limite_esq - 5)
        self.assertLessEqual(max(xs), esp.limite_dir + 5)
        self.assertGreater(max(xs) - min(xs), 4 * T, "deveria percorrer a patrulha")

    def test_vira_ao_bater_na_parede(self):
        esp = Espectro((20 * T, 5 * T))
        esp.direcao = 1
        parede = pygame.Rect(21 * T, 4 * T, T, 3 * T)
        for _ in range(60):
            esp.atualizar(DT, [parede])
        self.assertEqual(esp.direcao, -1)
        self.assertFalse(esp.rect.colliderect(parede))

    def test_pisao_dissipa_e_quica(self):
        esp = self.fase.espectros[0]
        total = len(self.fase.espectros)
        colocar_em_cima(self.fase.jogador, esp.rect)
        brasa = self.fase.jogador.brasa
        self.quadros(1)
        self.assertEqual(len(self.fase.espectros), total - 1)
        self.assertEqual(self.fase.espectros_dissipados, 1)
        self.assertLess(self.fase.jogador.vy, 0, "deveria quicar para cima")
        self.assertGreater(self.fase.jogador.brasa, brasa - 1, "pisão não causa dano")

    def test_encostar_de_lado_machuca_empurra_e_protege(self):
        esp = self.fase.espectros[0]
        j = self.fase.jogador
        j.reposicionar((esp.rect.left - 10, esp.rect.bottom - j.rect.height))
        brasa = j.brasa
        self.quadros(1)
        self.assertLess(j.brasa, brasa - config.DANO_ESPECTRO + 1)
        self.assertTrue(j.invulneravel)
        self.assertLess(j.vx, 0, "deveria ser empurrado para longe")
        # Encostar de novo logo em seguida NÃO tira mais brasa (invulnerável)
        brasa = j.brasa
        j.reposicionar((esp.rect.left - 10, esp.rect.bottom - j.rect.height))
        self.quadros(1)
        self.assertGreater(j.brasa, brasa - 1)


class TesteTabuaELava(BaseFase):
    INDICE = 2

    def test_ciclo_da_tabua(self):
        tabua = TabuaFragil(pygame.Rect(0, 0, T, 22))
        longe = pygame.Rect(500, 500, 10, 10)
        self.assertTrue(tabua.pisar())
        self.assertFalse(tabua.pisar(), "só começa a tremer uma vez")
        self.assertTrue(tabua.solida)
        eventos = [tabua.atualizar(DT, longe) for _ in range(int(config.TEMPO_TABUA_TREMER / DT) + 2)]
        self.assertIn("desabou", eventos)
        self.assertFalse(tabua.solida)
        eventos = [tabua.atualizar(DT, longe) for _ in range(int(config.TEMPO_TABUA_VOLTAR / DT) + 2)]
        self.assertIn("voltou", eventos)
        self.assertTrue(tabua.solida)

    def test_tabua_nao_volta_em_cima_do_jogador(self):
        tabua = TabuaFragil(pygame.Rect(0, 0, T, 22))
        tabua.pisar()
        for _ in range(int((config.TEMPO_TABUA_TREMER + config.TEMPO_TABUA_VOLTAR) / DT) + 10):
            tabua.atualizar(DT, pygame.Rect(5, 5, 10, 10))
        self.assertFalse(tabua.solida)

    def test_pisar_na_tabua_derruba_ela(self):
        tabua = self.fase.tabuas[0]
        j = self.fase.jogador
        j.reposicionar((tabua.rect.x + 4, tabua.rect.top - j.rect.height))
        self.quadros(int(config.TEMPO_TABUA_TREMER / DT) + 5)
        self.assertFalse(tabua.solida)

    def test_ponto_seguro_nunca_em_tabua(self):
        tabua = self.fase.tabuas[0]
        j = self.fase.jogador
        self.quadros(5)
        seguro = self.fase.ponto_seguro
        j.reposicionar((tabua.rect.x + 4, tabua.rect.top - j.rect.height))
        self.quadros(3)
        self.assertEqual(self.fase.ponto_seguro, seguro)

    def test_lava_custa_brasa_e_volta(self):
        self.quadros(5)
        seguro = self.fase.ponto_seguro
        lava = self.fase.nivel.lava[0]
        j = self.fase.jogador
        j.reposicionar((lava.x + 4, lava.y - j.rect.height + 14))
        brasa = j.brasa
        self.quadros(1)
        self.assertLess(j.brasa, brasa - config.DANO_LAVA + 1)
        self.assertEqual(j.rect.topleft, seguro)


class TesteChefe(BaseFase):
    INDICE = 3

    def ir_para_arena(self):
        c = self.fase.chefe
        j = self.fase.jogador
        j.reposicionar((c.arena[0] + T, c.chao_y - j.rect.height))
        self.quadros(1)

    def esperar_estado(self, estado, limite=10):
        for _ in range(int(limite / DT)):
            if self.fase.chefe.estado == estado:
                return
            # deixa o jogador longe para não apanhar
            j = self.fase.jogador
            j.tempo_piscar = 1.0
            j.brasa = config.BRASA_MAX
            self.jogo.passo(DT)
        self.fail(f"chefe não chegou ao estado {estado} (está {self.fase.chefe.estado})")

    def test_espera_ate_o_jogador_chegar(self):
        self.quadros(30)
        self.assertEqual(self.fase.chefe.estado, Chefe.ESPERA)
        self.ir_para_arena()
        self.assertTrue(self.fase.chefe.ativo)
        self.assertEqual(self.jogo.audio.musica_atual, "chefe")

    def test_ciclo_de_ataque(self):
        self.ir_para_arena()
        for estado in (Chefe.PREPARAR, Chefe.MERGULHO, Chefe.TONTO):
            self.esperar_estado(estado)
        self.assertEqual(self.fase.chefe.rect.bottom, self.fase.chefe.chao_y,
                         "tonto, o chefe fica apoiado no chão")
        self.assertFalse(self.fase.chefe.perigoso)
        for estado in (Chefe.SUBIR, Chefe.FLUTUAR):
            self.esperar_estado(estado)

    def test_solta_bolas_de_cinza(self):
        self.ir_para_arena()
        vistos = 0
        for _ in range(int(2.5 / DT)):
            self.fase.jogador.tempo_piscar = 1.0
            self.jogo.passo(DT)
            vistos = max(vistos, len(self.fase.projeteis))
        self.assertGreater(vistos, 0)

    def test_so_leva_dano_quando_tonto(self):
        c = self.fase.chefe
        self.assertIsNone(c.atingir())
        self.ir_para_arena()
        self.assertIsNone(c.atingir())
        self.esperar_estado(Chefe.TONTO)
        self.assertEqual(c.atingir(), "atingido")
        self.assertEqual(c.vida, config.VIDA_CHEFE - 1)
        self.assertGreater(c.ritmo, 1.0, "fica mais rápido a cada acerto")

    def test_vencer_o_chefe_libera_a_arvore(self):
        c = self.fase.chefe
        j = self.fase.jogador
        obj = self.fase.nivel.objetivo
        # Antes de vencer, encostar na árvore NÃO termina a fase
        j.reposicionar((obj.x, obj.bottom - j.rect.height))
        self.quadros(1)
        self.assertIs(self.jogo.estado_atual, self.fase)
        self.assertFalse(self.fase.objetivo_liberado)

        self.ir_para_arena()
        lenha_antes = self.fase.lenha_total
        for golpe in range(config.VIDA_CHEFE):
            self.esperar_estado(Chefe.TONTO, limite=15)
            colocar_em_cima(j, c.rect)
            j.tempo_piscar = 0
            self.quadros(1)
            self.assertEqual(c.vida, config.VIDA_CHEFE - golpe - 1)
        self.assertEqual(c.estado, Chefe.DERROTADO)
        self.assertEqual(self.fase.lenha_total, lenha_antes + config.VIDA_CHEFE - 1,
                         "cada acerto (menos o último) solta uma lenha")
        self.assertTrue(self.fase.objetivo_liberado)
        self.quadros(int(Chefe.TEMPO_SUMIR / DT) + 2)
        self.assertTrue(c.sumiu)

        j.reposicionar((obj.x, obj.bottom - j.rect.height))
        self.quadros(1)
        self.assertIsInstance(self.jogo.estado_atual, Historia)   # epílogo
        self.assertEqual(self.jogo.estado_atual.quadros, EPILOGO)


class TesteHistoria(unittest.TestCase):
    def setUp(self):
        self.jogo = Jogo()
        self.fim = object()
        self.chamado = []
        quadros = [{"titulo": "A", "texto": "Texto um bem comprido."},
                   {"titulo": "B", "texto": "Dois.", "dica": "Uma dica."}]
        self.h = Historia(self.jogo, quadros, ao_terminar=lambda: self._fim())
        self.jogo.trocar_estado(self.h)

    def _fim(self):
        self.chamado.append(True)
        from src.estados.menu import Menu
        return Menu(self.jogo)

    def tearDown(self):
        pygame.quit()

    def test_maquina_de_escrever(self):
        self.jogo.passo(DT)
        self.assertFalse(self.h.texto_completo)
        self.assertLess(self.h.letras_visiveis, len("Texto um bem comprido."))
        for _ in range(int(2 * 60)):
            self.jogo.passo(DT)
        self.assertTrue(self.h.texto_completo)

    def test_enter_completa_depois_avanca(self):
        tecla(self.jogo, pygame.K_RETURN)
        self.assertEqual(self.h.indice, 0)
        self.assertTrue(self.h.texto_completo)
        tecla(self.jogo, pygame.K_RETURN)
        self.assertEqual(self.h.indice, 1)
        self.assertFalse(self.h.texto_completo)

    def test_enter_no_ultimo_quadro_termina(self):
        for _ in range(4):
            tecla(self.jogo, pygame.K_RETURN)
        self.assertEqual(self.chamado, [True])

    def test_esc_pula_tudo(self):
        tecla(self.jogo, pygame.K_ESCAPE)
        self.assertEqual(self.chamado, [True])

    def test_textos_da_historia_cabem_na_tela(self):
        from src.ui import quebrar_linhas
        for q in INTRODUCAO + EPILOGO:
            self.assertLessEqual(len(quebrar_linhas(q["texto"], 36, 760)), 4, q["titulo"])


class TesteCampanha(unittest.TestCase):
    def setUp(self):
        self.jogo = Jogo()

    def tearDown(self):
        pygame.quit()

    def test_jogo_completo_soma_lenha_e_tempo(self):
        tecla(self.jogo, pygame.K_RETURN)               # Jogar
        for indice in range(len(FASES)):
            tecla(self.jogo, pygame.K_ESCAPE)            # pula a história / cartão
            fase = self.jogo.estado_atual
            self.assertIsInstance(fase, Fase)
            self.assertEqual(fase.indice, indice)
            fase.lenha_coletada = 2
            fase.tempo = 10.0
            fase.terminar(venceu=True)
        self.assertIsInstance(self.jogo.estado_atual, Historia)   # epílogo
        tecla(self.jogo, pygame.K_ESCAPE)
        fim = self.jogo.estado_atual
        self.assertIsInstance(fim, Fim)
        self.assertTrue(fim.venceu)
        self.assertEqual(fim.campanha.lenha, 2 * len(FASES))
        self.assertAlmostEqual(fim.campanha.tempo, 10.0 * len(FASES))

    def test_derrota_permite_tentar_a_mesma_fase(self):
        self.jogo.trocar_estado(Fase(self.jogo, 2, Campanha(indice=2, lenha=7, tempo=50)))
        self.jogo.estado_atual.terminar(venceu=False)
        fim = self.jogo.estado_atual
        self.assertFalse(fim.venceu)
        self.assertEqual(fim.opcoes.opcoes[0], Fim.TENTAR_DE_NOVO)
        tecla(self.jogo, pygame.K_RETURN)
        nova = self.jogo.estado_atual
        self.assertIsInstance(nova, Fase)
        self.assertEqual(nova.indice, 2)
        self.assertEqual(nova.campanha.lenha, 7, "mantém o progresso das fases anteriores")

    def test_reiniciar_na_pausa_mantem_a_fase(self):
        self.jogo.trocar_estado(Fase(self.jogo, 1))
        self.jogo.empilhar(Pausa(self.jogo))
        tecla(self.jogo, pygame.K_DOWN)
        tecla(self.jogo, pygame.K_RETURN)
        self.assertIsInstance(self.jogo.estado_atual, Fase)
        self.assertEqual(self.jogo.estado_atual.indice, 1)

    def test_vitoria_jogar_de_novo_comeca_na_fase_1(self):
        self.jogo.trocar_estado(Fim(self.jogo, venceu=True, campanha=Campanha(3, 20, 300)))
        tecla(self.jogo, pygame.K_RETURN)
        self.assertIsInstance(self.jogo.estado_atual, Historia)
        tecla(self.jogo, pygame.K_ESCAPE)
        self.assertEqual(self.jogo.estado_atual.indice, 0)

    def test_todas_as_fases_desenham(self):
        """Roda quadros de cada fase (inclui desenho de lava, chefe, tábuas...)."""
        for i in range(len(FASES)):
            fase = Fase(self.jogo, i)
            self.jogo.trocar_estado(fase)
            fase.ler_controle = lambda: Controle(direita=True)
            for _ in range(30):
                self.jogo.passo(DT)
        for venceu in (True, False):
            self.jogo.trocar_estado(Fim(self.jogo, venceu, Campanha(2)))
            self.jogo.passo(DT)


if __name__ == "__main__":
    unittest.main()
