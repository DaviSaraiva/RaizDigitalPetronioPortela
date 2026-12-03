from pathlib import Path

from database import get_connection


def executar_migracoes():
    pasta = Path(__file__).parent / "migrations"
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            for arquivo in sorted(pasta.glob("*.sql")):
                cursor.execute(arquivo.read_text(encoding="utf-8"))
                print(f"Migração aplicada: {arquivo.name}")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    executar_migracoes()
