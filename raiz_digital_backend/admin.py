from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash

from auth import admin_obrigatorio
from database import get_connection
from municipios import validar_municipio
from arquivos import remover_imagens, urls_do_produto

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def dados_produtor(dados, exigir_senha=False):
    nome = (dados.get("nome") or "").strip()
    email = (dados.get("email") or "").strip().lower()
    whatsapp = "".join(filter(str.isdigit, dados.get("whatsapp") or ""))
    cidade = (dados.get("cidade") or "").strip()
    cidade_ibge_id, cidade = validar_municipio(dados.get("cidade_ibge_id"), cidade)
    senha = dados.get("senha") or ""
    if not all([nome, email, whatsapp, cidade]) or (exigir_senha and not senha):
        raise ValueError("Preencha todos os campos obrigatórios")
    if len(whatsapp) < 10 or len(whatsapp) > 11:
        raise ValueError("WhatsApp inválido")
    if senha and len(senha) < 6:
        raise ValueError("A senha deve ter pelo menos 6 caracteres")
    return nome, email, whatsapp, cidade, cidade_ibge_id, senha, bool(dados.get("is_admin", False))


def dados_produto(dados):
    nome = (dados.get("nome_produto") or "").strip()
    categoria = (dados.get("categoria") or "").strip()
    produtor_id = dados.get("produtor_id")
    try:
        preco = float(dados.get("preco"))
        produtor_id = int(produtor_id)
        if preco <= 0:
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError("Preço ou produtor inválido")
    if not nome or not categoria:
        raise ValueError("Nome e categoria são obrigatórios")
    return {
        "nome_produto": nome, "categoria": categoria, "preco": preco,
        "quantidade": (dados.get("quantidade") or "").strip(),
        "unidade": (dados.get("unidade") or "").strip(),
        "descricao": (dados.get("descricao") or "").strip(),
        "produtor_id": produtor_id
    }


@admin_bp.get("/produtores")
@admin_obrigatorio
def listar_produtores():
    pagina = max(request.args.get("page", 1, type=int), 1)
    limite = min(max(request.args.get("limit", 10, type=int), 1), 100)
    busca = (request.args.get("busca") or "").strip()
    offset = (pagina - 1) * limite
    filtro = """
        WHERE LOWER(p.nome) LIKE %s OR LOWER(p.email) LIKE %s
           OR p.whatsapp LIKE %s OR LOWER(p.cidade) LIKE %s
    """ if busca else ""
    parametros_busca = (f"%{busca.lower()}%", f"%{busca.lower()}%", f"%{busca}%", f"%{busca.lower()}%") if busca else ()
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f"SELECT COUNT(*) FROM produtores p {filtro};", parametros_busca)
        total = cursor.fetchone()[0]
        cursor.execute(f"""
            SELECT p.id, p.nome, p.email, p.whatsapp, p.cidade, p.cidade_ibge_id, p.is_admin,
                   p.criado_em, COUNT(pr.id)
            FROM produtores p
            LEFT JOIN produtos pr ON pr.produtor_id = p.id
            {filtro}
            GROUP BY p.id
            ORDER BY p.criado_em DESC
            LIMIT %s OFFSET %s;
        """, (*parametros_busca, limite, offset))
        itens = [{
            "id": r[0], "nome": r[1], "email": r[2], "whatsapp": r[3],
            "cidade": r[4], "cidade_ibge_id": r[5], "is_admin": r[6], "criado_em": r[7].isoformat(),
            "total_produtos": r[8]
        } for r in cursor.fetchall()]
        cursor.close()
        return jsonify({
            "itens": itens, "pagina_atual": pagina,
            "total_paginas": (total + limite - 1) // limite,
            "total_registros": total, "busca": busca
        }), 200
    finally:
        conn.close()


