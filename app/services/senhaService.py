import os
import random
import requests

from flask import session
from werkzeug.security import generate_password_hash, check_password_hash


class SenhaService:

    def __init__(self, repoSenha, repoAuth):
        self.repoSenha = repoSenha
        self.repoAuth = repoAuth

    def confirmarSenhaAtual(self, usuario_id, senha):
        resultado = self.repoSenha.procurarId(usuario_id)

        if resultado and check_password_hash(resultado["senha_hash"], senha):
            return True

        return False

    def enviarCodigo(self, email):
        usuarioEmail = self.repoAuth.procurarEmail(email)

        if not usuarioEmail:
            return False

        codigoAleatorio = random.randint(100000, 999999)

        api_key = os.getenv("BREVO_API_KEY")
        remetente = os.getenv("BREVO_FROM_EMAIL")

        if not api_key or not remetente:
            print("Erro: variáveis da Brevo não configuradas.")
            return False

        url = "https://api.brevo.com/v3/smtp/email"

        headers = {
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json"
        }

        dados = {
            "sender": {
                "name": "Yrplace",
                "email": remetente
            },
            "to": [
                {
                    "email": email
                }
            ],
            "subject": "Código de recuperação de senha - Yrplace",
            "htmlContent": f"""
            <div style="
                margin: 0;
                padding: 40px 20px;
                background-color: #0f0f0f;
                font-family: Arial, Helvetica, sans-serif;
                color: #f5f5f5;
            ">

                <div style="
                    max-width: 500px;
                    margin: 0 auto;
                    background-color: #1a1a1a;
                    border: 1px solid #2a2a2a;
                    border-radius: 12px;
                    overflow: hidden;
                ">

                    <div style="
                        padding: 28px 30px;
                        text-align: center;
                        border-bottom: 1px solid #2a2a2a;
                    ">
                        <h1 style="
                            margin: 0;
                            font-size: 28px;
                            font-weight: 700;
                            letter-spacing: -1px;
                            color: #ffffff;
                        ">
                            Yr<span style="color: #a78bfa;">place</span>
                        </h1>
                    </div>

                    <div style="padding: 35px 30px;">

                        <h2 style="
                            margin: 0 0 18px;
                            font-size: 22px;
                            font-weight: 600;
                            color: #ffffff;
                        ">
                            Recuperação de senha
                        </h2>

                        <p style="
                            margin: 0 0 18px;
                            font-size: 15px;
                            line-height: 1.7;
                            color: #b3b3b3;
                        ">
                            Você solicitou a recuperação da sua senha no Yrplace.
                            Utilize o código abaixo para continuar:
                        </p>

                        <div style="
                            margin: 28px 0;
                            padding: 25px 15px;
                            background-color: #242424;
                            border: 1px solid #373737;
                            border-radius: 10px;
                            text-align: center;
                        ">

                            <p style="
                                margin: 0 0 12px;
                                font-size: 12px;
                                font-weight: 600;
                                letter-spacing: 2px;
                                text-transform: uppercase;
                                color: #a3a3a3;
                            ">
                                Código de verificação
                            </p>

                            <h1 style="
                                margin: 0;
                                font-size: 36px;
                                font-weight: 700;
                                letter-spacing: 8px;
                                color: #a78bfa;
                            ">
                                {codigoAleatorio}
                            </h1>

                        </div>

                        <p style="
                            margin: 0 0 15px;
                            font-size: 14px;
                            line-height: 1.6;
                            color: #b3b3b3;
                        ">
                            Por segurança, não compartilhe este código com ninguém.
                        </p>

                        <p style="
                            margin: 0;
                            font-size: 14px;
                            line-height: 1.6;
                            color: #b3b3b3;
                        ">
                            Se você não solicitou a recuperação da sua senha,
                            ignore este e-mail. Sua conta continuará segura.
                        </p>

                    </div>

                    <div style="
                        padding: 20px 30px;
                        background-color: #151515;
                        border-top: 1px solid #2a2a2a;
                        text-align: center;
                    ">

                        <p style="
                            margin: 0;
                            font-size: 12px;
                            color: #666666;
                        ">
                            © 2026 Yrplace. Todos os direitos reservados.
                        </p>

                        <p style="
                            margin: 8px 0 0;
                            font-size: 12px;
                            color: #666666;
                        ">
                            Sua música, sua comunidade.
                        </p>

                    </div>

                </div>

            </div>
            """
        }

        try:
            resposta = requests.post(
                url,
                headers=headers,
                json=dados,
                timeout=15
            )

            resposta.raise_for_status()

            session["codigo_recuperacao"] = str(codigoAleatorio)
            session["email_recuperacao"] = email

            session.pop("codigo_verificado", None)

            print("E-mail de recuperação enviado pela Brevo.")

            return True

        except requests.exceptions.RequestException as erro:
            print(f"Erro ao enviar e-mail pela Brevo: {erro}")

            return False

    def confirmarCodigo(self, codigo_digitado):
        codigoSalvo = session.get("codigo_recuperacao")

        if not codigoSalvo:
            return False

        if str(codigo_digitado).strip() == str(codigoSalvo).strip():
            session["codigo_verificado"] = True

            return True

        return False

    def mudarSenha(self, nova_senha, email):
        if not nova_senha or not email:
            return False

        if len(nova_senha) < 8:
            return "SENHA_CURTA"

        if not session.get("codigo_verificado"):
            return False

        emailRecuperacao = session.get("email_recuperacao")

        if email != emailRecuperacao:
            return False

        senhaHash = generate_password_hash(nova_senha)

        sucesso = self.repoSenha.atualizarSenha(
            email,
            senhaHash
        )

        if sucesso:
            session.pop("codigo_verificado", None)
            session.pop("codigo_recuperacao", None)
            session.pop("email_recuperacao", None)

            return True

        return False


    def mudarSenhaPerfil(self, nova_senha, usuario_id):
        if not nova_senha or not usuario_id:
            return False

        if len(nova_senha) < 8:
            return "SENHA_CURTA"

        senhaHash = generate_password_hash(nova_senha)

        return self.repoSenha.atualizarSenhaPerfil(
            usuario_id,
            senhaHash
        )