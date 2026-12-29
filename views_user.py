from flask import flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from helper import FormularioLogin, FormulárioCadastro
from jogoteca import app, db
from models import Usuarios


@app.route('/login', methods = ['POST', 'GET'])
def login():
    proxima = request.args.get('proxima')
    if proxima == None:
        proxima = '/'

    form = FormularioLogin()

    return render_template('login.html' ,titulo = 'Faca seu login', proxima = proxima, form = form)

@app.route('/login/autenticar', methods = ['POST',])
def autenticar():

    form = FormularioLogin(request.form)

    nome_de_usuario = form.usuario.data
    senha = form.senha.data

    if not form.validate_on_submit:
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

@app.route('/register', methods = ['POST', 'GET'])
def cadastrar():
    # -- Validar se o usuário está logado antes de permiti-lo criar uma conta -- #
    if 'usuario_logado' in session and session['usuario_logado']:  # noqa: RUF019
        flash('Você já está logado', 'danger')
        return redirect(url_for('index'))

    form = FormulárioCadastro()
    
    return render_template('register.html', titulo='Criar conta', form = form)

@app.route('/register/new-register', methods = ['POST', 'GET'])
def cadastrar_novo():

    form = FormulárioCadastro(request.form)

    nome = form.nome.data.title()
    nickname = form.usuario.data.strip()
    senha = form.senha.data.strip()

    # -- Validacão de seguranca para o próprio usuário -- #
    if not form.validate_on_submit:
        return redirect(url_for('cadastrar'))

    if len(nickname.split()) <= 1:
        flash('Digite seu nome completo', 'danger')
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