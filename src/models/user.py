from flask_login import UserMixin, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from src.ext import db
from src.models.base import BaseModel

class User(BaseModel, UserMixin):

    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), nullable=False)
    _password = db.Column(db.String(255), nullable=False)

    books = db.relationship("Book", back_populates='users', secondary='books_users')

    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'))
    role = db.relationship("Role")

    def __repr__(self):
        return self.username

    def _get_password(self):
        return self._password

    def _set_password(self, password):
        self._password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)

    def can_access_book(self, book_id):
        print('book_id', book_id)
        if current_user.role.can_create('role'):
            return True

        return any(book.id == int(book_id) for book in self.books)

    password = db.synonym('_password', descriptor=property(_get_password, _set_password))