import os
from datetime import date

import requests
from flask_wtf import FlaskForm
from wtforms import IntegerField, PasswordField, StringField, SubmitField, validators


class FormularioJogo(FlaskForm):
    nome =  StringField('Nome do Jogo', [validators.DataRequired(), validators.Length(min=1, max=50)])
    salvar = SubmitField('Salvar')

class FormularioEdit(FlaskForm):
    categorias = StringField('Categorias', [validators.DataRequired(), validators.Length(min= 1, max= 100)])
    consoles = StringField('Consoles', [validators.DataRequired(), validators.Length(min= 1, max= 200)])
    salvar = SubmitField('Salvar')

class FormularioDelete(FlaskForm):
    id = IntegerField('ID do jogo', [validators.DataRequired(), validators.Length(min=1, max=1000000000)])
    salvar = SubmitField('Salvar')

class FormularioLogin(FlaskForm):
    usuario = StringField('Nome de usuário', [validators.DataRequired(), validators.Length(min=8, max=100)])
    senha = PasswordField('Senha', [validators.DataRequired(), validators.Length(min=8, max=250)])
    salvar = SubmitField('Salvar')

class FormulárioCadastro(FlaskForm):
    nome = StringField('Nome completo', [validators.DataRequired(), validators.Length(min=1, max=100)])
    usuario = StringField('Nome de usuário', [validators.DataRequired(), validators.Length(min=8, max=100)])
    senha = PasswordField('Senha', [validators.DataRequired(), validators.Length(min=8, max=250)])
    salvar = SubmitField('Salvar')

def error_logs(tipo, msg=str):
    with open('error-logs.txt', 'a') as arq:
        arq.write(f'\n{date.today()} | Type: {tipo.__name__} | Message: {msg}\n')

def api_logs(jogo_id, categorias=None, consoles=None):
    from models import Jogos

    jogo = Jogos.query.filter_by(id=jogo_id).first()
    with open('api-logs.txt', 'a') as arq:
        arq.write(
            f"""NOME DO JOGO: {jogo.nome}
    Gêneros: {jogo.categorias}
    Consoles: {jogo.consoles}
*ALTERACÕES*:
    Categorias: {categorias if categorias != jogo.categorias else 'SEM ALTERACÕES'}
    Consoles: {consoles if consoles != jogo.consoles else 'SEM ALTERACÕES'}
-----/-----/-----/-----/-----/-----/-----/-----/-----/-----/-----/-----/-----/-----/-----/-----/
\n"""
        )

# API RAWG
def procurar_jogo(jogo_nome):
    resultado = requests.get(
        "https://api.rawg.io/api/games",
        params={
            'key': os.environ['RAWG_API_KEY'],
            'search': jogo_nome,
            'page_size': 5,
            'language': 'pt-br'
        }
    )
    if not resultado.json()['results']:
        return None
    return resultado.json()['results']