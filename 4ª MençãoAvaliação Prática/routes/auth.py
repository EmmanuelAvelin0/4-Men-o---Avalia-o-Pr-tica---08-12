# Autor: SEU NOME COMPLETO
import re
import sqlite3
from functools import wraps
from datetime import timedelta

from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, jwt_required, get_jwt, get_jwt_identity, verify_jwt_in_request
)
from werkzeug.security import generate_password_hash, check_password_hash

from database import get_db

auth_bp = Blueprint("auth", __name__)

PERFIS_VALIDOS = ("usuario", "administrador")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def admin_required(fn):
    """Exige JWT válido e perfil 'administrador'."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        if get_jwt().get("perfil") != "administrador":
            return jsonify({"erro": "Acesso negado: apenas administradores"}), 403
        return fn(*args, **kwargs)
    return wrapper


@auth_bp.route("/cadastro", methods=["POST"])
def cadastro():
    dados = request.get_json(silent=True) or {}
    nome = (dados.get("nome") or "").strip()
    email = (dados.get("email") or "").strip().lower()
    senha = dados.get("senha") or ""
    perfil = dados.get("perfil", "usuario")

    if not nome or not email or not senha:
        return jsonify({"erro": "Campos obrigatórios: nome, email, senha"}), 400
    if not EMAIL_RE.match(email):
        return jsonify({"erro": "E-mail inválido"}), 400
    if len(senha) < 6:
        return jsonify({"erro": "A senha deve ter ao menos 6 caracteres"}), 400
    if perfil not in PERFIS_VALIDOS:
        return jsonify({"erro": "Perfil deve ser 'usuario' ou 'administrador'"}), 400

    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO usuarios (nome, email, senha, perfil) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), perfil),
        )
        conn.commit()
        novo_id = cur.lastrowid
    except sqlite3.IntegrityError:
        return jsonify({"erro": "E-mail já cadastrado"}), 409
    finally:
        conn.close()

    return jsonify({"id": novo_id, "nome": nome, "email": email, "perfil": perfil}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    dados = request.get_json(silent=True) or {}
    email = (dados.get("email") or "").strip().lower()
    senha = dados.get("senha") or ""

    if not email or not senha:
        return jsonify({"erro": "Campos obrigatórios: email, senha"}), 400

    conn = get_db()
    usuario = conn.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
    conn.close()

    if usuario is None or not check_password_hash(usuario["senha"], senha):
        return jsonify({"erro": "Credenciais inválidas"}), 401

    token = create_access_token(
        identity=str(usuario["id"]),
        additional_claims={"perfil": usuario["perfil"]},
        expires_delta=timedelta(hours=2),
    )
    return jsonify({"access_token": token, "perfil": usuario["perfil"]}), 200


@auth_bp.route("/perfil", methods=["GET"])
@jwt_required()
def perfil():
    conn = get_db()
    usuario = conn.execute(
        "SELECT id, nome, email, perfil FROM usuarios WHERE id = ?", (get_jwt_identity(),)
    ).fetchone()
    conn.close()

    if usuario is None:
        return jsonify({"erro": "Usuário não encontrado"}), 404
    return jsonify(dict(usuario)), 200
