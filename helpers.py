import os

def recupera_imagem(id):
    for nome_arq in os.listdir('../jogoteca/uploads'):
        if f'capa{id}.jpg' == nome_arq:
            return nome_arq
    return f'capa_padrao.jpg'