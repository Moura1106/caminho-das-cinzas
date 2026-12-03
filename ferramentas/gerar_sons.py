"""Gera TODOS os sons do jogo por síntese (matemática), sem arquivos de terceiros.

Para (re)gerar:  python ferramentas/gerar_sons.py
Saída: assets/sons/*.wav  (mono, 22050 Hz, 16 bits)

Como funciona a síntese:
- Um som é uma lista de números entre -1 e 1 (amostras), 22050 por segundo.
- Uma NOTA é uma onda periódica (seno, triângulo, quadrada) na frequência da
  nota, multiplicada por um ENVELOPE (volume que sobe e desce no tempo).
- RUÍDO (números aleatórios) filtrado vira chiado, fogo, pancadas e pratos.
- Tudo é somado ("mixado") num buffer e salvo em WAV.
"""
import math
import random
import struct
import wave
from pathlib import Path

TAXA = 22050  # amostras por segundo
PASTA = Path(__file__).resolve().parent.parent / "assets" / "sons"


# ---------------------------------------------------------------- utilidades

def freq_nota(midi):
    """Número MIDI -> frequência em Hz (69 = Lá 440 Hz; +12 = uma oitava acima)."""
    return 440.0 * 2 ** ((midi - 69) / 12)


def buffer(segundos):
    return [0.0] * int(segundos * TAXA)


def onda(tipo, fase):
    """Valor da onda numa fase (0 a 1 = um ciclo)."""
    fase %= 1.0
    if tipo == "seno":
        return math.sin(2 * math.pi * fase)
    if tipo == "triangulo":
        return 4 * abs(fase - 0.5) - 1
    if tipo == "quadrada":
        return 1.0 if fase < 0.5 else -1.0
    raise ValueError(tipo)


def tom(buf, inicio, dur, freq, tipo="seno", vol=0.5, ataque=0.01, liberacao=0.08,
        freq_fim=None, decaimento=0.0, vibrato=0.0):
    """Soma uma nota ao buffer.

    ataque/liberacao: segundos para o volume subir/descer (evita "clique").
    freq_fim: se dado, a frequência desliza até ele (efeito de "sweep").
    decaimento: o volume cai exponencialmente (som de corda/sino).
    vibrato: oscilação leve da afinação (deixa a melodia mais "viva").
    """
    freq_fim = freq if freq_fim is None else freq_fim
    i0, n = int(inicio * TAXA), int(dur * TAXA)
    fase = 0.0
    for k in range(n):
        if i0 + k >= len(buf):
            break
        t = k / TAXA
        f = freq + (freq_fim - freq) * (k / n)
        if vibrato:
            f *= 1 + vibrato * math.sin(2 * math.pi * 5.5 * t)
        fase += f / TAXA
        env = min(1.0, t / ataque) if ataque else 1.0
        restante = dur - t
        if restante < liberacao:
            env *= restante / liberacao
        if decaimento:
            env *= math.exp(-decaimento * t)
        buf[i0 + k] += onda(tipo, fase) * env * vol


def ruido(buf, inicio, dur, vol, rnd, filtro=1.0, decaimento=0.0, ataque=0.002):
    """Soma ruído ao buffer. `filtro` < 1 deixa o ruído mais grave (passa-baixa)."""
    i0, n = int(inicio * TAXA), int(dur * TAXA)
    anterior = 0.0
    for k in range(n):
        if i0 + k >= len(buf):
            break
        t = k / TAXA
        anterior += filtro * (rnd.uniform(-1, 1) - anterior)  # filtro de 1 polo
        env = (min(1.0, t / ataque) if ataque else 1.0)
        env *= math.exp(-decaimento * t) * min(1.0, (dur - t) / 0.01)
        buf[i0 + k] += anterior * env * vol


def fechar_loop(buf, segundos_loop):
    """Para músicas em loop: o "rabo" que passa do fim é somado ao começo.

    Assim a nota que soa no final continua no início da repetição,
    sem corte nem clique (loop "sem emenda").
    """
    n = int(segundos_loop * TAXA)
    for i in range(n, len(buf)):
        buf[i - n] += buf[i]
    return buf[:n]


