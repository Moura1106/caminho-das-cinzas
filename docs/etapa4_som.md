# Etapa 4: Som

## O que foi feito
- **Todos os sons foram criados por síntese**, ou seja, por matemática, no script `ferramentas/gerar_sons.py`. Nenhum som é de terceiros, então não há licença para declarar.
- **9 efeitos:** pulo, pouso, lenha, dano, vitória, derrota, selecionar, confirmar e pausa.
- **2 músicas em loop:**
  - menu: Lá menor, 70 BPM, lenta e melancólica;
  - partida: Ré menor, 100 BPM, pulsante e tensa.
- **Crepitar da brasa** em loop. O volume acompanha a força da brasa, então o som também "apaga".
- **Teclas globais**, que funcionam em qualquer tela: M liga e desliga o som, `-` e `+` ajustam o volume de 10 em 10%, com aviso na tela.
- **Na pausa,** a música abaixa e o crepitar silencia.
- **No fim de jogo,** toca o tema de vitória ou derrota e depois volta a música do menu.
- **Sem dispositivo de som** (ou se faltar um arquivo), o jogo continua funcionando em silêncio.
- 19 testes novos, totalizando 68.

## Arquivos novos ou alterados
| Arquivo | Para que serve |
|---|---|
| `ferramentas/gerar_sons.py` | Gera todos os `.wav`. Rodar com `python ferramentas/gerar_sons.py`. |
| `assets/sons/*.wav` | Os 12 sons gerados, que já vão junto no projeto. |
| `src/audio.py` | Classe `Audio`: toca efeitos e música, controla volume, mudo, pausa e fogo. |
| `src/jogo.py` | Cria o `Audio`, trata as teclas M, `-` e `+` e desenha o aviso de volume. |
| `src/ui.py` | `ListaOpcoes` faz som ao navegar e ao confirmar. |
| `src/estados/*.py` | Cada tela dispara a sua música e os seus efeitos. |
| `testes/teste_etapa4.py` | Testes dos arquivos, do volume, da pausa e de qual som toca em cada ação. |

## Conceito 1: o que é um som digital
Um som é uma lista de números entre -1 e 1, as **amostras**. O jogo usa 22.050 amostras por segundo. A caixa de som empurra o ar conforme esses números.

## Conceito 2: síntese
- **Nota:** é uma onda repetida na frequência certa. O Lá central tem 440 Hz, e cada oitava acima dobra a frequência. A fórmula usada é `440 × 2^((nota − 69) / 12)`.
- **Timbre:** muda com o formato da onda. O **seno** é suave, como uma flauta. O **triângulo** é mais brilhante. A **quadrada** é "8 bits".
- **Envelope:** é o volume ao longo do tempo. Ele sobe rápido no ataque e desce no fim (liberação). Sem envelope, o som começa e termina com um "clique".
- **Ruído:** são números aleatórios. Filtrado para ficar mais grave, vira fogo, pancada e prato de bateria.
- **Sweep:** a frequência desliza durante o som. Subindo, vira o "pulo". Descendo, vira o "dano".

## Conceito 3: loop sem emenda
Uma música em loop precisa que o fim se encaixe no começo. O gerador cria a música com um "rabo" extra, onde as últimas notas continuam soando, e **soma esse rabo ao começo** (função `fechar_loop`). Um teste confere que não há salto brusco na emenda.

## Conceito 4: efeitos e música no pygame
- **`pygame.mixer.Sound`:** usado nos efeitos curtos. Fica na memória e vários podem tocar juntos.
- **`pygame.mixer.music`:** usado na trilha. É lida aos poucos do disco e toca uma faixa por vez, com fade.
- **Canal reservado:** o crepitar tem um canal só dele (`set_reserved(1)`), para nenhum efeito "roubar" o lugar dele.

## Conceito 5: mixagem equilibrada
Medimos a intensidade de cada arquivo em decibéis e ajustamos os volumes em `VOLUMES_EFEITOS`:
- sons que tocam o tempo todo, como o pulo, ficam mais baixos para não cansar;
- a recompensa (lenha) e o perigo (dano) se destacam;
- a música fica por baixo dos efeitos;
- o crepitar é um "tapete" de fundo.

## Problema técnico encontrado e resolvido
Durante os testes, o jogo **travava** às vezes ao sair da pausa.

**Causa:** `pygame.mixer.music.unpause()` trava se a música for pausada durante o fade de entrada.

**Solução:** a pausa não pausa a música de verdade. Ela só **abaixa o volume** para 35% e silencia o crepitar. Muitos jogos fazem isso, e o jogador continua percebendo que está em pausa.

**Verificação:**
- 30 rodadas seguidas passando por todas as transições de som, tanto no driver de teste quanto no driver de som real do Windows;
- a bateria completa de testes rodada 5 vezes seguidas, sem falha.

Foi a principal dificuldade técnica do projeto: um travamento intermitente que só os testes repetidos revelaram.

## Usabilidade aplicada
- **Opção de silenciar (M) e ajustar o volume (`-`/`+`)** em qualquer tela, com aviso visual do valor.
- **Controles de som visíveis:** aparecem no rodapé do menu e na pausa.
- **Feedback sonoro** em todas as ações, inclusive na navegação dos menus.
- **O som conta a história:** o crepitar enfraquece junto com a brasa, a vitória é um arpejo maior subindo e a derrota são notas menores descendo.
- **Robustez:** o jogo não quebra num computador sem som.

## Ligação com a próxima etapa
Na etapa 5 entram as fases 2 a 4 (vila em ruínas, caverna de lava e Árvore-Mãe), a tela de introdução com a história, os textos entre fases, os inimigos e perigos, a dificuldade crescente, o chefe e os dois finais.
