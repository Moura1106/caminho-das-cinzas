"""Gera as capturas de tela e o GIF usados no README.

Para rodar:  python ferramentas/gerar_capturas.py
Saída: docs/capturas/*.png e docs/capturas/jogando.gif

Um "robô" joga sozinho (corre e pula) enquanto as imagens são tiradas.
O GIF precisa da biblioteca Pillow (pip install pillow); sem ela, só os PNG.
"""
import os
import random
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
# Não mexe no recorde de verdade de quem joga
os.environ["CINZAS_ARQUIVO_DADOS"] = os.path.join(tempfile.mkdtemp(), "dados.json")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import pygame  # noqa: E402

from src.campanha import EPILOGO, INTRODUCAO, Campanha  # noqa: E402
from src.entidades.inimigos import Chefe  # noqa: E402
from src.entidades.jogador import Controle  # noqa: E402
from src.estados.fase import Fase  # noqa: E402
from src.estados.fim import Fim  # noqa: E402
from src.estados.historia import Historia  # noqa: E402
from src.estados.menu import Menu  # noqa: E402
from src.jogo import Jogo  # noqa: E402

PASTA = RAIZ / "docs" / "capturas"
DT = 1 / 60


def quadros(jogo, n):
    for _ in range(n):
        jogo.passo(DT)


def foto(jogo, nome):
    pygame.image.save(jogo.tela, str(PASTA / f"{nome}.png"))
    print(f"  {nome}.png")


def robo_um_quadro(fase):
    """Corre para a direita e pula diante de buraco, lava ou parede."""
    j = fase.jogador
    frente = pygame.Rect(j.rect.right + 30, j.rect.bottom + 2, 4, 4)
    sem_chao = frente.collidelist(fase.solidos_atuais()) == -1
    lava = frente.collidelist(fase.nivel.lava) != -1
    if j.no_chao and (sem_chao or lava or abs(j.vx) < 5):
        j.pedir_pulo()


def jogar_fase(jogo, indice, segundos, ao_quadro=None):
    fase = Fase(jogo, indice)
    jogo.trocar_estado(fase)
    controle = Controle(direita=True, pulo_segurado=True)
    fase.ler_controle = lambda: controle
    for q in range(int(segundos / DT)):
        if jogo.estado_atual is not fase:
            break
        robo_um_quadro(fase)
        jogo.passo(DT)
        if ao_quadro:
            ao_quadro(q, fase)
    return fase


def main():
    random.seed(7)
    PASTA.mkdir(parents=True, exist_ok=True)
    print(f"Gerando capturas em {PASTA} ...")
    jogo = Jogo()

    quadros(jogo, 90)
    foto(jogo, "01_menu")

    jogo.trocar_estado(Historia(jogo, INTRODUCAO, lambda: Menu(jogo)))
    quadros(jogo, 150)
    foto(jogo, "02_introducao")

    jogar_fase(jogo, 0, 4.2)
    foto(jogo, "03_fase1_floresta")
    jogar_fase(jogo, 1, 6.3)
    foto(jogo, "04_fase2_vila")
    jogar_fase(jogo, 2, 7.8)
    foto(jogo, "05_fase3_caverna")

    # Chefe: leva o guardião para a arena e espera o mergulho
    fase = Fase(jogo, 3)
    jogo.trocar_estado(fase)
    fase.ler_controle = lambda: Controle()
    fase.jogador.reposicionar((fase.chefe.arena[0] + 60, fase.chefe.chao_y - 40))
    for _ in range(int(12 / DT)):
        fase.jogador.tempo_piscar = 0.0
        fase.jogador.brasa = 90
        jogo.passo(DT)
        if fase.chefe.estado == Chefe.TONTO:
            break
    quadros(jogo, 10)
    foto(jogo, "06_fase4_chefe")

    jogo.trocar_estado(Historia(jogo, EPILOGO, lambda: Menu(jogo)))
    quadros(jogo, 200)
    foto(jogo, "07_epilogo")
    jogo.trocar_estado(Fim(jogo, True, Campanha(3, lenha=31, tempo=412)))
    quadros(jogo, 40)
    foto(jogo, "08_vitoria")

    # GIF: alguns segundos da fase 2 (metade do tamanho, 15 quadros/s)
    try:
        from PIL import Image
    except ImportError:
        print("  (Pillow não instalado: GIF não gerado)")
        pygame.quit()
        return
    imagens = []

    def guardar(q, _fase):
        if q % 4 == 0:
            menor = pygame.transform.smoothscale(jogo.tela, (480, 270))
            imagens.append(Image.frombytes("RGB", menor.get_size(),
                                           pygame.image.tobytes(menor, "RGB")))
    jogar_fase(jogo, 1, 6.5, ao_quadro=guardar)
    imagens[0].save(PASTA / "jogando.gif", save_all=True, append_images=imagens[1:],
                    duration=67, loop=0, optimize=True)
    print(f"  jogando.gif ({len(imagens)} quadros)")
    pygame.quit()
    print("Pronto.")


if __name__ == "__main__":
    main()