def salvar(nome, buf, pico=0.8):
    """Normaliza (maior amplitude = pico) e grava WAV 16 bits."""
    maior = max(1e-9, max(abs(x) for x in buf))
    escala = pico / maior
    PASTA.mkdir(parents=True, exist_ok=True)
    with wave.open(str(PASTA / f"{nome}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(b"".join(struct.pack("<h", int(x * escala * 32767)) for x in buf))
    print(f"  {nome}.wav  ({len(buf) / TAXA:.2f} s)")


# ---------------------------------------------------------------- efeitos

def efeito_pulo():
    b = buffer(0.16)
    tom(b, 0, 0.16, 280, "quadrada", 0.25, freq_fim=620, liberacao=0.08)
    tom(b, 0, 0.16, 280, "triangulo", 0.5, freq_fim=620, liberacao=0.08)
    return b


def efeito_pouso(rnd):
    b = buffer(0.12)
    ruido(b, 0, 0.12, 0.8, rnd, filtro=0.08, decaimento=35)
    tom(b, 0, 0.1, 90, "seno", 0.6, freq_fim=50, decaimento=30)
    return b


def efeito_lenha(rnd):
    """Brilho de duas notas + estalo de fogo pegando."""
    b = buffer(0.45)
    tom(b, 0.00, 0.30, freq_nota(76), "triangulo", 0.45, decaimento=8)
    tom(b, 0.07, 0.35, freq_nota(83), "triangulo", 0.45, decaimento=8)
    tom(b, 0.07, 0.35, freq_nota(88), "seno", 0.2, decaimento=10)
    ruido(b, 0.0, 0.25, 0.35, rnd, filtro=0.6, decaimento=18)
    return b


def efeito_dano(rnd):
    """Brasa "engasgando": chiado (pssshh) + queda de tom."""
    b = buffer(0.55)
    ruido(b, 0, 0.5, 0.6, rnd, filtro=0.45, decaimento=5)
    tom(b, 0, 0.45, 420, "quadrada", 0.18, freq_fim=110, liberacao=0.15)
    tom(b, 0, 0.45, 420, "triangulo", 0.35, freq_fim=110, liberacao=0.15)
    return b


def efeito_vitoria():
    """Arpejo maior ascendente (Dó-Mi-Sol-Dó) + acorde final."""
    b = buffer(2.2)
    for i, m in enumerate([60, 64, 67, 72]):
        tom(b, i * 0.14, 0.5, freq_nota(m), "triangulo", 0.4, decaimento=3)
    for m in (60, 64, 67, 72, 76):
        tom(b, 0.6, 1.6, freq_nota(m), "seno", 0.22, ataque=0.05, liberacao=0.9, vibrato=0.003)
    return b


def efeito_derrota():
    """Notas menores descendo devagar: a chama se apagando."""
    b = buffer(2.4)
    for i, m in enumerate([69, 65, 62, 57]):
        tom(b, i * 0.42, 0.9, freq_nota(m), "triangulo", 0.4, ataque=0.02, liberacao=0.4,
            decaimento=1.5)
    tom(b, 1.26, 1.1, freq_nota(45), "seno", 0.4, ataque=0.05, liberacao=0.8)
    return b


def efeito_selecionar():
    b = buffer(0.06)
    tom(b, 0, 0.06, 880, "triangulo", 0.5, liberacao=0.04)
    return b


def efeito_confirmar():
    b = buffer(0.16)
    tom(b, 0, 0.07, 660, "triangulo", 0.5, liberacao=0.03)
    tom(b, 0.06, 0.10, 990, "triangulo", 0.5, liberacao=0.06)
    return b


def efeito_pausa():
    b = buffer(0.14)
    tom(b, 0, 0.14, 520, "seno", 0.6, freq_fim=330, liberacao=0.08)
    return b


def loop_fogo(rnd):
    """Crepitar contínuo da brasa (4 s, em loop): chiado grave + estalos."""
    dur = 4.0
    b = buffer(dur + 0.2)
    ruido(b, 0, dur + 0.2, 0.35, rnd, filtro=0.03, ataque=0)   # ronco grave do fogo
    ruido(b, 0, dur + 0.2, 0.06, rnd, filtro=0.5, ataque=0)    # chiado
    t = 0.0
    while t < dur:                                             # estalos aleatórios
        ruido(b, t, rnd.uniform(0.005, 0.02), rnd.uniform(0.2, 0.9), rnd,
              filtro=rnd.uniform(0.4, 0.9), decaimento=250)
        t += rnd.expovariate(14)  # ~14 estalos por segundo, em tempos irregulares
    return fechar_loop(b, dur)


# --------------------------------------------- efeitos da etapa 5

def efeito_pisao(rnd):
    """Espectro se desfazendo: "puf" de cinza + tom caindo."""
    b = buffer(0.3)
    ruido(b, 0, 0.28, 0.6, rnd, filtro=0.3, decaimento=14)
    tom(b, 0, 0.22, 620, "triangulo", 0.45, freq_fim=180, liberacao=0.1)
    return b


def efeito_desabar(rnd):
    """Tábua rangendo e esfarelando."""
    b = buffer(0.6)
    tom(b, 0, 0.3, 140, "quadrada", 0.12, freq_fim=95, vibrato=0.08, liberacao=0.1)
    tom(b, 0, 0.3, 140, "triangulo", 0.35, freq_fim=95, vibrato=0.08, liberacao=0.1)
    ruido(b, 0.15, 0.45, 0.45, rnd, filtro=0.25, decaimento=6)
    return b


def efeito_rugido(rnd):
    """Rugido grave do Devorador (aviso de que vai mergulhar)."""
    b = buffer(1.0)
    tom(b, 0, 1.0, 75, "quadrada", 0.25, freq_fim=55, vibrato=0.06, ataque=0.08, liberacao=0.4)
    tom(b, 0, 1.0, 112, "triangulo", 0.35, freq_fim=80, vibrato=0.05, ataque=0.08, liberacao=0.4)
    ruido(b, 0, 1.0, 0.35, rnd, filtro=0.08, ataque=0.1, decaimento=1.5)
    return b


def efeito_impacto(rnd):
    """O chefe batendo no chão."""
    b = buffer(0.6)
    tom(b, 0, 0.5, 110, "seno", 0.8, freq_fim=35, decaimento=7)
    ruido(b, 0, 0.5, 0.6, rnd, filtro=0.1, decaimento=8)
    return b


def efeito_chefe_dano(rnd):
    """Golpe no chefe: pancada + guincho descendo."""
    b = buffer(0.6)
    ruido(b, 0, 0.15, 0.7, rnd, filtro=0.6, decaimento=25)
    tom(b, 0.02, 0.5, 900, "triangulo", 0.35, freq_fim=200, liberacao=0.2)
    tom(b, 0.02, 0.5, 450, "quadrada", 0.12, freq_fim=100, liberacao=0.2)
    return b


def efeito_chefe_derrota(rnd):
    """O Devorador se desfazendo: ronco que some + acorde maior que nasce."""
    b = buffer(2.6)
    tom(b, 0, 1.4, 90, "quadrada", 0.2, freq_fim=30, liberacao=0.8)
    ruido(b, 0, 1.6, 0.5, rnd, filtro=0.15, decaimento=1.5)
    for i, m in enumerate([62, 66, 69, 74]):   # Ré maior subindo (alívio)
        tom(b, 0.9 + i * 0.15, 1.6 - i * 0.15, freq_nota(m), "triangulo", 0.3,
            ataque=0.03, liberacao=0.8)
    return b


def musica_chefe(rnd):
    """Mi menor, 132 BPM: rápida e pesada, para a luta final."""
    bpm = 132
    batida = 60 / bpm
    total = 8 * 4 * batida
    b = buffer(total + 2)
    semicolcheia = batida / 4
    # Em Em Dó Ré Em Em Dó Si (Si = tensão máxima)
    baixos = [40, 40, 36, 38, 40, 40, 36, 35]
    acordes = [(64, 67, 71), (64, 67, 71), (60, 64, 67), (62, 66, 69),
               (64, 67, 71), (64, 67, 71), (60, 64, 67), (59, 63, 66)]
    for c, (baixo, acorde) in enumerate(zip(baixos, acordes)):
        inicio = c * 4 * batida
        for k in range(16):  # baixo "galopando" em semicolcheias
            if k % 4 == 3:
                continue
            tom(b, inicio + k * semicolcheia, semicolcheia * 0.85, freq_nota(baixo), "quadrada",
                0.08, liberacao=0.03)
            tom(b, inicio + k * semicolcheia, semicolcheia * 0.85, freq_nota(baixo), "triangulo",
                0.22, liberacao=0.03)
        for k in (0, 6, 12):  # acordes "estocados"
            for m in acorde:
                tom(b, inicio + k * semicolcheia, semicolcheia * 2, freq_nota(m), "quadrada",
                    0.04, liberacao=0.05)
        for k in range(4):  # bateria
            t = inicio + k * batida
            tom(b, t, 0.16, 130, "seno", 0.6, freq_fim=40, decaimento=20)
            if k % 2:
                ruido(b, t, 0.16, 0.35, rnd, filtro=0.55, decaimento=22)
            for s in (0, 2):
                ruido(b, t + s * semicolcheia, 0.03, 0.09, rnd, filtro=1.0, decaimento=90)
    # Tema do vilão nos compassos 5 a 8
    melodia = [(16, 76, 1), (17, 79, 1), (18, 78, 1), (19, 76, 1), (20, 72, 2), (22, 74, 2),
               (24, 76, 1), (25, 72, 1), (26, 71, 2), (28, 75, 3)]
    for ini, m, dur in melodia:
        tom(b, ini * batida, dur * batida, freq_nota(m), "triangulo", 0.18,
            ataque=0.01, liberacao=0.1, vibrato=0.004)
    return fechar_loop(b, total)


# ---------------------------------------------------------------- músicas

def musica_menu():
    """Lá menor, 70 BPM, 8 compassos: lenta e melancólica (a floresta perdida)."""
    bpm = 70
    batida = 60 / bpm
    compassos = 8
    total = compassos * 4 * batida
    b = buffer(total + 3)

    # Acordes (cada um dura 2 compassos = 8 batidas): Lám, Fá, Dó, Sol
    acordes = [(57, 60, 64, 45), (53, 57, 60, 41), (52, 55, 60, 48), (55, 59, 62, 43)]
    for i, (n1, n2, n3, baixo) in enumerate(acordes):
        inicio = i * 8 * batida
        for m in (n1, n2, n3):  # "pad": notas longas e suaves
            tom(b, inicio, 8 * batida + 0.6, freq_nota(m), "triangulo", 0.10,
                ataque=0.8, liberacao=1.2)
        for k in range(2):      # baixo: uma nota por compasso
            tom(b, inicio + k * 4 * batida, 4 * batida, freq_nota(baixo), "seno", 0.28,
                ataque=0.05, liberacao=1.0)

    # Melodia solitária (batida de início, nota MIDI, duração em batidas)
    melodia = [(0, 76, 2), (2, 72, 2), (4, 74, 1), (5, 76, 1), (6, 69, 2),
               (8, 72, 2), (10, 69, 2), (12, 72, 1), (13, 74, 1), (14, 72, 2),
               (16, 76, 2), (18, 79, 1), (19, 76, 1), (20, 74, 2), (22, 72, 2),
               (24, 71, 2), (26, 74, 2), (28, 71, 1), (29, 69, 3)]
    for batida_ini, m, dur in melodia:
        tom(b, batida_ini * batida, dur * batida + 0.3, freq_nota(m), "seno", 0.22,
            ataque=0.06, liberacao=0.5, vibrato=0.004)
    return fechar_loop(b, total)


def musica_fase(rnd):
    """Ré menor, 100 BPM, 8 compassos: pulsante e tensa (corrida contra o tempo)."""
    bpm = 100
    batida = 60 / bpm
    total = 8 * 4 * batida
    b = buffer(total + 2)

    # Um acorde por compasso: Rém Rém Sib Dó Rém Rém Sib Lá (Lá = tensão, volta ao Ré)
    acordes = [(62, 65, 69, 38), (62, 65, 69, 38), (58, 62, 65, 34), (60, 64, 67, 36),
               (62, 65, 69, 38), (62, 65, 69, 38), (58, 62, 65, 34), (57, 61, 64, 33)]
    colcheia = batida / 2
    for c, (n1, n2, n3, baixo) in enumerate(acordes):
        inicio = c * 4 * batida
        for k in range(8):  # baixo em colcheias, alternando a oitava
            m = baixo + (12 if k % 2 else 0)
            tom(b, inicio + k * colcheia, colcheia * 0.9, freq_nota(m), "quadrada", 0.07,
                liberacao=0.05)
            tom(b, inicio + k * colcheia, colcheia * 0.9, freq_nota(m), "triangulo", 0.2,
                liberacao=0.05)
        arpejo = [n1, n2, n3, n2 + 12, n3, n2, n1 + 12, n2]
        for k, m in enumerate(arpejo):  # arpejo suave por cima
            tom(b, inicio + k * colcheia, colcheia, freq_nota(m), "triangulo", 0.07,
                decaimento=6)
        for k in range(4):  # bateria: bumbo (1 e 3), caixa (2 e 4), chimbal (contratempo)
            t = inicio + k * batida
            if k % 2 == 0:
                tom(b, t, 0.18, 120, "seno", 0.55, freq_fim=40, decaimento=18)
            else:
                ruido(b, t, 0.15, 0.25, rnd, filtro=0.5, decaimento=25)
            ruido(b, t + colcheia, 0.04, 0.10, rnd, filtro=1.0, decaimento=80)

    # Melodia nos compassos 5 a 8
    melodia = [(16, 74, 1), (17, 77, 1), (18, 76, 1), (19, 74, 1), (20, 72, 2), (22, 69, 2),
               (24, 70, 1.5), (25.5, 72, 0.5), (26, 74, 2), (28, 73, 3)]
    for batida_ini, m, dur in melodia:
        tom(b, batida_ini * batida, dur * batida, freq_nota(m), "triangulo", 0.2,
            ataque=0.02, liberacao=0.15, vibrato=0.003)
    return fechar_loop(b, total)


# ---------------------------------------------------------------- principal

def main():
    rnd = random.Random(2026)  # semente fixa: gera sempre os mesmos sons
    print(f"Gerando sons em {PASTA} ...")
    salvar("pulo", efeito_pulo())
    salvar("pouso", efeito_pouso(rnd))
    salvar("lenha", efeito_lenha(rnd))
    salvar("dano", efeito_dano(rnd))
    salvar("vitoria", efeito_vitoria())
    salvar("derrota", efeito_derrota())
    salvar("selecionar", efeito_selecionar())
    salvar("confirmar", efeito_confirmar())
    salvar("pausa", efeito_pausa())
    salvar("fogo", loop_fogo(rnd), pico=0.7)
    salvar("musica_menu", musica_menu(), pico=0.7)
    salvar("musica_fase", musica_fase(rnd), pico=0.7)
    # etapa 5
    salvar("pisao", efeito_pisao(rnd))
    salvar("desabar", efeito_desabar(rnd))
    salvar("rugido", efeito_rugido(rnd))
    salvar("impacto", efeito_impacto(rnd))
    salvar("chefe_dano", efeito_chefe_dano(rnd))
    salvar("chefe_derrota", efeito_chefe_derrota(rnd))
    salvar("musica_chefe", musica_chefe(rnd), pico=0.7)
    print("Pronto.")


if __name__ == "__main__":
    main()
