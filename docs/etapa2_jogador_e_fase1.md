# Etapa 2: Jogador e Fase 1

## O que foi feito
- **Guardião jogável:** andar, pular, colidir com chão, paredes e teto.
- **Fase 1 (Floresta Queimada):** mapa de 110 x 15 blocos com buracos, degraus, plataformas e 13 lenhas.
- **Câmera** que acompanha o jogador suavemente.
- **Brasa:** funciona como vida e tempo. Apaga sozinha, a lenha reaviva e cair num buraco custa brasa.
- **Vitória:** chegar à passagem de pedra no fim do mapa.
- **Derrota:** a brasa chegar a zero.
- **HUD:** barra da brasa, lenha coletada, tempo, nome da fase e dica de controles nos primeiros 8 segundos.
- **Pausa:** agora também mostra os controles.
- As teclas provisórias V e D foram removidas.
- 21 testes novos, totalizando 31.

## Arquivos novos ou alterados
| Arquivo | Para que serve |
|---|---|
| `src/config.py` | Constantes de física e da brasa, todas ajustáveis num lugar só. |
| `src/fases.py` | Mapas em texto e a classe `Nivel`, que transforma o texto em retângulos. |
| `src/entidades/jogador.py` | Física do guardião: `Controle`, aceleração, pulo e colisão. |
| `src/camera.py` | Deslocamento da tela para seguir o jogador. |
| `src/hud.py` | Desenho das informações por cima da partida. |
| `src/estados/fase.py` | Junta tudo e aplica as regras da brasa, da lenha, dos buracos e da vitória ou derrota. |
| `testes/teste_etapa2.py` | Testes de física, mapa, câmera e regras. |

## Conceito 1: mapa em texto (tilemap)
Cada caractere do mapa vira um bloco de 36 x 36 pixels: `#` é chão, `=` é plataforma, `L` é lenha, `P` é o início e `F` é o fim. As 15 linhas vezes 36 pixels dão os 540 pixels de altura da janela. Editar a fase é só mudar o texto.

## Conceito 2: física com velocidade e gravidade
A cada quadro:
1. A velocidade horizontal se **aproxima** da velocidade máxima, em vez de pular direto para ela. Isso dá aceleração e frenagem suaves, a sensação de "peso".
2. A gravidade soma à velocidade vertical: `vy += GRAVIDADE * dt`.
3. A posição muda: `x += vx * dt` e `y += vy * dt`.

A altura do pulo sai da fórmula `v² / (2g)`: 720² / (2 × 2000) ≈ 130 px ≈ 3,6 blocos. Por isso os muros do mapa têm no máximo 3 blocos.

## Conceito 3: colisão um eixo por vez
O guardião primeiro anda em **x** e corrige se entrou numa parede. Depois anda em **y** e corrige se entrou no chão ou no teto. Separando os eixos, sabemos de que lado bateu:
- descendo e bateu: está **no chão**, e pode pular;
- subindo e bateu: bateu **a cabeça**.

## Conceito 4: pulo "justo", usabilidade nos controles
Três técnicas comuns em platformers fazem o controle parecer responsivo:
- **Coyote time (0,1 s):** dá para pular logo depois de sair da beirada. Sem isso, o jogador sente que apertou e o jogo não obedeceu.
- **Buffer de pulo (0,12 s):** apertar o pulo um pouquinho antes de tocar o chão também vale.
- **Pulo variável:** soltar a tecla cedo faz um pulo curto, e segurar faz um pulo alto.

## Conceito 5: câmera
O mapa tem 3960 px de largura e a janela tem 960 px. Tudo é desenhado deslocado (`x - camera.x`). A câmera persegue o jogador andando uma fração da distância a cada quadro, o que deixa o movimento suave. Ela também não passa das bordas do mapa.

## Conceito 6: a brasa
| Regra | Valor |
|---|---|
| Começa com | 100 |
| Gasto | 2 por segundo |
| Lenha | +20, com máximo de 100 |
| Cair num buraco | -25 e volta ao último chão firme |
| Brasa abaixo de 30 | a barra fica vermelha, como alerta |
| Brasa em 0 | derrota |

A brasa é ao mesmo tempo vida e tempo, por isso **a mecânica conta a história**: o guardião está correndo contra o apagar da última chama.

## Usabilidade aplicada
- **Controles explicados dentro do jogo:** a dica aparece no início da fase e fica disponível na pausa.
- **Feedback:** a barra da brasa muda de cor no perigo, e o contador de lenha sobe ao coletar.
- **Punição leve:** cair num buraco não acaba o jogo. Só custa brasa e o jogador volta perto de onde caiu.
- **Dois esquemas de teclas:** WASD ou setas, para quem preferir cada um.

## Como testar
```
python -m unittest discover -s testes -p "teste_*.py" -t .
```
O teste `test_atravessar_a_fase_correndo_e_pulando` é um "robô" que corre e pula sozinho. Ele prova que a fase pode ser vencida: terminou em cerca de 15 segundos.

## Ligação com a próxima etapa
Na etapa 3 os retângulos viram sprites em pixel art, com animação de andar, partículas de fagulha, tremor de tela ao cair e cenário de fundo.
