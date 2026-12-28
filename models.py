from jogoteca import db


class Jogos(db.Model):
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nome = db.Column(db.String(50), nullable=False)
    categorias = db.Column(db.String(100), nullable=False)
    consoles = db.Column(db.String(200), nullable=False)
    image = db.Column(db.String(200), nullable=False)

    def __repr__(self):
        return f'<Name {self.nome!r}>'

class Usuarios(db.Model):
    nickname = db.Column(db.String(100), primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    senha = db.Column(db.String, nullable=False)

    def __repr__(self):
        return f'<Name {self.nome!r}>'


class EmptyForm(Exception):
    pass
