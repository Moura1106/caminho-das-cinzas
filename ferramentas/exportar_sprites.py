"""Exporta os sprites (desenhados por código em src/sprites.py) como PNG.

Para rodar:  python ferramentas/exportar_sprites.py
Saída: assets/img/*.png

O jogo NÃO precisa destes arquivos: ele cria os sprites na memória ao abrir.
As imagens servem para documentação, para o grupo ver a arte separada e
para a pasta de assets mostrar tudo o que foi criado pelo grupo.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import pygame  # noqa: E402

from src import sprites  # noqa: E402

PASTA = RAIZ / "assets" / "img"
AMPLIAR = 2   # salva 2x maior para ver melhor os pixels


def salvar(nome, superficie, ampliar=AMPLIAR):
    if ampliar != 1:
        superficie = pygame.transform.scale_by(superficie, ampliar)
    pygame.image.save(superficie, str(PASTA / f"{nome}.png"))
    print(f"  {nome}.png")


def folha(quadros, espaco=4):
    """Junta vários quadros lado a lado numa "folha de sprites"."""
    larg = sum(q.get_width() for q in quadros) + espaco * (len(quadros) - 1)
    alt = max(q.get_height() for q in quadros)
    sup = pygame.Surface((larg, alt), pygame.SRCALPHA)
    x = 0
    for q in quadros:
        sup.blit(q, (x, 0))
        x += q.get_width() + espaco
    return sup


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    PASTA.mkdir(parents=True, exist_ok=True)
    print(f"Exportando sprites para {PASTA} ...")
    g = sprites.guardiao()
    salvar("guardiao_parado", g["parado"][True][0])
    salvar("guardiao_andar_4_quadros", folha(g["andar"][True]))
    salvar("guardiao_pulo_e_queda", folha(g["pulo"][True] + g["queda"][True]))
    salvar("espectro_2_quadros", folha(sprites.espectro()[True]))
    salvar("lenha", sprites.lenha())
    for tema in sprites.TEMAS_BLOCO:
        salvar(f"bloco_{tema}", folha([sprites.bloco_rocha(True, v, tema) for v in range(4)]))
    salvar("prancha", sprites.prancha())
    salvar("prancha_rachada", sprites.prancha_rachada())
    salvar("lava_8_quadros", folha([sprites.lava(True, q, 0) for q in range(sprites.QUADROS_LAVA)]))
    salvar("arco_fim_de_fase", sprites.arco())
    salvar("arvore_mae_seca", sprites.arvore_mae(False), ampliar=1)
    salvar("arvore_mae_viva", sprites.arvore_mae(True), ampliar=1)
    salvar("devorador_de_cinzas", folha([sprites.chefe(0.0, False, 0), sprites.chefe(0.0, True, 0)]))
    pygame.quit()
    print("Pronto.")


if __name__ == "__main__":
    main()
