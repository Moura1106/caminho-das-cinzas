"""Dados salvos entre uma partida e outra: recorde e dificuldade escolhida.

Ficam num arquivo JSON (texto legível) na pasta do jogo:

    {
      "dificuldade": "normal",
      "recordes": {"normal": {"tempo": 412.3, "lenha": 31}}
    }

O RECORDE é o menor tempo para vencer o jogo inteiro, separado por
dificuldade (vencer no Fácil não "rouba" o recorde do Difícil).

Robustez: se o arquivo não existir, estiver corrompido ou não puder ser
gravado (pasta sem permissão), o jogo continua funcionando normalmente.
"""
import json
import os
from pathlib import Path

from src import config

ARQUIVO_PADRAO = Path(__file__).resolve().parent.parent / "dados_jogo.json"
# Os testes apontam esta variável para um arquivo temporário, para não
# apagar o recorde de verdade de quem está jogando.
VARIAVEL_AMBIENTE = "CINZAS_ARQUIVO_DADOS"


def caminho():
    return Path(os.environ.get(VARIAVEL_AMBIENTE, ARQUIVO_PADRAO))


def _padrao():
    return {"dificuldade": config.DIFICULDADE_PADRAO, "recordes": {}}


def carregar():
    """Lê o arquivo. Qualquer problema -> devolve os valores padrão."""
    try:
        with open(caminho(), encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except (OSError, ValueError):
        return _padrao()
    if not isinstance(dados, dict):
        return _padrao()
    resultado = _padrao()
    if dados.get("dificuldade") in config.DIFICULDADES:
        resultado["dificuldade"] = dados["dificuldade"]
    recordes = dados.get("recordes")
    if isinstance(recordes, dict):
        for chave, valor in recordes.items():
            valido = (chave in config.DIFICULDADES and isinstance(valor, dict)
                      and isinstance(valor.get("tempo"), (int, float))
                      and isinstance(valor.get("lenha"), int))
            if valido:
                resultado["recordes"][chave] = {"tempo": float(valor["tempo"]),
                                                "lenha": valor["lenha"]}
    return resultado


def salvar(dados):
    """Grava num arquivo temporário e depois troca pelo definitivo: se o
    jogo fechar no meio da gravação, o arquivo antigo não se perde."""
    destino = caminho()
    temporario = destino.with_suffix(".tmp")
    try:
        with open(temporario, "w", encoding="utf-8") as arquivo:
            json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        os.replace(temporario, destino)
        return True
    except OSError as erro:
        print(f"[dados] Não foi possível salvar {destino.name}: {erro}")
        return False


# ----- dificuldade -----

def dificuldade_salva():
    return carregar()["dificuldade"]


def salvar_dificuldade(chave):
    dados = carregar()
    dados["dificuldade"] = chave
    salvar(dados)


# ----- recorde -----

def recorde(dificuldade):
    """{"tempo": segundos, "lenha": n} ou None se ainda não há recorde."""
    return carregar()["recordes"].get(dificuldade)


def registrar_vitoria(dificuldade, tempo, lenha):
    """Salva se for o melhor tempo nessa dificuldade. Devolve True se é recorde novo."""
    dados = carregar()
    atual = dados["recordes"].get(dificuldade)
    if atual is not None and tempo >= atual["tempo"]:
        return False
    dados["recordes"][dificuldade] = {"tempo": round(tempo, 2), "lenha": lenha}
    salvar(dados)
    return True


def formatar_tempo(segundos):
    minutos, resto = divmod(int(segundos), 60)
    return f"{minutos:02d}:{resto:02d}"
