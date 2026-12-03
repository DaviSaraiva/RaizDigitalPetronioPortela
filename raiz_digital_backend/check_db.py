"""Diagnóstico somente leitura da conexão e do esquema PostgreSQL."""

from database import get_connection


def verificar():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT current_database(), current_user, version()")
            banco, usuario, versao = cursor.fetchone()
            cursor.execute("""
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.tables
                    WHERE table_schema = 'public' AND table_name = 'produtos'
                )
            """)
            tabela_produtos = cursor.fetchone()[0]
            cursor.execute("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = 'produtos'
                ORDER BY ordinal_position
            """)
            colunas = [linha[0] for linha in cursor.fetchall()]
            cursor.execute("""
                SELECT COUNT(*), COUNT(*) FILTER (
                    WHERE updated_at < NOW() - INTERVAL '7 days'
                ) FROM produtos
            """)
            total_produtos, produtos_expirados = cursor.fetchone()

        print("CONEXAO_OK")
        print(f"BANCO={banco}")
        print(f"USUARIO={usuario}")
        print(f"POSTGRES={versao.split(',')[0]}")
        print(f"TABELA_PRODUTOS={tabela_produtos}")
        print(f"COLUNA_IMAGENS_URL={'imagens_url' in colunas}")
        print(f"COLUNA_UPDATED_AT={'updated_at' in colunas}")
        print(f"TOTAL_PRODUTOS={total_produtos}")
        print(f"PRODUTOS_EXPIRADOS={produtos_expirados}")
        print(f"COLUNAS={','.join(colunas)}")
    finally:
        conn.close()


if __name__ == "__main__":
    verificar()
