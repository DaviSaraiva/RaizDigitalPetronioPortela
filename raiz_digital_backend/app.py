from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from database import get_connection
from auth import auth_bp, token_obrigatorio
from admin import admin_bp
from arquivos import remover_imagens, urls_do_produto

import os
import uuid
import json
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)


#nossa conexão do frontend com o backend
CORS(app)

#pasta das imagens
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

#Cria a pasta uploads caso ela não exista
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

#validar a imagem 
def arquivo_permitido(nome_arquivo):
    """
    Verifica se a extensão do arquivo é permitida.
    """
    return (
        "." in nome_arquivo and
        nome_arquivo.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def salvar_imagens(arquivos):
    """Valida e salva até três imagens, retornando suas URLs públicas."""
    arquivos = [arquivo for arquivo in arquivos if arquivo and arquivo.filename]
    if len(arquivos) > 3:
        raise ValueError("Envie no máximo 3 imagens")
    if any(not arquivo_permitido(arquivo.filename) for arquivo in arquivos):
        raise ValueError("Formato de imagem não permitido")

    urls = []
    for arquivo in arquivos:
        nome_unico = f"{uuid.uuid4().hex}_{secure_filename(arquivo.filename)}"
        arquivo.save(os.path.join(app.config["UPLOAD_FOLDER"], nome_unico))
        urls.append(f"http://127.0.0.1:5000/uploads/{nome_unico}")
    return urls


#rota da imagem
@app.route("/uploads/<nome_arquivo>")
def visualizar_imagem(nome_arquivo):
    """
    Retorna a imagem salva na pasta uploads.
    """
    return send_from_directory(app.config["UPLOAD_FOLDER"], nome_arquivo)


#rota do home
@app.route("/")
def home():
    return jsonify({
        "mensagem": "Backend do Raiz Digital funcionando!"
    })


#rota de cadastrar produto
@app.route("/produtos", methods=["POST"])
@token_obrigatorio
def cadastrar_produto():
    """
    Cadastra um novo produto no banco PostgreSQL.
    Também realiza upload da imagem.
    """
    
    try:
        produtor_id = request.produtor_id
        
        #recbe dados do form
        dados = request.form

        try:
            arquivos = request.files.getlist("imagens")
            if not arquivos and request.files.get("imagem"):
                arquivos = [request.files.get("imagem")]
            imagens_url = salvar_imagens(arquivos)
        except ValueError as erro:
            return jsonify({"erro": str(erro)}), 400
        imagem_url = imagens_url[0] if imagens_url else ""

        nome_produto = (dados.get("nome_produto") or "").strip()
        categoria = dados.get("categoria")
        preco = dados.get("preco")

        quantidade = dados.get("quantidade")
        unidade = dados.get("unidade")

        descricao = (dados.get("descricao") or "").strip()

        if not all([nome_produto, categoria, preco]):
            return jsonify({"erro": "Nome, categoria e preço são obrigatórios"}), 400

        try:
            preco = float(preco)
            if preco <= 0:
                raise ValueError
        except (TypeError, ValueError):
            return jsonify({"erro": "Informe um preço válido"}), 400

        
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT nome, whatsapp, cidade FROM produtores WHERE id = %s;", (produtor_id,))
        produtor = cursor.fetchone()
        if produtor is None:
            cursor.close()
            conn.close()
            return jsonify({"erro": "Produtor não encontrado"}), 404
        nome_produtor, whatsapp, cidade = produtor
        #insert 
        sql = """
            INSERT INTO produtos (
                produtor_id,
                nome_produtor,
                whatsapp,
                cidade,
                nome_produto,
                categoria,
                preco,
                quantidade,
                unidade,
                descricao,
                imagem_url,
                imagens_url
            )
            VALUES (%s,%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id;
        """

        cursor.execute(sql, (
            produtor_id,
            nome_produtor,
            whatsapp,
            cidade,
            nome_produto,
            categoria,
            preco,
            quantidade,
            unidade,
            descricao,
            imagem_url,
            imagens_url
        ))

        produto_id = cursor.fetchone()[0]

        conn.commit()

        cursor.close()
        conn.close()

        #retorno de sucesso
        return jsonify({
            "mensagem": "Produto cadastrado com sucesso!",
            "id": produto_id,
            "imagem_url": imagem_url,
            "imagens_url": imagens_url
        }), 201

    except Exception as erro:

        return jsonify({
            "erro": "Erro ao cadastrar produto"
        }), 500


# Lista de produtos
@app.route("/produtos", methods=["GET"])
def listar_produtos():
    """
    Lista produtos com paginação e busca.
    Exemplos:
    /produtos?page=1&limit=10
    /produtos?page=1&limit=10&busca=banana
    """

    try:
        page = request.args.get("page", default=1, type=int)
        limit = request.args.get("limit", default=10, type=int)
        busca = request.args.get("busca", default="", type=str)

        if page < 1:
            page = 1

        if limit < 1:
            limit = 10

        offset = (page - 1) * limit

        conn = get_connection()
        cursor = conn.cursor()

        if busca:
            termo_busca = f"%{busca.lower()}%"

            cursor.execute("""
                SELECT COUNT(*)
                FROM produtos
                WHERE
                    updated_at >= NOW() - INTERVAL '7 days' AND (
                    LOWER(nome_produto) LIKE %s OR
                    LOWER(categoria) LIKE %s OR
                    LOWER(cidade) LIKE %s OR
                    LOWER(nome_produtor) LIKE %s);
            """, (
                termo_busca,
                termo_busca,
                termo_busca,
                termo_busca
            ))

            total_produtos = cursor.fetchone()[0]

            cursor.execute("""
                SELECT
                    id,
                    nome_produtor,
                    whatsapp,
                    cidade,
                    nome_produto,
                    categoria,
                    preco,
                    quantidade,
                    unidade,
                    descricao,
                    imagem_url,
                    imagens_url,
                    criado_em,
                    updated_at,
                    updated_at + INTERVAL '7 days' AS expira_em
                FROM produtos
                WHERE
                    updated_at >= NOW() - INTERVAL '7 days' AND (
                    LOWER(nome_produto) LIKE %s OR
                    LOWER(categoria) LIKE %s OR
                    LOWER(cidade) LIKE %s OR
                    LOWER(nome_produtor) LIKE %s)
                ORDER BY criado_em DESC
                LIMIT %s OFFSET %s;
            """, (
                termo_busca,
                termo_busca,
                termo_busca,
                termo_busca,
                limit,
                offset
            ))

        else:
            cursor.execute("SELECT COUNT(*) FROM produtos WHERE updated_at >= NOW() - INTERVAL '7 days';")
            total_produtos = cursor.fetchone()[0]

            cursor.execute("""
                SELECT
                    id,
                    nome_produtor,
                    whatsapp,
                    cidade,
                    nome_produto,
                    categoria,
                    preco,
                    quantidade,
                    unidade,
                    descricao,
                    imagem_url,
                    imagens_url,
                    criado_em,
                    updated_at,
                    updated_at + INTERVAL '7 days' AS expira_em
                FROM produtos
                WHERE updated_at >= NOW() - INTERVAL '7 days'
                ORDER BY criado_em DESC
                LIMIT %s OFFSET %s;
            """, (limit, offset))

        registros = cursor.fetchall()

        produtos = []

        for item in registros:
            produtos.append({
                "id": item[0],
                "nome_produtor": item[1],
                "whatsapp": item[2],
                "cidade": item[3],
                "nome_produto": item[4],
                "categoria": item[5],
                "preco": float(item[6]),
                "quantidade": item[7],
                "unidade": item[8],
                "descricao": item[9],
                "imagem_url": item[10],
                "imagens_url": item[11] or ([item[10]] if item[10] else []),
                "criado_em": item[12].isoformat(),
                "updated_at": item[13].isoformat(),
                "expira_em": item[14].isoformat()
            })

        cursor.close()
        conn.close()

        total_paginas = (total_produtos + limit - 1) // limit

        return jsonify({
            "produtos": produtos,
            "pagina_atual": page,
            "total_paginas": total_paginas,
            "total_produtos": total_produtos,
            "limite": limit,
            "busca": busca
        }), 200

    except Exception as erro:
        return jsonify({
            "erro": "Erro ao listar produtos",
            "detalhes": str(erro)
        }), 500     

@app.route("/meus-produtos", methods=["GET"])
@token_obrigatorio
def listar_meus_produtos():
    produtor_id = request.produtor_id

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                id,
                nome_produtor,
                whatsapp,
                cidade,
                nome_produto,
                categoria,
                preco,
                quantidade,
                unidade,
                descricao,
                imagem_url,
                imagens_url,
                criado_em,
                updated_at,
                updated_at + INTERVAL '7 days' AS expira_em
            FROM produtos
            WHERE produtor_id = %s AND updated_at >= NOW() - INTERVAL '7 days'
            ORDER BY criado_em DESC;
        """, (produtor_id,))

        registros = cursor.fetchall()

        produtos = []

        for item in registros:
            produtos.append({
                "id": item[0],
                "nome_produtor": item[1],
                "whatsapp": item[2],
                "cidade": item[3],
                "nome_produto": item[4],
                "categoria": item[5],
                "preco": float(item[6]),
                "quantidade": item[7],
                "unidade": item[8],
                "descricao": item[9],
                "imagem_url": item[10],
                "imagens_url": item[11] or ([item[10]] if item[10] else []),
                "criado_em": item[12].isoformat(),
                "updated_at": item[13].isoformat(),
                "expira_em": item[14].isoformat()
            })

        cursor.close()
        conn.close()

        return jsonify(produtos), 200

    except Exception as erro:
        return jsonify({
            "erro": "Erro ao listar produtos do produtor",
            "detalhes": str(erro)
        }), 500


@app.route("/produtos/<int:id>", methods=["PUT"])
@token_obrigatorio
def editar_produto(id):
    dados = request.form
    nome_produto = (dados.get("nome_produto") or "").strip()
    categoria = (dados.get("categoria") or "").strip()
    unidade = (dados.get("unidade") or "").strip()
    quantidade = (dados.get("quantidade") or "").strip()
    descricao = (dados.get("descricao") or "").strip()

    try:
        preco = float(dados.get("preco", ""))
        if preco <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"erro": "Informe um preço válido"}), 400

    if not nome_produto or not categoria:
        return jsonify({"erro": "Nome e categoria são obrigatórios"}), 400

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT imagem_url, imagens_url FROM produtos WHERE id = %s AND produtor_id = %s;", (id, request.produtor_id))
        atual = cursor.fetchone()
        if atual is None:
            cursor.close()
            conn.close()
            return jsonify({"erro": "Produto não encontrado"}), 404

        imagens_atuais = atual[1] or ([atual[0]] if atual[0] else [])
        try:
            removidas = json.loads(dados.get("imagens_removidas", "[]"))
        except json.JSONDecodeError:
            removidas = []
        imagens_atuais = [url for url in imagens_atuais if url not in removidas]
        novos_arquivos = request.files.getlist("imagens")
        if not novos_arquivos and request.files.get("imagem"):
            novos_arquivos = [request.files.get("imagem")]
        if len(imagens_atuais) + len([a for a in novos_arquivos if a.filename]) > 3:
            cursor.close()
            conn.close()
            return jsonify({"erro": "O produto pode ter no máximo 3 imagens"}), 400
        try:
            imagens_url = imagens_atuais + salvar_imagens(novos_arquivos)
        except ValueError as erro:
            cursor.close()
            conn.close()
            return jsonify({"erro": str(erro)}), 400
        imagem_url = imagens_url[0] if imagens_url else ""

        cursor.execute("""
            UPDATE produtos SET nome_produto=%s, categoria=%s, preco=%s,
                quantidade=%s, unidade=%s, descricao=%s, imagem_url=%s,
                imagens_url=%s, updated_at=NOW()
            WHERE id=%s AND produtor_id=%s;
        """, (nome_produto, categoria, preco, quantidade, unidade, descricao,
              imagem_url, imagens_url, id, request.produtor_id))
        conn.commit()
        cursor.close()
        conn.close()
        remover_imagens([url for url in removidas if url not in imagens_url])
        return jsonify({"mensagem": "Produto atualizado com sucesso!"}), 200
    except Exception:
        if conn:
            conn.rollback()
            conn.close()
        return jsonify({"erro": "Erro ao atualizar produto"}), 500


@app.route("/produtos/<int:id>/confirmar-disponibilidade", methods=["POST"])
@token_obrigatorio
def confirmar_disponibilidade(id):
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE produtos
            SET updated_at = NOW()
            WHERE id = %s AND produtor_id = %s
            RETURNING updated_at + INTERVAL '7 days';
        """, (id, request.produtor_id))
        atualizado = cursor.fetchone()
        if atualizado is None:
            conn.rollback()
            cursor.close()
            conn.close()
            return jsonify({"erro": "Produto não encontrado"}), 404
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({
            "mensagem": "Disponibilidade confirmada por mais 7 dias!",
            "expira_em": atualizado[0].isoformat()
        }), 200
    except Exception:
        if conn:
            conn.rollback()
            conn.close()
        return jsonify({"erro": "Erro ao confirmar disponibilidade"}), 500


