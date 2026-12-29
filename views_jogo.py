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

from helper import (
    FormularioDelete,
    FormularioEdit,
    FormularioJogo,
    api_logs,
    error_logs,
    procurar_jogo,
)
from jogoteca import app, db
from models import EmptyForm, Jogos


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
        form = FormularioJogo()
        return render_template('create.html', titulo = 'Novo Jogo', form = form)

@app.route('/new-game/create', methods = ['POST', 'GET'])
def criar():
    # -- Caso a pessoa escreva a URL dessa rota (daria erro por falta de informacões do formulário) -- #
    if request.method == 'GET':
        return redirect(url_for('novo'))

    form = FormularioJogo(request.form)

    if not form.validate_on_submit:
        return redirect(url_for('novo'))
    
    nome = form.nome.data.strip().title()
    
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
        if dados[0]['genres']:
            categorias = ', '.join(
            genero['name'] for genero in 
            dados[0]['genres']
            )
            antes, virgula, depois = categorias.rpartition(", ")
            if virgula:
                categorias = antes + " e " + depois
        else:
            error_logs(TypeError, f'O jogo {nome} não possui "gêneros" na API.')
            categorias = 'Este jogo não possui gêneros segundo nossa fonte.'

        # -- Pegando todos os consoles do jogo na API -- #
        if dados[0]['platforms']:
            consoles = ", ".join(
            console["platform"]["name"].upper()
            for console in dados[0]["platforms"]
            )   

            antes, virgula, depois = consoles.rpartition(", ")
            if virgula:
                consoles = antes + " e " + depois
        else:
            error_logs(TypeError, f'O jogo {nome} não possui "consoles" na API.')
            consoles = 'Este jogo não possui consoles segundo nossa fonte.'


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
            
        except (KeyError, IndexError) as err:
            error_logs(KeyError, err)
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

@app.route('/editar/<int:id>')
def editar(id):
    if "usuario_logado" not in session or not session['usuario_logado']:
        flash('Você deve estar logado para acessar esta página', 'danger')
        return redirect(url_for('login', proxima = f'editar/{id}'))

    capa_jogo = f'capa{id}.jpg'

    form = FormularioEdit()
    
    jogo = Jogos.query.filter_by(id=id).first()
    return render_template('edit.html', titulo = 'Editar jogo', jogo = jogo, capa_jogo = capa_jogo, form = form)

@app.route('/editar-jogo', methods = ['POST', 'GET'])
def editar_jogo():
    id = request.form['id']
    jogo = Jogos.query.filter_by(id=id).first()

    form = FormularioEdit(request.form)

    categorias = form.categorias.data.strip().title()
    consoles = form.consoles.data.strip().upper()

    if not categorias or not consoles:
        flash('Todos os campos devem ser preenchidos', 'danger')
        return redirect(url_for('editar', id=id, ajuda=0))

    if categorias != jogo.categorias or consoles != jogo.consoles:
        api_logs(id, categorias=categorias, consoles=consoles)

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

    form = FormularioDelete()

    return render_template('remove.html', titulo = 'Remover jogo', jogos = lista, form = form)

@app.route('/remove/remove-game', methods=['POST', 'GET'])
def remove_game():
    form = FormularioDelete(request.form)

    id = form.id.data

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

@app.route('/images/<nome_arquivo>')
def image(nome_arquivo):
    return send_from_directory('uploads', nome_arquivo)