@admin_bp.post("/produtores")
@admin_obrigatorio
def criar_produtor():
    try:
        nome, email, whatsapp, cidade, cidade_ibge_id, senha, is_admin = dados_produtor(request.get_json(silent=True) or {}, True)
    except ValueError as erro:
        return jsonify({"erro": str(erro)}), 400
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO produtores (nome, email, whatsapp, cidade, cidade_ibge_id, uf, senha_hash, is_admin)
            VALUES (%s,%s,%s,%s,%s,'PI',%s,%s) RETURNING id;
        """, (nome, email, whatsapp, cidade, cidade_ibge_id, generate_password_hash(senha), is_admin))
        produtor_id = cursor.fetchone()[0]
        conn.commit()
        cursor.close()
        return jsonify({"mensagem": "Usuário criado com sucesso", "id": produtor_id}), 201
    except Exception as erro:
        conn.rollback()
        if "unique" in str(erro).lower() or "duplicate" in str(erro).lower():
            return jsonify({"erro": "Este e-mail já está cadastrado"}), 409
        return jsonify({"erro": "Erro ao criar usuário"}), 500
    finally:
        conn.close()


@admin_bp.get("/produtores-opcoes")
@admin_obrigatorio
def opcoes_produtores():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, nome, email FROM produtores ORDER BY nome;")
        return jsonify([{"id": r[0], "nome": r[1], "email": r[2]} for r in cursor.fetchall()]), 200
    finally:
        conn.close()


@admin_bp.get("/produtores/<int:id>/produtos")
@admin_obrigatorio
def produtos_do_produtor(id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, nome, email FROM produtores WHERE id=%s;", (id,))
        produtor = cursor.fetchone()
        if produtor is None:
            return jsonify({"erro": "Produtor não encontrado"}), 404
        cursor.execute("""
            SELECT id, nome_produto, categoria, preco, quantidade, unidade,
                   descricao, imagem_url, produtor_id, updated_at,
                   updated_at + INTERVAL '7 days'
            FROM produtos
            WHERE produtor_id = %s
            ORDER BY criado_em DESC;
        """, (id,))
        produtos = [{
            "id": r[0], "nome_produto": r[1], "categoria": r[2],
            "preco": float(r[3]), "quantidade": r[4], "unidade": r[5],
            "descricao": r[6], "imagem_url": r[7], "produtor_id": r[8],
            "updated_at": r[9].isoformat(), "expira_em": r[10].isoformat()
        } for r in cursor.fetchall()]
        return jsonify({
            "produtor": {"id": produtor[0], "nome": produtor[1], "email": produtor[2]},
            "produtos": produtos, "total": len(produtos)
        }), 200
    finally:
        conn.close()


@admin_bp.put("/produtores/<int:id>")
@admin_obrigatorio
def editar_produtor(id):
    dados = request.get_json(silent=True) or {}
    try:
        nome, email, whatsapp, cidade, cidade_ibge_id, senha, is_admin = dados_produtor(dados)
    except ValueError as erro:
        return jsonify({"erro": str(erro)}), 400
    if id == request.produtor_id and not is_admin:
        return jsonify({"erro": "Você não pode remover sua própria permissão administrativa"}), 400
    conn = get_connection()
    try:
        cursor = conn.cursor()
        if senha:
            cursor.execute("""
                UPDATE produtores SET nome=%s,email=%s,whatsapp=%s,cidade=%s,cidade_ibge_id=%s,uf='PI',
                    is_admin=%s,senha_hash=%s WHERE id=%s RETURNING id;
            """, (nome, email, whatsapp, cidade, cidade_ibge_id, is_admin, generate_password_hash(senha), id))
        else:
            cursor.execute("""
                UPDATE produtores SET nome=%s,email=%s,whatsapp=%s,cidade=%s,cidade_ibge_id=%s,uf='PI',is_admin=%s
                WHERE id=%s RETURNING id;
            """, (nome, email, whatsapp, cidade, cidade_ibge_id, is_admin, id))
        atualizado = cursor.fetchone()
        if atualizado is None:
            conn.rollback()
            return jsonify({"erro": "Usuário não encontrado"}), 404
        conn.commit()
        return jsonify({"mensagem": "Usuário atualizado com sucesso"}), 200
    except Exception as erro:
        conn.rollback()
        if "unique" in str(erro).lower() or "duplicate" in str(erro).lower():
            return jsonify({"erro": "Este e-mail já está cadastrado"}), 409
        return jsonify({"erro": "Erro ao atualizar usuário"}), 500
    finally:
        conn.close()


@admin_bp.delete("/produtores/<int:id>")
@admin_obrigatorio
def excluir_produtor(id):
    if id == request.produtor_id:
        return jsonify({"erro": "Você não pode excluir sua própria conta administrativa"}), 400
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT imagem_url, imagens_url FROM produtos WHERE produtor_id=%s;", (id,))
        urls = []
        for imagem_url, imagens_url in cursor.fetchall():
            urls.extend(urls_do_produto(imagem_url, imagens_url))
        cursor.execute("DELETE FROM produtos WHERE produtor_id=%s;", (id,))
        cursor.execute("DELETE FROM produtores WHERE id=%s RETURNING id;", (id,))
        excluido = cursor.fetchone()
        if excluido is None:
            conn.rollback()
            return jsonify({"erro": "Usuário não encontrado"}), 404
        conn.commit()
        removidos, falhas = remover_imagens(urls)
        resposta = {"mensagem": "Usuário e seus produtos foram excluídos", "arquivos_removidos": removidos}
        if falhas:
            resposta["aviso"] = "Algumas imagens não puderam ser removidas do armazenamento"
        return jsonify(resposta), 200
    except Exception:
        conn.rollback()
        return jsonify({"erro": "Erro ao excluir usuário"}), 500
    finally:
        conn.close()


@admin_bp.get("/produtos")
@admin_obrigatorio
def listar_produtos():
    pagina = max(request.args.get("page", 1, type=int), 1)
    limite = min(max(request.args.get("limit", 10, type=int), 1), 100)
    busca = (request.args.get("busca") or "").strip()
    offset = (pagina - 1) * limite
    filtro = """
        WHERE LOWER(pr.nome_produto) LIKE %s OR LOWER(p.nome) LIKE %s
           OR p.whatsapp LIKE %s OR LOWER(p.cidade) LIKE %s
    """ if busca else ""
    parametros_busca = (f"%{busca.lower()}%", f"%{busca.lower()}%", f"%{busca}%", f"%{busca.lower()}%") if busca else ()
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT COUNT(*) FROM produtos pr
            JOIN produtores p ON p.id=pr.produtor_id {filtro};
        """, parametros_busca)
        total = cursor.fetchone()[0]
        cursor.execute(f"""
            SELECT pr.id, pr.nome_produto, pr.categoria, pr.preco, pr.quantidade,
                   pr.unidade, pr.descricao, pr.imagem_url, pr.produtor_id,
                   p.nome, pr.updated_at, pr.updated_at + INTERVAL '7 days',
                   p.whatsapp, p.cidade
            FROM produtos pr JOIN produtores p ON p.id=pr.produtor_id
            {filtro}
            ORDER BY pr.criado_em DESC
            LIMIT %s OFFSET %s;
        """, (*parametros_busca, limite, offset))
        itens = [{
            "id": r[0], "nome_produto": r[1], "categoria": r[2], "preco": float(r[3]),
            "quantidade": r[4], "unidade": r[5], "descricao": r[6], "imagem_url": r[7],
            "produtor_id": r[8], "nome_produtor": r[9], "updated_at": r[10].isoformat(),
            "expira_em": r[11].isoformat(), "whatsapp": r[12], "cidade": r[13]
        } for r in cursor.fetchall()]
        return jsonify({
            "itens": itens, "pagina_atual": pagina,
            "total_paginas": (total + limite - 1) // limite,
            "total_registros": total, "busca": busca
        }), 200
    finally:
        conn.close()


