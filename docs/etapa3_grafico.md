# Etapa 3: Gráfico

## O que foi feito
- **Sprites em pixel art desenhados por código:** o guardião (parado, 4 quadros de andar, pulo e queda), a lenha, os blocos de rocha com cinza, as pranchas de madeira queimada e o arco de pedra com luz verde.
- **Cenário em parallax:** céu enfumaçado, morros distantes, troncos queimados e flocos de cinza caindo.
- **Partículas:** fagulhas saindo da brasa, faíscas ao coletar lenha, poeira ao pular e pousar, e fumaça ao cair no buraco.
- **Feedback de dano:** tremor de tela e o guardião piscando por 1 segundo.
- **Iluminação:** a tela escurece conforme a brasa apaga, e só a luz da brasa ilumina em volta.
- **HUD:** painéis escuros, texto com sombra, ícone de lenha e a barra da brasa piscando quando está baixa.
- **Menu, pausa e fim no mesmo estilo da partida.** Na vitória sobem folhas verdes, e na derrota sobe só cinza.
- As plataformas de madeira ficaram finas (22 px), e a colisão acompanha o desenho.
- 18 testes novos, totalizando 49.

## Arquivos novos ou alterados
| Arquivo | Para que serve |
|---|---|
| `src/sprites.py` | Desenhos em texto e funções que os transformam em imagens. |
| `src/particulas.py` | Sistema de partículas. |
| `src/cenario.py` | Fundo em parallax, cinzas no ar, iluminação e fundo dos menus. |
| `src/camera.py` | Agora também faz o tremor de tela. |
| `src/entidades/jogador.py` | Animação, avisos de pulo e pouso, e piscar após dano. |
| `src/estados/fase.py` | Desenha tudo e dispara os efeitos. |
| `src/hud.py`, `src/ui.py` | Texto com sombra, painéis e alerta da brasa. |
| `testes/teste_etapa3.py` | Testes de sprites, animação, partículas, tremor e iluminação. |

## Conceito 1: pixel art em texto
Cada letra do desenho é um pixel, e a `PALETA` diz a cor de cada letra. Um trecho da cabeça do guardião:
```
"..khhhhhhk.."    k = contorno, h = capuz
"..khhsssek.."    s = pele, e = olho brilhando
```
O desenho de 12 x 20 é ampliado 2 vezes e vira 24 x 40, exatamente o tamanho da caixa de colisão do jogador. Não há imagem de terceiros, então **não há problema de licença**.

Para olhar para a esquerda, o mesmo quadro é **espelhado** com `pygame.transform.flip`.

## Conceito 2: animação por quadros
A animação de andar tem 4 quadros: passo, pernas juntas, outro passo, pernas juntas. O jogador guarda um "relógio" de animação, e o quadro mostrado é `int(relógio × 10) % 4`. O relógio anda **proporcional à velocidade**, então andar devagar gera passos lentos. No ar, o jogo usa o quadro de pulo (subindo) ou de queda (descendo).

## Conceito 3: parallax
O fundo tem camadas que andam a frações da velocidade da câmera:

| Camada | Velocidade |
|---|---|
| céu | parado |
| morros | 15% |
| troncos | 40% |
| fase | 100% |

O olho interpreta o que anda devagar como "longe". Essa é a profundidade de jogos 2D clássicos.

## Conceito 4: partículas
Uma partícula é um ponto com posição, velocidade, vida e cor. A cada quadro ela anda, sofre gravidade, encolhe e troca de cor, indo do amarelo ao vermelho, por exemplo. Quando a vida acaba, ela sai da lista. As fagulhas têm **gravidade negativa** para subirem como fogo de verdade. Existe um limite de 600 partículas para proteger o desempenho.

## Conceito 5: tremor de tela
`camera.tremer(9)` dá uma força de 9 pixels. A cada quadro a câmera sorteia um deslocamento entre -força e +força, e a força diminui até zero. O efeito dura cerca de 0,3 segundo. É um feedback forte de impacto.

## Conceito 6: iluminação com mistura de cores
- **Escuridão:** uma película preta semitransparente cobre a tela. Dela é **subtraído** um círculo em degradê (`BLEND_RGBA_SUB`) em volta da brasa. Quanto menos brasa, mais opaca a película.
- **Brilho:** círculos de luz são **somados** à tela (`BLEND_RGB_ADD`), clareando sem cobrir.

Isso faz **a mecânica, o gráfico e a história contarem a mesma coisa**: se a chama apaga, o mundo escurece.

## Usabilidade aplicada
- **Feedback em cada ação:** poeira no pulo e no pouso, faíscas na coleta, tremor e piscar no dano.
- **Legibilidade:** todo texto tem sombra e os números do HUD ficam sobre painéis escuros. A escuridão é desenhada **antes** do HUD, então o HUD nunca escurece.
- **Alerta:** a barra da brasa pisca abaixo de 30.
- **Telas no mesmo estilo:** o menu e o fim usam o mesmo cenário da partida.
- **Na pausa,** a dica de controles da fase é escondida para não aparecer duas vezes.

## Desempenho medido
Cada quadro leva em média 1,7 ms, e o limite para 60 FPS é 16,7 ms.

## Ligação com a próxima etapa
Na etapa 4 entra o som: efeitos sintetizados por código para pulo, coleta, dano, vitória e derrota, música diferente no menu e na partida, tecla M para silenciar e controle de volume.
