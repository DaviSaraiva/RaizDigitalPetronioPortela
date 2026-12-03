"""Associa cidades antigas ao código IBGE quando o nome possui correspondência oficial."""

from database import get_connection
from municipios import MUNICIPIOS, normalizar


def executar():
    por_nome = {normalizar(item["nome"]): item for item in MUNICIPIOS}
    conn = get_connection()
    atualizados = 0
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, cidade FROM produtores WHERE cidade_ibge_id IS NULL;")
            for produtor_id, cidade in cursor.fetchall():
                municipio = por_nome.get(normalizar(cidade))
                if municipio:
                    cursor.execute("""
                        UPDATE produtores SET cidade=%s, cidade_ibge_id=%s, uf='PI'
                        WHERE id=%s;
                    """, (municipio["nome"], municipio["id"], produtor_id))
                    atualizados += 1
        conn.commit()
        print(f"Cidades antigas associadas ao IBGE: {atualizados}")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    executar()
