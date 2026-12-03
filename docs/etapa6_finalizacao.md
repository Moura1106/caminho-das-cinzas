# Etapa 6: Finalização (recorde, dificuldade e documentação)

## O que foi feito
- **Recorde salvo em arquivo (`dados_jogo.json`):** guarda o menor tempo para vencer o jogo, separado por dificuldade. Aparece no menu e na tela de vitória, que mostra "NOVO RECORDE!" piscando.
- **Dificuldade (Fácil, Normal, Difícil):** escolhida no menu com ← e → e lembrada na próxima vez que o jogo abrir. Muda a velocidade com que a brasa apaga e o dano dos perigos.
- **README** com descrição, instruções, controles, regras, créditos e capturas.
- **Capturas de tela** (8 PNG) e um **GIF** do jogo rodando, em `docs/capturas/`.
- **Sprites exportados como PNG** em `assets/img/`, para mostrar toda a arte criada.
- **Instruções testadas numa instalação limpa:** ambiente virtual novo, só com o `requirements.txt`. Os 115 testes passaram e o jogo abriu e rodou.
- 16 testes novos, totalizando 115.

## Arquivos novos ou alterados
| Arquivo | Para que serve |
|---|---|
| `src/dados.py` | Lê e grava o recorde e a dificuldade em JSON, sem quebrar se o arquivo faltar ou estiver corrompido. |
| `src/config.py` | Tabela `DIFICULDADES` com os multiplicadores de gasto e de dano. |
| `src/campanha.py` | A campanha guarda a dificuldade, que fica fixa durante a partida inteira. |
| `src/estados/menu.py` | Opção "Dificuldade: < Normal >" e a linha do recorde. |
| `src/estados/fim.py` | Registra o recorde ao vencer e mostra as estatísticas. |
| `testes/__init__.py` | Faz os testes usarem um arquivo temporário, para **nunca** apagar o recorde de verdade. |
| `ferramentas/exportar_sprites.py` | Gera `assets/img/*.png`. |
| `ferramentas/gerar_capturas.py` | Gera `docs/capturas/` (um robô joga sozinho enquanto as fotos são tiradas). |
| `README.md` | Documento principal do projeto. |

## Conceito 1: salvar dados em arquivo (persistência)
O recorde precisa sobreviver ao fechamento do jogo, então é gravado em **JSON**, um formato de texto que dá para abrir no Bloco de Notas:

```json
{ "dificuldade": "normal", "recordes": { "normal": { "tempo": 412.3, "lenha": 31 } } }
```

**Robustez:**
- **arquivo ausente ou corrompido:** o jogo usa os valores padrão;
- **valores inválidos:** são ignorados um por um;
- **gravação segura:** a gravação é feita num arquivo `.tmp` e depois **trocada** pelo definitivo (`os.replace`). Se o jogo fechar no meio, o recorde antigo não se perde.

## Conceito 2: dificuldade por multiplicadores
Em vez de criar fases diferentes para cada dificuldade, os números existentes são **multiplicados**:
- **gasto:** quanto mais alto, mais rápido a brasa apaga;
- **dano:** quanto mais alto, mais brasa as quedas e os inimigos tiram.

A dificuldade é guardada na `Campanha` no começo da partida. Assim, "Tentar de novo" e "Jogar de novo" mantêm a mesma escolha, e o recorde fica na dificuldade certa.
