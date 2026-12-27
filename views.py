from flask import flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from jogoteca import app, db
from models import Jogos, Usuarios

CATEGORIAS = ['Ação', 'Aventura', 'RPG', 'Terror', 'Tiro', 'Estratégia',
              'Simulação', 'Esporte', 'Corrida', 'Luta', 'Plataforma',
                'Quebra-cabeça', 'Sobrevivência', 'Musical', 'Casual']


@app.route('/')
def index():
    lista = Jogos.query.order_by(Jogos.id)
    return render_template('lista.html', titulo = 'Jogos', jogos = lista)

@app.route('/new-game')
def novo():
    if 'usuario_logado' not in session or session['usuario_logado'] == None:
        flash('Você deve estar logado para acessar esta página.', 'danger')
        return redirect(url_for('login')+'?proxima='+url_for('novo'))
    else:
        return render_template('create.html', titulo = 'Novo Jogo')

@app.route('/new-game/create', methods = ['POST',])
def criar():
    nome = request.form['nome'].strip().title()
    categoria = request.form['categoria'].strip().title()
    console = request.form['console'].strip().upper()
    if nome == '' or categoria == '' or console == '':
        flash('Nenhum campo deve estar vazio', 'danger')
        return redirect(url_for('novo'))

    jogo = Jogos.query.filter_by(nome = nome).first()

    if jogo:
        flash('Jogo já existente!', 'danger')
        return redirect(url_for('index'))

    novo_jogo = Jogos(nome = nome, categoria = categoria, console = console)
    db.session.add(novo_jogo)
    db.session.commit()

    return redirect(url_for('index'))

@app.route('/add', methods = ['POST',])
def add():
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

@app.route('/editar/<int:id>/<int:ajuda>')
def editar(id, ajuda):
    if ajuda not in [0, 1]:
        ajuda = 0
    jogo = Jogos.query.filter_by(id=id).first()
    return render_template('edit.html', titulo = 'Editar jogo', jogo = jogo, ajuda=ajuda)

@app.route('/editar-jogo', methods = ['POST', 'GET'])
def editar_jogo():
    id = request.form['id']
    jogo = Jogos.query.filter_by(id=id).first()

    nome = request.form['nome'].strip().title()
    categoria = request.form['categoria'].strip().title()
    console = request.form['console'].strip().upper()

    jogo_editado = Jogos.query.filter_by(nome = nome).first()

    if jogo_editado and jogo_editado.nome != jogo.nome:
        flash('Este jogo já existe em nossa lista.', 'danger')
        return redirect(url_for('editar', id=id, ajuda=0))
    elif jogo_editado.categoria not in CATEGORIAS:
        flash('Categoria não aceita.', 'danger')
        return redirect(url_for('editar', id=id, ajuda=1))
    
    jogo.nome = nome
    jogo.categoria = categoria
    jogo.console = console
    db.session.commit()
    
    flash('Jogo editado!', 'success')
    return redirect(url_for('index'))

@app.route('/remove', methods = ['POST', 'GET'])
def remove():
    lista = Jogos.query.order_by(Jogos.id)
    return render_template('remove.html', titulo = 'Remover jogo', jogos = lista)

@app.route('/remove-game', methods=['POST', 'GET'])
def remove_game():
    id = request.form['id']

    if id == '':
        flash('O campo de "ID" não deve estar vazio', 'danger')
        return redirect(url_for('remove'))
    if int(id) <= 0:
        flash('O campo de "ID" deve conter um número maior que 0', 'danger')
        return redirect(url_for('remove'))
    jogo = Jogos.query.filter_by(id=id).first()

    if jogo:
        nome = jogo.nome
        db.session.delete(jogo)
        db.session.commit()
        flash(f'{nome} removido!', 'success')
        return redirect(url_for('index'))

    else:
        flash('Não existe um jogo com esse ID em nossa lista.', 'danger')
        return redirect(url_for('remove'))

@app.route('/help', methods=['POST', 'GET'])
def ajuda():
    return render_template('categories.html', categorias=CATEGORIAS, titulo = 'Categorias')

@app.route('/register', methods = ['POST', 'GET'])
def cadastrar():
    return render_template('register.html', titulo='Criar conta')

@app.route('/cadastrar-novo', methods = ['POST', 'GET'])
def cadastrar_novo():
    nome = request.form['nome'].strip().title()
    nickname = request.form['nickname'].strip()
    senha = request.form['senha'].strip()

    # Verificacão de seguranca para o próprio usuário 
    if len(nome.split()) == 1:
        flash('Digite seu nome completo', 'danger')
        return redirect(url_for('cadastrar'))

    if len(nickname) < 8:
        flash('Seu nome de usuário deve conter ao menos 8 caracteres', 'danger')
        return redirect(url_for('cadastrar'))

    if len(senha) < 8:
        flash('Sua senha deve conter ao menos 8 caracteres', 'danger')
        return redirect(url_for('cadastrar'))

    usuario = Usuarios.query.filter_by(nickname=nickname).first()
    if usuario:
        flash('Já existe alguém com esse nome de usuário.', 'danger')
        return redirect(url_for('cadastrar'))
    senha_hash = generate_password_hash(senha)
    novo_usuario = Usuarios(nome = nome, nickname = nickname, senha = senha_hash)
    db.session.add(novo_usuario)
    db.session.commit()
    session['usuario_logado'] = nickname
    flash('Conta criada com sucesso!', 'success')
    return redirect(url_for('index'))