@app.route("/produtos/<int:id>", methods=["DELETE"])
@token_obrigatorio
def excluir_produto(id):
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            DELETE FROM produtos WHERE id = %s AND produtor_id = %s
            RETURNING id, imagem_url, imagens_url;
        """, (id, request.produtor_id))
        excluido = cursor.fetchone()
        if excluido is None:
            conn.rollback()
            cursor.close()
            conn.close()
            return jsonify({"erro": "Produto não encontrado"}), 404
        conn.commit()
        cursor.close()
        conn.close()
        removidos, falhas = remover_imagens(urls_do_produto(excluido[1], excluido[2]))
        resposta = {"mensagem": "Produto excluído com sucesso!", "arquivos_removidos": removidos}
        if falhas:
            resposta["aviso"] = "Algumas imagens não puderam ser removidas do armazenamento"
        return jsonify(resposta), 200
    except Exception:
        if conn:
            conn.rollback()
            conn.close()
        return jsonify({"erro": "Erro ao excluir produto"}), 500

#busca pelo id
@app.route("/produtos/<int:id>", methods=["GET"])
def buscar_produto_por_id(id):
    """
    Busca um produto específico pelo ID.
    """

    try:

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                id,
                nome_produtor,
                whatsapp,
                cidade,
                nome_produto,
                categoria,
                preco,
                quantidade,
                unidade,
                descricao,
                imagem_url,
                imagens_url,
                criado_em,
                updated_at,
                updated_at + INTERVAL '7 days' AS expira_em
            FROM produtos
            WHERE id = %s AND updated_at >= NOW() - INTERVAL '7 days';
        """, (id,))

        item = cursor.fetchone()

        cursor.close()
        conn.close()

        
        if item is None:

            return jsonify({
                "mensagem": "Produto não encontrado"
            }), 404

        produto = {
            "id": item[0],
            "nome_produtor": item[1],
            "whatsapp": item[2],
            "cidade": item[3],
            "nome_produto": item[4],
            "categoria": item[5],
            "preco": float(item[6]),
            "quantidade": item[7],
            "unidade": item[8],
            "descricao": item[9],
            "imagem_url": item[10],
            "imagens_url": item[11] or ([item[10]] if item[10] else []),
            "criado_em": item[12].isoformat(),
            "updated_at": item[13].isoformat(),
            "expira_em": item[14].isoformat()
        }

        return jsonify(produto), 200

    except Exception as erro:

        return jsonify({
            "erro": "Erro ao buscar produto",
            "detalhes": str(erro)
        }), 500



if __name__ == "__main__":
    app.run(debug=True)
