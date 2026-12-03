# Etapa 1: Base do jogo (laço principal e estados)

## O que foi feito
- Estrutura de pastas do projeto.
- Janela do jogo e **laço principal** (game loop).
- **Máquina de estados** com 4 telas: Menu, Fase (provisória), Pausa e Fim.
- Navegação completa pelo teclado:
  - menu → jogar;
  - fase → pausar (ESC ou P) → continuar, reiniciar ou ir ao menu;
  - fim → jogar de novo ou ir ao menu.
- 10 testes automáticos que conferem esse fluxo.

## Arquivos
| Arquivo | Para que serve |
|---|---|
| `main.py` | Ponto de entrada. Só cria o `Jogo` e chama `executar()`. |
| `src/config.py` | Tamanho da janela, FPS e paleta de cores, tudo num lugar só. |
| `src/jogo.py` | Laço principal e pilha de estados. |
| `src/ui.py` | Peças de interface reaproveitadas: `desenhar_texto` e `ListaOpcoes`. |
| `src/estados/base.py` | Molde que toda tela segue: `tratar_evento`, `atualizar` e `desenhar`. |
| `src/estados/menu.py` | Tela inicial. |
| `src/estados/fase.py` | Partida. Por enquanto é provisória: V simula vitória e D simula derrota. |
| `src/estados/pausa.py` | Pausa por cima da fase. |
| `src/estados/fim.py` | Tela de vitória ou derrota. |
| `testes/teste_etapa1.py` | Testes do fluxo entre telas. |

## Conceito 1: o laço principal (game loop)
Todo jogo é um `while` que repete umas 60 vezes por segundo:

1. **Entrada:** lê o teclado e os eventos da janela.
2. **Atualização:** avança a lógica, como mover coisas e checar regras.
3. **Desenho:** pinta a tela inteira de novo.

Ele está em `Jogo.passo()` e `Jogo.executar()`.

**Por que o `dt` (delta time)?** `relogio.tick(60)` devolve quanto tempo passou desde o último quadro. As velocidades são multiplicadas por `dt`, então o jogo anda na mesma velocidade num PC rápido ou lento. O `min(dt, 0.05)` evita um salto enorme quando a janela trava, por exemplo ao ser arrastada.

## Conceito 2: estados (telas)
Cada tela é uma classe com os mesmos três métodos: `tratar_evento`, `atualizar` e `desenhar`. O `Jogo` não precisa saber qual tela está ativa, só chama esses métodos. Isso é **polimorfismo**.

## Conceito 3: a pilha de estados
Os estados ficam numa lista usada como **pilha**:

- `trocar_estado(x)`: esvazia a pilha e coloca `x`. Usado em menu → fase e fase → fim.
- `empilhar(x)`: coloca `x` por cima, **sem apagar** o de baixo. Usado na pausa.
- `desempilhar()`: tira o do topo e volta para o de baixo. Usado para continuar.

Só o estado do topo é atualizado, por isso a fase **congela** durante a pausa. A pausa tem `transparente = True`, então a fase continua sendo desenhada atrás dela, coberta por uma película escura.

## Usabilidade aplicada
- **Consistência:** todos os menus usam a mesma `ListaOpcoes`, com as mesmas teclas e o mesmo visual.
- **Feedback:** a opção selecionada fica laranja e entre setas.
- **Controles visíveis:** a dica das teclas aparece na própria tela.
- **Saídas claras:** ESC ou P pausa e despausa. Dá para reiniciar sem fechar o programa, como a regra exige.
- **Seleção circular:** apertar "cima" no primeiro item leva ao último.

## Como rodar
```
pip install -r requirements.txt
python main.py
```

## Como testar
```
python -m unittest discover -s testes -p "teste_*.py" -t .
```

## Ligação com a próxima etapa
Na etapa 2, a `Fase` provisória vira a fase de verdade, com o jogador, a física de pulo, as plataformas, a brasa como vida, a lenha e o HUD. As teclas V e D serão removidas.
