"""Promove ou remove o perfil admin de uma conta existente pelo e-mail."""

import argparse

from database import get_connection


def definir(email, ativo):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE produtores SET is_admin=%s WHERE LOWER(email)=LOWER(%s) RETURNING id,nome,email;",
                (ativo, email.strip()),
            )
            conta = cursor.fetchone()
        if conta is None:
            conn.rollback()
            raise SystemExit("Nenhuma conta encontrada com esse e-mail.")
        conn.commit()
        estado = "administrador" if ativo else "produtor"
        print(f"Conta {conta[1]} ({conta[2]}) definida como {estado}.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("email")
    parser.add_argument("--remover", action="store_true")
    args = parser.parse_args()
    definir(args.email, not args.remover)
