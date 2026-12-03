"""Estado base: o "molde" que toda tela do jogo segue."""


class Estado:
    # True quando a tela de baixo deve continuar aparecendo (ex.: pausa).
    transparente = False

    def __init__(self, jogo):
        self.jogo = jogo

    def tratar_evento(self, evento):
        """Recebe cada evento de teclado/janela."""

    def atualizar(self, dt):
        """Avança a lógica. `dt` = segundos desde o último quadro."""

    def desenhar(self, tela):
        """Pinta a tela."""
