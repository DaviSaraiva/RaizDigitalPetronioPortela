import os
import jwt
import datetime
from functools import wraps
from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from database import get_connection
from municipios import MUNICIPIOS, validar_municipio

load_dotenv()

auth_bp = Blueprint("auth", __name__)

JWT_SECRET = os.getenv("JWT_SECRET")

if not JWT_SECRET:
    raise RuntimeError("A variável JWT_SECRET não foi configurada no arquivo .env")


@auth_bp.route("/municipios-piaui", methods=["GET"])
def listar_municipios_piaui():
    return jsonify(MUNICIPIOS), 200


def gerar_token(produtor_id):
    payload = {
        "produtor_id": produtor_id,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=8)
    }

    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def token_obrigatorio(funcao):
    @wraps(funcao)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization")

        if not auth_header:
            return jsonify({"erro": "Token não enviado"}), 401

        try:
            partes = auth_header.split()
            if len(partes) != 2 or partes[0].lower() != "bearer":
                return jsonify({"erro": "Formato do token inválido"}), 401
            token = partes[1]
            dados = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            request.produtor_id = dados["produtor_id"]

        except Exception:
            return jsonify({"erro": "Token inválido ou expirado"}), 401

        return funcao(*args, **kwargs)

    return wrapper


def admin_obrigatorio(funcao):
    @wraps(funcao)
    @token_obrigatorio
    def wrapper(*args, **kwargs):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT is_admin FROM produtores WHERE id = %s;", (request.produtor_id,))
            produtor = cursor.fetchone()
            cursor.close()
        finally:
            conn.close()

        if produtor is None or not produtor[0]:
            return jsonify({"erro": "Acesso restrito a administradores"}), 403
        request.is_admin = True
        return funcao(*args, **kwargs)
    return wrapper


@auth_bp.route("/produtores", methods=["POST"])
def cadastrar_produtor():
    dados = request.get_json(silent=True) or {}

    nome = dados.get("nome")
    email = dados.get("email")
    whatsapp = dados.get("whatsapp")
    cidade = dados.get("cidade")
    cidade_ibge_id = dados.get("cidade_ibge_id")
    senha = dados.get("senha")

    if not all([nome, email, whatsapp, cidade, senha, cidade_ibge_id]):
        return jsonify({"erro": "Preencha todos os campos obrigatórios"}), 400

    try:
        cidade_ibge_id, cidade = validar_municipio(cidade_ibge_id, cidade)
    except ValueError as erro:
        return jsonify({"erro": str(erro)}), 400

    email = email.strip().lower()
    whatsapp = "".join(filter(str.isdigit, whatsapp))
    if len(senha) < 6:
        return jsonify({"erro": "A senha deve ter pelo menos 6 caracteres"}), 400
    if len(whatsapp) < 10 or len(whatsapp) > 11:
        return jsonify({"erro": "WhatsApp inválido"}), 400

    senha_hash = generate_password_hash(senha)

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO produtores (
                nome,
                email,
                whatsapp,
                cidade,
                cidade_ibge_id,
                uf,
                senha_hash
            )
            VALUES (%s, %s, %s, %s, %s, 'PI', %s)
            RETURNING id;
        """, (
            nome,
            email,
            whatsapp,
            cidade,
            cidade_ibge_id,
            senha_hash
        ))

        produtor_id = cursor.fetchone()[0]

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            "mensagem": "Produtor cadastrado com sucesso!",
            "id": produtor_id
        }), 201

    except Exception as erro:
        if "unique" in str(erro).lower() or "duplicate" in str(erro).lower():
            return jsonify({"erro": "Este e-mail já está cadastrado"}), 409
        return jsonify({
            "erro": "Erro ao cadastrar produtor"
        }), 500


@auth_bp.route("/login", methods=["POST"])
def login():
    dados = request.get_json(silent=True) or {}

    email = dados.get("email")
    senha = dados.get("senha")

    if not email or not senha:
        return jsonify({"erro": "Informe e-mail e senha"}), 400

    email = email.strip().lower()

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, nome, email, senha_hash, is_admin
            FROM produtores
            WHERE email = %s;
        """, (email,))

        produtor = cursor.fetchone()

        cursor.close()
        conn.close()

        if produtor is None:
            return jsonify({"erro": "E-mail ou senha inválidos"}), 401

        produtor_id = produtor[0]
        nome = produtor[1]
        email = produtor[2]
        senha_hash = produtor[3]
        is_admin = produtor[4]

        if not check_password_hash(senha_hash, senha):
            return jsonify({"erro": "E-mail ou senha inválidos"}), 401

        token = gerar_token(produtor_id)

        return jsonify({
            "mensagem": "Login realizado com sucesso!",
            "token": token,
            "produtor": {
                "id": produtor_id,
                "nome": nome,
                "email": email,
                "is_admin": is_admin
            }
        }), 200

    except Exception as erro:
        return jsonify({
            "erro": "Erro ao realizar login"
        }), 500


