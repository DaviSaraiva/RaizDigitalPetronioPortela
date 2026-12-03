import json
import unicodedata
from pathlib import Path

ARQUIVO_MUNICIPIOS = Path(__file__).parent.parent / "raiz_digital_frontend" / "data" / "municipios-piaui.json"
MUNICIPIOS = json.loads(ARQUIVO_MUNICIPIOS.read_text(encoding="utf-8"))
MUNICIPIOS_POR_ID = {int(item["id"]): item["nome"] for item in MUNICIPIOS}


def normalizar(texto):
    sem_acentos = unicodedata.normalize("NFD", texto or "")
    return "".join(char for char in sem_acentos if unicodedata.category(char) != "Mn").casefold().strip()


def validar_municipio(cidade_ibge_id, nome_informado=None):
    try:
        codigo = int(cidade_ibge_id)
    except (TypeError, ValueError):
        raise ValueError("Selecione uma cidade válida do Piauí")
    nome_oficial = MUNICIPIOS_POR_ID.get(codigo)
    if not nome_oficial:
        raise ValueError("Selecione uma cidade válida do Piauí")
    if nome_informado and normalizar(nome_informado) != normalizar(nome_oficial):
        raise ValueError("A cidade informada não corresponde à opção selecionada")
    return codigo, nome_oficial
