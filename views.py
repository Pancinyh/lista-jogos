import os
from pathlib import Path
from shutil import copyfile

import requests
from flask import (
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import recupera_imagem
from jogoteca import app, db
from models import EmptyForm, Jogos, Usuarios


# API RAWG
def procurar_jogo(jogo_nome):
    resultado = requests.get(
        "https://api.rawg.io/api/games",
        params={
            'key': "7af54d90639d437483e39ea047ca381a",
            'search': jogo_nome,
            'page_size': 5,
            'language': 'pt-br'
        }
    )
    if not resultado.json()['results']:
        return None
    return resultado.json()['results']


@app.route('/')
def index():
    lista = Jogos.query.order_by(Jogos.id)
    return render_template('lista.html', titulo = 'Jogos', jogos = lista)

@app.route('/new-game', methods=["POST", "GET"])
def novo():
    # -- Verificando se o cliente está logado -- #
    if 'usuario_logado' not in session or not session['usuario_logado']:
        flash('Você deve estar logado para acessar esta página.', 'danger')
        return redirect(url_for('login')+'?proxima='+url_for('novo'))
    else:
        return render_template('create.html', titulo = 'Novo Jogo')

@app.route('/new-game/create', methods = ['POST', 'GET'])
def criar():
    # -- Caso a pessoa escreva a URL dessa rota (daria erro por falta de informacões do formulário) -- #
    if request.method == 'GET':
        return redirect(url_for('novo'))

    
    nome = request.form['nome'].strip().title()
    
    if not nome:
        flash('Nenhum campo deve estar vazio', 'danger')
        return redirect(url_for('novo'))

    jogo = Jogos.query.filter_by(nome = nome).first()

    if jogo:
        flash('Jogo já existente!', 'danger')
        return redirect(url_for('novo'))

    if dados := procurar_jogo(nome): 
        nome = dados[0]['name']

        # -- Pegando todos os gêneros do jogo na API -- #
        categorias = ', '.join(
        genero['name'] for genero in 
        dados[0]['genres']
        )
        antes, virgula, depois = categorias.rpartition(", ")
        if virgula:
            categorias = antes + " e " + depois

        # -- Pegando todos os consoles do jogo na API -- #
        consoles = ", ".join(
        console["platform"]["name"]
        for console in dados[0]["platforms"]
        )   

        antes, virgula, depois = consoles.rpartition(", ")
        if virgula:
            consoles = antes + " e " + depois

        # -- Adicionando o jogo -- #

        novo_jogo = Jogos(nome = nome, categorias = categorias, consoles = consoles, image='IMAGEM')
        db.session.add(novo_jogo)
        db.session.commit()

        pasta_imagens = Path(app.root_path) / 'uploads'
        pasta_imagens.mkdir(parents=True, exist_ok=True)
        
        caminho_imagem = pasta_imagens / f"capa{novo_jogo.id}.jpg"

        try:
            url_imagem = dados[0]['background_image']
            if not url_imagem:
                raise KeyError('Sem imagem para esse jogo')
            
        except (KeyError, IndexError):
            imagem_padrao = pasta_imagens / 'capa-padrao.jpg'
            copyfile(imagem_padrao, caminho_imagem)
        else:
            resposta = requests.get(url_imagem, timeout=15)
            resposta.raise_for_status()
            
            caminho_imagem.write_bytes(resposta.content)
            
        flash('Jogo adicionado com sucesso!', 'success')
        return redirect(url_for('index'))
    
    flash('Esse jogo não existe segundo nossa fonte', 'danger')
    return redirect(url_for('novo'))

@app.route('/login', methods = ['POST', 'GET'])
def login():
    proxima = request.args.get('proxima')
    if proxima == None:
        proxima = '/'
    return render_template('login.html' ,titulo = 'Faca seu login', proxima = proxima)

@app.route('/autenticar', methods = ['POST',])
def autenticar():
    nome_de_usuario = request.form['usuario']
    senha = request.form['senha']

    if nome_de_usuario == '' or senha == '':
        flash('Os campos de "Nome de usuário" e "Senha" devem ser preenchidos', 'danger')
        return redirect(url_for('login'))
    usuario = Usuarios.query.filter_by(nickname = nome_de_usuario).first()
    if usuario:
        if check_password_hash(usuario.senha, senha):
            session['usuario_logado'] = usuario.nickname
            flash(usuario.nickname + ' logado com sucesso!', 'success')
            proxima_pagina = request.form['proxima']
            return redirect(proxima_pagina)
        else:
            flash("Usuário não logado.", "danger")
            return redirect(url_for('login'))
    else:
        flash('Usuário não logado.', 'danger')
        return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session['usuario_logado'] = None
    flash('Logout efetuado com sucesso!', 'success')
    return redirect(url_for('index'))

@app.route('/editar/<int:id>')
def editar(id):
    if "usuario_logado" not in session or not session['usuario_logado']:
        flash('Você deve estar logado para acessar esta página', 'danger')
        return redirect(url_for('login', proxima = f'editar/{id}'))

    capa_jogo = recupera_imagem(id)
    
    jogo = Jogos.query.filter_by(id=id).first()
    return render_template('edit.html', titulo = 'Editar jogo', jogo = jogo, capa_jogo = capa_jogo)

@app.route('/editar-jogo', methods = ['POST', 'GET'])
def editar_jogo():
    id = request.form['id']
    jogo = Jogos.query.filter_by(id=id).first()

    categorias = request.form['categorias'].strip().title()
    consoles = request.form['consoles'].strip().upper()

    if not categorias or not consoles:
        flash('Todos os campos devem ser preenchidos', 'danger')
        return redirect(url_for('editar', id=id, ajuda=0))

    jogo.categorias = categorias
    jogo.consoles = consoles
    db.session.commit()
    
    flash('Jogo editado!', 'success')
    return redirect(url_for('index'))

@app.route('/remove', methods = ['POST', 'GET'])
def remove():
    if "usuario_logado" not in session or not session['usuario_logado']:
        flash('Você deve estar logado para acessar esta página', 'danger')
        return redirect(url_for('login', proxima='remove'))
    lista = Jogos.query.order_by(Jogos.id)
    return render_template('remove.html', titulo = 'Remover jogo', jogos = lista)

@app.route('/remove-game', methods=['POST', 'GET'])
def remove_game():
    id = request.form['id']

    # -- Validacão do formulário -- #
    try:
        if not id:
            raise EmptyForm
        if int(id) <= 0:
            raise ValueError
    except (ValueError, TypeError):
        flash('O campo "ID" deve conter apenas números maiores que 0', 'danger')
        return redirect(url_for('remove'))
    except EmptyForm:
        flash('O campo "ID" deve ser preenchido', 'danger')
        return redirect(url_for('remove'))

    jogo = Jogos.query.filter_by(id=id).first()

    if jogo :
        nome = jogo.nome
        os.remove(f'../jogoteca/uploads/capa{jogo.id}.jpg')
        db.session.delete(jogo)
        db.session.commit()
        
        flash(f'{nome} removido!', 'success')
        return redirect(url_for('index'))
    flash('Não existe um jogo com esse ID em nossa lista.', 'danger')
    return redirect(url_for('remove'))

@app.route('/register', methods = ['POST', 'GET'])
def cadastrar():
    # -- Validar se o usuário está logado antes de permiti-lo criar uma conta -- #
    if 'usuario_logado' in session and session['usuario_logado']:
        flash('Você já está logado', 'danger')
        return redirect(url_for('index'))
    
    return render_template('register.html', titulo='Criar conta')

@app.route('/cadastrar-novo', methods = ['POST', 'GET'])
def cadastrar_novo():
    nome = request.form['nome'].strip().title()
    nickname = request.form['nickname'].strip()
    senha = request.form['senha'].strip()

    # -- Validacão de seguranca para o próprio usuário -- #
    if len(nome.split()) == 1:
        flash('Digite seu nome completo', 'danger')
        return redirect(url_for('cadastrar'))

    elif len(nickname) < 8:
        flash('Seu nome de usuário deve conter ao menos 8 caracteres', 'danger')
        return redirect(url_for('cadastrar'))

    elif len(senha) < 8:
        flash('Sua senha deve conter ao menos 8 caracteres', 'danger')
        return redirect(url_for('cadastrar'))

    # -- Verificando se existe alguem com esse nickname no banco de dados -- #
    usuario = Usuarios.query.filter_by(nickname=nickname).first()
    if usuario:
        flash('Já existe alguém com esse nome de usuário.', 'danger')
        return redirect(url_for('cadastrar'))

    # -- Criando sua conta -- #
    senha_hash = generate_password_hash(senha)
    novo_usuario = Usuarios(nome = nome, nickname = nickname, senha = senha_hash)
    db.session.add(novo_usuario)
    db.session.commit()
    session['usuario_logado'] = nickname
    flash('Conta criada com sucesso!', 'success')
    return redirect(url_for('index'))

@app.route('/images/<nome_arquivo>')
def image(nome_arquivo):
    return send_from_directory('uploads', nome_arquivo)
