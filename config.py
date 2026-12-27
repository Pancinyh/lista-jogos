import os

SECRET_KEY = os.environ.get('NARUTO_RASENGAN')

SQLALCHEMY_DATABASE_URI = \
    'mysql+mysqlconnector://root:admin@localhost/jogoteca'