@auth_bp.route("/me", methods=["GET"])
@token_obrigatorio
def obter_perfil():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, nome, email, whatsapp, cidade, cidade_ibge_id, uf, is_admin
            FROM produtores WHERE id = %s;
        """, (request.produtor_id,))
        produtor = cursor.fetchone()
        cursor.close()
        if produtor is None:
            return jsonify({"erro": "Produtor não encontrado"}), 404
        return jsonify({
            "id": produtor[0], "nome": produtor[1], "email": produtor[2],
            "whatsapp": produtor[3], "cidade": produtor[4],
            "cidade_ibge_id": produtor[5], "uf": produtor[6],
            "is_admin": produtor[7]
        }), 200
    finally:
        conn.close()


@auth_bp.route("/me", methods=["PUT"])
@token_obrigatorio
def atualizar_perfil():
    dados = request.get_json(silent=True) or {}
    nome = (dados.get("nome") or "").strip()
    email = (dados.get("email") or "").strip().lower()
    whatsapp = "".join(filter(str.isdigit, dados.get("whatsapp") or ""))
    senha_atual = dados.get("senha_atual") or ""
    nova_senha = dados.get("nova_senha") or ""

    if not all([nome, email, whatsapp, dados.get("cidade"), dados.get("cidade_ibge_id"), senha_atual]):
        return jsonify({"erro": "Preencha todos os campos obrigatórios"}), 400
    if len(whatsapp) < 10 or len(whatsapp) > 11:
        return jsonify({"erro": "WhatsApp inválido"}), 400
    if nova_senha and len(nova_senha) < 6:
        return jsonify({"erro": "A nova senha deve ter pelo menos 6 caracteres"}), 400
    try:
        cidade_ibge_id, cidade = validar_municipio(dados.get("cidade_ibge_id"), dados.get("cidade"))
    except ValueError as erro:
        return jsonify({"erro": str(erro)}), 400

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT senha_hash, is_admin FROM produtores WHERE id = %s;", (request.produtor_id,))
        atual = cursor.fetchone()
        if atual is None:
            return jsonify({"erro": "Produtor não encontrado"}), 404
        if not check_password_hash(atual[0], senha_atual):
            return jsonify({"erro": "Senha atual incorreta"}), 401

        senha_hash = generate_password_hash(nova_senha) if nova_senha else atual[0]
        cursor.execute("""
            UPDATE produtores
            SET nome=%s, email=%s, whatsapp=%s, cidade=%s, cidade_ibge_id=%s,
                uf='PI', senha_hash=%s
            WHERE id=%s;
        """, (nome, email, whatsapp, cidade, cidade_ibge_id, senha_hash, request.produtor_id))
        cursor.execute("""
            UPDATE produtos SET nome_produtor=%s, whatsapp=%s, cidade=%s
            WHERE produtor_id=%s;
        """, (nome, whatsapp, cidade, request.produtor_id))
        conn.commit()
        return jsonify({
            "mensagem": "Perfil atualizado com sucesso!",
            "produtor": {"id": request.produtor_id, "nome": nome, "email": email, "is_admin": atual[1]}
        }), 200
    except Exception as erro:
        conn.rollback()
        if "unique" in str(erro).lower() or "duplicate" in str(erro).lower():
            return jsonify({"erro": "Este e-mail já está cadastrado"}), 409
        return jsonify({"erro": "Erro ao atualizar perfil"}), 500
    finally:
        conn.close()
