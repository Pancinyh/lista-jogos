import os

SECRET_KEY = "SECRET_KEY"

UPLOAD_ARQ = os.path.dirname(os.path.abspath('jogoteca') + '/uploads')

SQLALCHEMY_DATABASE_URI = \
    'mysql+mysqlconnector://root:admin@localhost/jogoteca'
