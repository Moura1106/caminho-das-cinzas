"""Pacote de testes.

Antes de qualquer teste, aponta o arquivo de recorde para uma pasta
temporária: assim rodar os testes nunca apaga o recorde de verdade.
"""
import os
import tempfile

os.environ["CINZAS_ARQUIVO_DADOS"] = os.path.join(tempfile.mkdtemp(prefix="cinzas_testes_"),
                                                  "dados_jogo.json")
