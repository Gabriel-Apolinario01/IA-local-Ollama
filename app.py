from flask import Flask, render_template, request, redirect, session
import requests
import sqlite3

# CRIA O APP FLASK
app = Flask(__name__)

# CHAVE DA SESSION
app.secret_key = "123"


# CRIA O BANCO SQLITE
conexao = sqlite3.connect("banco.db")
cursor = conexao.cursor()

# TABELA DE CONVERSAS
cursor.execute("""
CREATE TABLE IF NOT EXISTS conversas(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT,
    usuario TEXT
)
""")

# TABELA DE MENSAGENS
cursor.execute("""
CREATE TABLE IF NOT EXISTS mensagens(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversa_id INTEGER,
    pergunta TEXT,
    resposta TEXT
)
""")

# TABELA DE USUÁRIOS
cursor.execute("""
CREATE TABLE IF NOT EXISTS usuarios(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    senha TEXT
)
""")

conexao.commit()
conexao.close()


# ROTA DE LOGIN
#
# GET  -> abre a página
# POST -> envia o formulário
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        nome = request.form.get("nome")
        senha = request.form.get("senha")

        conexao = sqlite3.connect("banco.db")
        cursor = conexao.cursor()

        # PROCURA USUÁRIO
        cursor.execute("""
        SELECT * FROM usuarios
        WHERE nome = ? AND senha = ?
        """, (nome, senha))

        usuario = cursor.fetchone()

        # SE NÃO EXISTIR -> CRIA
        if not usuario:

            cursor.execute("""
            INSERT INTO usuarios(nome, senha)
            VALUES (?, ?)
            """, (nome, senha))

            conexao.commit()

        conexao.close()

        session["usuario"] = nome

        return redirect("/")

    return render_template("login.html")


# ROTA INICIAL
#
# VERIFICA LOGIN
# E REDIRECIONA
@app.route("/")
def inicio():

    # VERIFICA LOGIN
    if not session.get("usuario"):
        return redirect("/login")

    # CONECTA NO BANCO
    conexao = sqlite3.connect("banco.db")
    cursor = conexao.cursor()

    # PEGA A ÚLTIMA CONVERSA
    cursor.execute("""
    SELECT id
    FROM conversas
    WHERE usuario = ?
    ORDER BY id DESC
    LIMIT 1
    """, (session["usuario"],))

    conversa = cursor.fetchone()

    conexao.close()

    # SE EXISTIR CONVERSA
    if conversa:

        return redirect(f"/conversa/{conversa[0]}")

    # SE NÃO EXISTIR
    return redirect("/nova")

# CRIA NOVA CONVERSA
@app.route("/nova")
def nova():

    # CONECTA NO BANCO
    conexao = sqlite3.connect("banco.db")
    cursor = conexao.cursor()

    # CRIA UMA NOVA CONVERSA
    cursor.execute("""
    INSERT INTO conversas(titulo, usuario)
    VALUES (?, ?)
    """, ("Nova conversa", session["usuario"]))

    conexao.commit()

    # PEGA O ID DA CONVERSA
    conversa_id = cursor.lastrowid

    conexao.close()

    # ABRE A CONVERSA
    return redirect(f"/conversa/{conversa_id}")


# ROTA DA CONVERSA
#
# GET  -> abre conversa
# POST -> envia pergunta
@app.route("/conversa/<int:id>", methods=["GET", "POST"])
def conversa(id):

    # VERIFICA LOGIN
    if not session.get("usuario"):
        return redirect("/login")

    # VERIFICA SE ENVIOU PERGUNTA
    if request.method == "POST":

        # PEGA A PERGUNTA
        pergunta = request.form.get("pergunta")

        # PEGA O HISTÓRICO DA CONVERSA
        conexao = sqlite3.connect("banco.db")
        cursor = conexao.cursor()

        cursor.execute("""
        SELECT pergunta, resposta
        FROM mensagens
        WHERE conversa_id = ?
        ORDER BY id ASC
        """, (id,))

        mensagens = cursor.fetchall()

        conexao.close()

        # MONTA O CONTEXTO DA CONVERSA
        contexto = ""

        for msg in mensagens:
            contexto += f"""
        Usuário: {msg[0]}
        IA: {msg[1]}
        """

        # ENVIA PARA O OLLAMA
        resposta = requests.post(
            "http://localhost:11434/api/generate",

            json={

                # MODELO DA IA
                "model": "llama3",

                # TEXTO DA PERGUNTA
                "prompt": f"""
                {contexto}

                Usuário: {pergunta}
                IA:
                """,

                # FALSE = ESPERA RESPOSTA COMPLETA
                "stream": False
            }
        )

        # PEGA SOMENTE O TEXTO
        texto = resposta.json()["response"]

        # CONECTA NO BANCO
        conexao = sqlite3.connect("banco.db")
        cursor = conexao.cursor()

        # SALVA A MENSAGEM
        cursor.execute(
            """
            INSERT INTO mensagens(
                pergunta,
                resposta,
                conversa_id
            )
            VALUES (?, ?, ?)
            """,
            (pergunta, texto, id)
        )

        conexao.commit()
        conexao.close()

    # PEGA HISTÓRICO DA CONVERSA


    conexao = sqlite3.connect("banco.db")
    cursor = conexao.cursor()

    cursor.execute("""
    SELECT pergunta, resposta
    FROM mensagens
    WHERE conversa_id = ?
    ORDER BY id ASC
    """, (id,))

    historico = cursor.fetchall()

    # PEGA TODAS AS CONVERSAS

    cursor.execute("""
    SELECT id, titulo
    FROM conversas
    WHERE usuario = ?
    ORDER BY id DESC
    """, (session["usuario"],))

    conversas = cursor.fetchall()

    conexao.close()

    # ENVIA DADOS PARA O HTML
    return render_template(
        "index.html",
        historico=historico,
        conversas=conversas,
        usuario=session["usuario"],
        conversa_id=id
    )


## RENOMEAR CONVERSA
@app.route("/renomear/<int:id>", methods=["POST"])
def renomear(id):

    novo_nome = request.form.get("titulo")

    conexao = sqlite3.connect("banco.db")
    cursor = conexao.cursor()

    cursor.execute("""
    UPDATE conversas
    SET titulo = ?
    WHERE id = ?
    """, (novo_nome, id))

    conexao.commit()
    conexao.close()

    return redirect(f"/conversa/{id}")


# ROTA DE LOGOUT
@app.route("/logout")
def logout():

    # LIMPA A SESSION
    session.clear()

    # VOLTA PARA LOGIN
    return redirect("/login")


# DELETAR CONVERSA
@app.route("/deletar/<int:id>")
def deletar(id):

    conexao = sqlite3.connect("banco.db")
    cursor = conexao.cursor()

    # DELETA AS MENSAGENS
    cursor.execute("""
    DELETE FROM mensagens
    WHERE conversa_id = ?
    """, (id,))

    # DELETA A CONVERSA
    cursor.execute("""
    DELETE FROM conversas
    WHERE id = ?
    """, (id,))

    conexao.commit()

    # FECHA O BANCO
    conexao.close()

    # REDIRECIONA
    return redirect("/")


# INICIA O SERVIDOR
if __name__ == "__main__":

    # DEBUG=True
    # ATUALIZA O SITE AUTOMATICAMENTE
    app.run(debug=True)