# Etapa 5: Fases 2 a 4, inimigos, chefe e história

## O que foi feito
- **História dentro do jogo:**
  - introdução em 4 quadros, com o texto aparecendo letra por letra;
  - um cartão de abertura antes de cada fase (título, frase da história e dica da mecânica nova);
  - epílogo em 3 quadros no final de vitória.
- **Fase 2, Vila em Ruínas:**
  - tábuas rachadas, que tremem e desabam quando pisadas e voltam depois de 3 segundos;
  - **espectros de cinza**, que patrulham e drenam a brasa ao encostar. Pular na cabeça deles os dissipa.
- **Fase 3, Caverna de Lava:** poços de lava animada, teto e estalactites, caverna mais escura iluminada pela lava, mais espectros e mais tábuas.
- **Fase 4, Árvore-Mãe:** luta contra o **Devorador de Cinzas**. A Árvore-Mãe só aceita a brasa depois da vitória.
- **Dificuldade crescente:** a brasa apaga a 2,0 / 2,4 / 2,8 por segundo nas fases 1 a 3, há menos lenha a cada fase e entram perigos novos.
- **Dois finais na tela:**
  - **vitória:** epílogo, "A vida renasce", lenha total e tempo total;
  - **derrota:** "O caminho virou cinza" e em que fase a brasa apagou, com a opção **"Tentar de novo"** na mesma fase.
- Cenário e blocos próprios para cada fase: casas em ruínas, caverna com estalactites e o amanhecer na Árvore-Mãe.
- **Sons novos:** pisão, tábua desabando, rugido, impacto, golpe no chefe e derrota do chefe, além da **música do chefe** (Mi menor, 132 BPM).
- 31 testes novos, totalizando 99.

## Arquivos novos ou alterados
| Arquivo | Para que serve |
|---|---|
| `src/fases.py` | 4 mapas, textos de cada fase, gasto de brasa e novos símbolos `~`, `^`, `E` e `B`. |
| `src/campanha.py` | Textos da introdução e do epílogo, e o fluxo de uma fase para a outra. |
| `src/estados/historia.py` | Tela de história com máquina de escrever. |
| `src/entidades/inimigos.py` | `Espectro`, `TabuaFragil`, `BolaDeCinza` e `Chefe` (máquina de estados). |
| `src/estados/fase.py` | Regras dos perigos, pisão, luta, troca de fase e desenho de tudo. |
| `src/estados/fim.py` | Os dois finais, "Tentar de novo" e as estatísticas. |
| `src/sprites.py` | Blocos por tema, tábua rachada, espectro, lava, Árvore-Mãe e chefe. |
| `src/cenario.py` | Fundo por tema: vila, caverna e amanhecer. |
| `testes/teste_etapa5.py` | Testes de mapas, inimigos, perigos, chefe, história e campanha. |

## Conceito 1: máquina de estados (o chefe)
O Devorador de Cinzas está sempre em **um** estado, e cada estado tem a sua regra:

```
espera -> flutuar -> preparar -> mergulho -> tonto -> subir -> flutuar ...
                                               |
                                 pisão na cabeça -> subir   (vida 0 -> derrotado)
```

| Estado | O que acontece |
|---|---|
| espera | Parado, até o jogador entrar na arena. |
| flutuar | Segue o jogador pelo alto e solta bolas de cinza. |
| preparar | Treme e ruge por 0,7 segundo. É um aviso para o jogador fugir. |
| mergulho | Desce rápido até o chão. A tela treme. |
| tonto | Fica no chão com olhos em "X", **vulnerável** e sem causar dano. |

A cada acerto o chefe fica 25% mais rápido, então a dificuldade cresce também durante a luta. Os acertos, menos o último, soltam uma lenha, para a luta ser justa.

O mesmo conceito aparece na tábua rachada (firme → tremendo → caída → firme) e na própria pilha de telas do jogo.

## Conceito 2: o pisão
O jogador acerta um inimigo se estiver **caindo** (`vy > 0`) e os pés estiverem no topo do inimigo (`pisou_em_cima` em `inimigos.py`). Se encostar de outro jeito, leva dano, é **empurrado** para longe e fica **1 segundo invulnerável**, piscando. Sem essa invulnerabilidade, o dano se repetiria a cada quadro enquanto os dois estão encostados.

## Conceito 3: campanha (fluxo entre fases)
`campanha.py` guarda o progresso: fase atual, lenha e tempo acumulados. Cada fase recebe o progresso **do início dela**, e isso permite:
- **"Tentar de novo"**, que recomeça a mesma fase sem perder o que foi feito antes;
- somar o total para a tela final.

## Conceito 4: design de fase testado por "robô"
Um robô simples corre para a direita e pula diante de buraco, lava ou parede. Ele **revelou armadilhas de design**: depois de um telhado alto vinha um chão curto e um buraco, então pular do telhado fazia cair dentro do buraco. Como o ponto de volta era o próprio telhado, o jogador podia cair em ciclo.

**Correção:** as partes altas viraram **plataformas de lançamento**, coladas ao buraco ou à lava. Agora o pulo natural atravessa.

**Resultado:**
- o robô vence as fases 1 a 3 mesmo sem desviar dos inimigos;
- um robô lutador vence o chefe em cerca de 21 segundos. Na fase 4 o gasto da brasa foi ajustado para 2,2, porque a dificuldade ali vem da luta.

## Usabilidade aplicada
- **Ensinar antes de cobrar:** cada fase abre com uma **dica** da mecânica nova, como "pule na cabeça dos espectros" ou "a lava consome a brasa".
- **Sinais visuais do perigo:**
  - as tábuas frágeis são mais claras e rachadas, e tremem antes de cair;
  - os olhos dos espectros brilham no escuro;
  - o chefe treme e ruge antes de mergulhar;
  - os olhos em "X" mostram a hora de atacar.
- **Barra de vida do chefe** no topo da tela.
- **Punição justa:** a derrota permite tentar de novo a mesma fase, e a pausa "Reiniciar" recomeça a fase atual.
- **História pulável:** Enter mostra o texto todo ou avança, e ESC pula, para quem já leu.

## Como a história aparece no jogo (critério de História)
| Parte | Onde aparece |
|---|---|
| **Premissa** | Introdução: o guardião, a última brasa e a Árvore-Mãe. |
| **Conflito** | O Devorador de Cinzas espalhou o fogo, e a brasa apaga sozinha. |
| **Apresentação** | Introdução, cartões entre fases, cenários que mudam e a luta final. |
| **Desfecho** | Dois finais: epílogo de vitória ("a vida renasce") ou derrota ("o caminho virou cinza"). |
| **Coerência** | A brasa é ao mesmo tempo vida, tempo e luz. A tela escurece e o crepitar some quando ela apaga. A Árvore-Mãe ganha brotos ao vencer. |

## Ligação com a próxima etapa
Na etapa 6 entram:
- recorde salvo em arquivo;
- opção de dificuldade;
- o README com os 10 itens obrigatórios;
- capturas de tela;
- a revisão final do projeto.
