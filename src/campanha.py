"""Campanha: a história do jogo e o caminho de uma fase para a outra.

FLUXO:
    Menu -> Introdução (história) + cartão da Fase 1 -> Fase 1
         -> cartão da Fase 2 -> Fase 2 -> ... -> Fase 4 (chefe)
         -> Epílogo (final de vitória) -> tela de Fim
    Se a brasa apagar: tela de Fim (final de derrota) -> "Tentar de novo"
    recomeça a MESMA fase (não precisa voltar ao início).
"""
from dataclasses import dataclass, replace

from src import config
from src.fases import FASES

# ----- Textos da história (aparecem DENTRO do jogo) -----

INTRODUCAO = [
    {"titulo": "Caminho das Cinzas", "tema": "floresta",
     "texto": "Por séculos, a Árvore-Mãe guardou a vida da Grande Floresta. "
              "Das suas raízes nasciam os rios, as folhas e os bichos."},
    {"titulo": "O Devorador", "tema": "floresta",
     "texto": "Até a noite em que o Devorador de Cinzas despertou e espalhou "
              "o fogo que consumiu tudo. Onde havia verde, ficou só cinza."},
    {"titulo": "A última brasa", "tema": "floresta",
     "texto": "Da floresta restou uma única brasa viva, e um guardião para carregá-la."},
    {"titulo": "A missão", "tema": "floresta",
     "texto": "Se a brasa chegar à Árvore-Mãe, a vida renasce. "
              "Se ela se apagar no caminho... tudo vira cinza.",
     "dica": "A brasa é a sua vida e o seu tempo: ela apaga sozinha. Junte lenha!"},
]

EPILOGO = [
    {"titulo": "As raízes", "tema": "arvore",
     "texto": "Com o Devorador desfeito em pó, o guardião encosta a brasa nas raízes da Árvore-Mãe."},
    {"titulo": "O renascer", "tema": "arvore",
     "texto": "A chama corre pelo tronco seco, e as folhas voltam a brotar, uma a uma, "
              "como se a árvore despertasse de um longo sono."},
    {"titulo": "Um novo caminho", "tema": "arvore",
     "texto": "Onde antes só havia cinza, nasce um novo caminho: o caminho da vida."},
]


@dataclass
class Campanha:
    """Progresso da partida: em que fase está e o que já acumulou."""
    indice: int = 0       # fase atual (0 = Fase 1)
    lenha: int = 0        # lenha recolhida nas fases já vencidas
    tempo: float = 0.0    # tempo somado das fases já vencidas
    dificuldade: str = config.DIFICULDADE_PADRAO   # fixa durante a partida inteira

    @property
    def ajustes(self):
        """Multiplicadores da dificuldade: {"gasto": ..., "dano": ...}."""
        return config.DIFICULDADES[self.dificuldade]

    @property
    def ultima_fase(self):
        return self.indice == len(FASES) - 1


def cartao_da_fase(indice):
    """O "cartão" de abertura de uma fase: título, frase da história e dica."""
    dados = FASES[indice]
    return {"titulo": f"Fase {indice + 1}: {dados['titulo']}", "tema": dados["tema"],
            "texto": dados["texto"], "dica": dados["dica"]}


# ----- Transições (cada função devolve o PRÓXIMO estado) -----

def novo_jogo(jogo):
    """Introdução completa + cartão da Fase 1."""
    from src.estados.historia import Historia
    campanha = Campanha(dificuldade=jogo.dificuldade)
    return Historia(jogo, INTRODUCAO + [cartao_da_fase(0)],
                    ao_terminar=lambda: _criar_fase(jogo, campanha))


def abrir_fase(jogo, campanha):
    """Cartão da fase + a fase."""
    from src.estados.historia import Historia
    return Historia(jogo, [cartao_da_fase(campanha.indice)],
                    ao_terminar=lambda: _criar_fase(jogo, campanha))


def fase_concluida(jogo, fase):
    """Soma o resultado da fase e vai para a próxima (ou para o final)."""
    from src.estados.fim import Fim
    from src.estados.historia import Historia
    acumulado = replace(fase.campanha,
                        lenha=fase.campanha.lenha + fase.lenha_coletada,
                        tempo=fase.campanha.tempo + fase.tempo)
    if acumulado.ultima_fase:
        return Historia(jogo, EPILOGO,
                        ao_terminar=lambda: Fim(jogo, venceu=True, campanha=acumulado))
    return abrir_fase(jogo, replace(acumulado, indice=acumulado.indice + 1))


def fase_perdida(jogo, fase):
    from src.estados.fim import Fim
    return Fim(jogo, venceu=False, campanha=fase.campanha)


def _criar_fase(jogo, campanha):
    from src.estados.fase import Fase
    return Fase(jogo, campanha.indice, campanha)
