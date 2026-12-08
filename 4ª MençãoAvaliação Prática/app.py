# Autor: SEU NOME COMPLETO
import os
from flask import Flask, jsonify
from flask_jwt_extended import JWTManager

from database import init_db
from routes.autores import autores_bp
from routes.livros import livros_bp
from routes.auth import auth_bp


def create_app():
    app = Flask(__name__)
    app.config["JWT_SECRET_KEY"] = os.environ.get("JWT_SECRET_KEY", "troque-esta-chave-em-producao-0123456789")
    app.config["JSON_AS_ASCII"] = False

    jwt = JWTManager(app)

    app.register_blueprint(autores_bp)
    app.register_blueprint(livros_bp)
    app.register_blueprint(auth_bp)

    # ---- Erros de JWT (padronizados) ----
    @jwt.unauthorized_loader
    def sem_token(msg):
        return jsonify({"erro": "Token de autenticação ausente"}), 401

    @jwt.invalid_token_loader
    def token_invalido(msg):
        return jsonify({"erro": "Token inválido"}), 401

    @jwt.expired_token_loader
    def token_expirado(header, payload):
        return jsonify({"erro": "Token expirado"}), 401

    # ---- Erros gerais ----
    @app.errorhandler(400)
    def e400(e):
        return jsonify({"erro": "Requisição inválida"}), 400

    @app.errorhandler(404)
    def e404(e):
        return jsonify({"erro": "Recurso não encontrado"}), 404

    @app.errorhandler(405)
    def e405(e):
        return jsonify({"erro": "Método não permitido"}), 405

    @app.errorhandler(500)
    def e500(e):
        return jsonify({"erro": "Erro interno do servidor"}), 500

    init_db()
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
