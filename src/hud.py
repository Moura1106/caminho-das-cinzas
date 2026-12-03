"""HUD: as informações por cima da partida (brasa, lenha, tempo, controles)."""
import pygame

from src import config, sprites
from src.ui import fonte

TEXTO_CONTROLES = "A/D ou setas: andar     Espaço, W ou seta p/ cima: pular     ESC/P: pausar"
TEXTO_SOM = "M: ligar/desligar som     - e +: volume"
TEMPO_DICA_CONTROLES = 8.0  # segundos que a dica fica na tela no início


def _escrever(tela, texto, tamanho, cor, **posicao):
    """Texto com sombra escura: continua legível sobre qualquer fundo."""
    sup = fonte(tamanho).render(texto, True, cor)
    sombra = fonte(tamanho).render(texto, True, (0, 0, 0))
    r = sup.get_rect(**posicao)
    tela.blit(sombra, r.move(2, 2))
    tela.blit(sup, r)


def _painel(tela, rect):
    """Fundo escuro semitransparente atrás das informações."""
    painel = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(painel, (0, 0, 0, 120), painel.get_rect(), border_radius=8)
    tela.blit(painel, rect)


def desenhar_hud(tela, fase):
    jogador = fase.jogador

    # --- Barra da brasa (canto superior esquerdo) ---
    _painel(tela, pygame.Rect(10, 8, 244, 50))
    x, y, larg, alt = 20, 32, 224, 16
    proporcao = max(0.0, jogador.brasa / config.BRASA_MAX)
    perigo = jogador.brasa < config.BRASA_ALERTA
    cor = config.COR_FOGO if perigo else config.COR_BRASA
    # Alerta: com a brasa baixa, a barra pisca (3 vezes por segundo)
    if perigo and int(fase.tempo * 6) % 2:
        cor = config.COR_BRASA
    _escrever(tela, "Brasa", 24, config.COR_TEXTO, bottomleft=(x, y - 2))
    pygame.draw.rect(tela, config.COR_CINZA_ESCURO, (x, y, larg, alt), border_radius=4)
    if proporcao > 0:
        pygame.draw.rect(tela, cor, (x, y, max(4, round(larg * proporcao)), alt), border_radius=4)
    pygame.draw.rect(tela, config.COR_CINZA_CLARO, (x, y, larg, alt), 2, border_radius=4)

    # --- Lenha e tempo (canto superior direito) ---
    _painel(tela, pygame.Rect(config.LARGURA - 160, 8, 150, 62))
    minutos, segundos = divmod(int(fase.tempo), 60)
    icone = sprites.lenha()
    tela.blit(icone, (config.LARGURA - 148, 16))
    _escrever(tela, f"{fase.lenha_coletada}/{fase.lenha_total}", 28,
              config.COR_TEXTO, topright=(config.LARGURA - 20, 14))
    _escrever(tela, f"Tempo {minutos:02d}:{segundos:02d}", 28,
              config.COR_TEXTO, topright=(config.LARGURA - 20, 42))

    # --- Nome da fase (topo, centro) ---
    _escrever(tela, fase.nivel.nome, 26, config.COR_CINZA_CLARO,
              midtop=(config.LARGURA // 2, 14))

    # --- Vida do chefe (só durante a luta) ---
    chefe = fase.chefe
    if chefe is not None and chefe.ativo:
        _escrever(tela, "Devorador de Cinzas", 26, config.COR_FOGO,
                  midtop=(config.LARGURA // 2, 44))
        larg_pedaco, esp = 70, 8
        total = config.VIDA_CHEFE * larg_pedaco + (config.VIDA_CHEFE - 1) * esp
        x0 = config.LARGURA // 2 - total // 2
        for i in range(config.VIDA_CHEFE):
            r = pygame.Rect(x0 + i * (larg_pedaco + esp), 68, larg_pedaco, 12)
            cheio = i < chefe.vida
            pygame.draw.rect(tela, config.COR_FOGO if cheio else config.COR_CINZA_ESCURO, r,
                             border_radius=3)
            pygame.draw.rect(tela, config.COR_CINZA_CLARO, r, 2, border_radius=3)

    # --- Dica de controles nos primeiros segundos ---
    # (não aparece se a pausa estiver por cima: ela já mostra os controles)
    if fase.tempo < TEMPO_DICA_CONTROLES and fase.jogo.estado_atual is fase:
        faixa = pygame.Surface((config.LARGURA, 34), pygame.SRCALPHA)
        faixa.fill((0, 0, 0, 170))
        tela.blit(faixa, (0, config.ALTURA - 34))
        _escrever(tela, TEXTO_CONTROLES, 24, config.COR_TEXTO,
                  center=(config.LARGURA // 2, config.ALTURA - 17))
