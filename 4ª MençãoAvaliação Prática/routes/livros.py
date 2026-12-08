# Autor: SEU NOME COMPLETO
from flask import Blueprint, request, jsonify

from database import get_db
from routes.auth import admin_required

livros_bp = Blueprint("livros", __name__, url_prefix="/livros")

SELECT_LIVRO = """
    SELECT l.id, l.titulo, l.ano, l.autor_id,
           a.nome AS autor_nome, a.nacionalidade AS autor_nacionalidade
    FROM livros l
    JOIN autores a ON a.id = l.autor_id
"""


def _formatar(l):
    return {
        "id": l["id"],
        "titulo": l["titulo"],
        "ano": l["ano"],
        "autor": {
            "id": l["autor_id"],
            "nome": l["autor_nome"],
            "nacionalidade": l["autor_nacionalidade"],
        },
    }


def _buscar(conn, livro_id):
    return conn.execute(SELECT_LIVRO + " WHERE l.id = ?", (livro_id,)).fetchone()


def _validar(dados):
    """Retorna (titulo, ano, autor_id, erro)."""
    titulo = (dados.get("titulo") or "").strip()
    ano = dados.get("ano")
    autor_id = dados.get("autor_id")

    if not titulo or autor_id is None:
        return None, None, None, "Campos obrigatórios: titulo, autor_id"
    if isinstance(autor_id, bool) or not isinstance(autor_id, int):
        return None, None, None, "autor_id deve ser um inteiro"
    if ano is not None and (isinstance(ano, bool) or not isinstance(ano, int)):
        return None, None, None, "ano deve ser um inteiro"
    return titulo, ano, autor_id, None


@livros_bp.route("", methods=["GET"])
def listar():
    conn = get_db()
    linhas = conn.execute(SELECT_LIVRO + " ORDER BY l.id").fetchall()
    conn.close()
    return jsonify([_formatar(l) for l in linhas]), 200


@livros_bp.route("/<int:livro_id>", methods=["GET"])
def consultar(livro_id):
    conn = get_db()
    livro = _buscar(conn, livro_id)
    conn.close()
    if livro is None:
        return jsonify({"erro": "Livro não encontrado"}), 404
    return jsonify(_formatar(livro)), 200


@livros_bp.route("", methods=["POST"])
@admin_required
def cadastrar():
    titulo, ano, autor_id, erro = _validar(request.get_json(silent=True) or {})
    if erro:
        return jsonify({"erro": erro}), 400

    conn = get_db()
    if conn.execute("SELECT 1 FROM autores WHERE id = ?", (autor_id,)).fetchone() is None:
        conn.close()
        return jsonify({"erro": "Autor informado não existe"}), 404

    cur = conn.execute(
        "INSERT INTO livros (titulo, ano, autor_id) VALUES (?, ?, ?)", (titulo, ano, autor_id)
    )
    conn.commit()
    livro = _buscar(conn, cur.lastrowid)
    conn.close()
    return jsonify(_formatar(livro)), 201


@livros_bp.route("/<int:livro_id>", methods=["PUT"])
@admin_required
def atualizar(livro_id):
    titulo, ano, autor_id, erro = _validar(request.get_json(silent=True) or {})
    if erro:
        return jsonify({"erro": erro}), 400

    conn = get_db()
    if _buscar(conn, livro_id) is None:
        conn.close()
        return jsonify({"erro": "Livro não encontrado"}), 404
    if conn.execute("SELECT 1 FROM autores WHERE id = ?", (autor_id,)).fetchone() is None:
        conn.close()
        return jsonify({"erro": "Autor informado não existe"}), 404

    conn.execute(
        "UPDATE livros SET titulo = ?, ano = ?, autor_id = ? WHERE id = ?",
        (titulo, ano, autor_id, livro_id),
    )
    conn.commit()
    livro = _buscar(conn, livro_id)
    conn.close()
    return jsonify(_formatar(livro)), 200


@livros_bp.route("/<int:livro_id>", methods=["DELETE"])
@admin_required
def excluir(livro_id):
    conn = get_db()
    if _buscar(conn, livro_id) is None:
        conn.close()
        return jsonify({"erro": "Livro não encontrado"}), 404
    conn.execute("DELETE FROM livros WHERE id = ?", (livro_id,))
    conn.commit()
    conn.close()
    return jsonify({"mensagem": "Livro excluído com sucesso"}), 200
