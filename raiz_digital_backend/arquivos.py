from pathlib import Path
from urllib.parse import unquote, urlparse

UPLOAD_FOLDER = (Path(__file__).parent / "uploads").resolve()


def urls_do_produto(imagem_url, imagens_url):
    return list(dict.fromkeys(url for url in (list(imagens_url or []) + [imagem_url]) if url))


def remover_imagens(urls):
    """Remove somente arquivos locais pertencentes à pasta uploads."""
    removidos = 0
    falhas = []
    for url in set(urls or []):
        nome = Path(unquote(urlparse(url).path)).name
        if not nome:
            continue
        caminho = (UPLOAD_FOLDER / nome).resolve()
        if caminho.parent != UPLOAD_FOLDER:
            falhas.append(nome)
            continue
        try:
            if caminho.is_file():
                caminho.unlink()
                removidos += 1
        except OSError:
            falhas.append(nome)
    return removidos, falhas