@admin_bp.post("/produtos")
@admin_obrigatorio
def criar_produto():
    try:
        produto = dados_produto(request.get_json(silent=True) or {})
    except ValueError as erro:
        return jsonify({"erro": str(erro)}), 400
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT nome,whatsapp,cidade FROM produtores WHERE id=%s;", (produto["produtor_id"],))
        dono = cursor.fetchone()
        if dono is None:
            return jsonify({"erro": "Produtor não encontrado"}), 404
        cursor.execute("""
            INSERT INTO produtos (produtor_id,nome_produtor,whatsapp,cidade,nome_produto,
                categoria,preco,quantidade,unidade,descricao,imagem_url,imagens_url)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'','{}') RETURNING id;
        """, (produto["produtor_id"], *dono, produto["nome_produto"], produto["categoria"],
              produto["preco"], produto["quantidade"], produto["unidade"], produto["descricao"]))
        produto_id = cursor.fetchone()[0]
        conn.commit()
        return jsonify({"mensagem": "Produto criado com sucesso", "id": produto_id}), 201
    except Exception:
        conn.rollback()
        return jsonify({"erro": "Erro ao criar produto"}), 500
    finally:
        conn.close()


@admin_bp.put("/produtos/<int:id>")
@admin_obrigatorio
def editar_produto(id):
    try:
        produto = dados_produto(request.get_json(silent=True) or {})
    except ValueError as erro:
        return jsonify({"erro": str(erro)}), 400
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT nome,whatsapp,cidade FROM produtores WHERE id=%s;", (produto["produtor_id"],))
        dono = cursor.fetchone()
        if dono is None:
            return jsonify({"erro": "Produtor não encontrado"}), 404
        cursor.execute("""
            UPDATE produtos SET produtor_id=%s,nome_produtor=%s,whatsapp=%s,cidade=%s,
                nome_produto=%s,categoria=%s,preco=%s,quantidade=%s,unidade=%s,
                descricao=%s,updated_at=NOW() WHERE id=%s RETURNING id;
        """, (produto["produtor_id"], *dono, produto["nome_produto"], produto["categoria"],
              produto["preco"], produto["quantidade"], produto["unidade"], produto["descricao"], id))
        if cursor.fetchone() is None:
            conn.rollback()
            return jsonify({"erro": "Produto não encontrado"}), 404
        conn.commit()
        return jsonify({"mensagem": "Produto atualizado com sucesso"}), 200
    except Exception:
        conn.rollback()
        return jsonify({"erro": "Erro ao atualizar produto"}), 500
    finally:
        conn.close()


@admin_bp.delete("/produtos/<int:id>")
@admin_obrigatorio
def excluir_produto(id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM produtos WHERE id=%s RETURNING id,imagem_url,imagens_url;", (id,))
        excluido = cursor.fetchone()
        if excluido is None:
            conn.rollback()
            return jsonify({"erro": "Produto não encontrado"}), 404
        conn.commit()
        removidos, falhas = remover_imagens(urls_do_produto(excluido[1], excluido[2]))
        resposta = {"mensagem": "Produto excluído com sucesso", "arquivos_removidos": removidos}
        if falhas:
            resposta["aviso"] = "Algumas imagens não puderam ser removidas do armazenamento"
        return jsonify(resposta), 200
    except Exception:
        conn.rollback()
        return jsonify({"erro": "Erro ao excluir produto"}), 500
    finally:
        conn.close()
