# Autor: SEU NOME COMPLETO
import sqlite3
from flask import Blueprint, request, jsonify

from database import get_db
from routes.auth import admin_required

autores_bp = Blueprint("autores", __name__, url_prefix="/autores")


def _buscar(conn, autor_id):
    return conn.execute("SELECT * FROM autores WHERE id = ?", (autor_id,)).fetchone()


@autores_bp.route("", methods=["GET"])
def listar():
    conn = get_db()
    linhas = conn.execute("SELECT * FROM autores ORDER BY id").fetchall()
    conn.close()
    return jsonify([dict(l) for l in linhas]), 200


@autores_bp.route("/<int:autor_id>", methods=["GET"])
def consultar(autor_id):
    conn = get_db()
    autor = _buscar(conn, autor_id)
    conn.close()
    if autor is None:
        return jsonify({"erro": "Autor não encontrado"}), 404
    return jsonify(dict(autor)), 200


@autores_bp.route("", methods=["POST"])
@admin_required
def cadastrar():
    dados = request.get_json(silent=True) or {}
    nome = (dados.get("nome") or "").strip()
    nacionalidade = dados.get("nacionalidade")

    if not nome:
        return jsonify({"erro": "Campo obrigatório: nome"}), 400

    conn = get_db()
    cur = conn.execute(
        "INSERT INTO autores (nome, nacionalidade) VALUES (?, ?)", (nome, nacionalidade)
    )
    conn.commit()
    autor = _buscar(conn, cur.lastrowid)
    conn.close()
    return jsonify(dict(autor)), 201


@autores_bp.route("/<int:autor_id>", methods=["PUT"])
@admin_required
def atualizar(autor_id):
    dados = request.get_json(silent=True) or {}
    nome = (dados.get("nome") or "").strip()
    nacionalidade = dados.get("nacionalidade")

    if not nome:
        return jsonify({"erro": "Campo obrigatório: nome"}), 400

    conn = get_db()
    if _buscar(conn, autor_id) is None:
        conn.close()
        return jsonify({"erro": "Autor não encontrado"}), 404

    conn.execute(
        "UPDATE autores SET nome = ?, nacionalidade = ? WHERE id = ?",
        (nome, nacionalidade, autor_id),
    )
    conn.commit()
    autor = _buscar(conn, autor_id)
    conn.close()
    return jsonify(dict(autor)), 200


@autores_bp.route("/<int:autor_id>", methods=["DELETE"])
@admin_required
def excluir(autor_id):
    conn = get_db()
    if _buscar(conn, autor_id) is None:
        conn.close()
        return jsonify({"erro": "Autor não encontrado"}), 404
    try:
        conn.execute("DELETE FROM autores WHERE id = ?", (autor_id,))
        conn.commit()
    except sqlite3.IntegrityError:
        return jsonify({"erro": "Autor possui livros cadastrados e não pode ser excluído"}), 409
    finally:
        conn.close()
    return jsonify({"mensagem": "Autor excluído com sucesso"}), 200
