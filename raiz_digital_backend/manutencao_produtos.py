"""Remove anúncios cuja disponibilidade não foi renovada nos últimos sete dias."""

from database import get_connection
from arquivos import remover_imagens, urls_do_produto


def executar():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                DELETE FROM produtos
                WHERE updated_at < NOW() - INTERVAL '7 days'
                RETURNING id, nome_produto, imagem_url, imagens_url;
            """)
            removidos = cursor.fetchall()
        conn.commit()
        urls = []
        for _, _, imagem_url, imagens_url in removidos:
            urls.extend(urls_do_produto(imagem_url, imagens_url))
        arquivos_removidos, falhas = remover_imagens(urls)
        print(f"Produtos expirados removidos: {len(removidos)}")
        print(f"Arquivos de imagem removidos: {arquivos_removidos}")
        if falhas:
            print(f"Imagens que não puderam ser removidas: {len(falhas)}")
        for produto_id, nome, _, _ in removidos:
            print(f"- {produto_id}: {nome}")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    executar()
