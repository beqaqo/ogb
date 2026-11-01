from src.ext import db
from src.models.base import BaseModel
from src.enums import Permission

class Role(BaseModel):

    __tablename__ = 'roles'

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(64), nullable=False)

    book_permissions = db.Column(db.SmallInteger, default=0)
    paragraph_permissions = db.Column(db.SmallInteger, default=0)
    word_permissions = db.Column(db.SmallInteger, default=0)
    user_permissions = db.Column(db.SmallInteger, default=0)
    role_permissions = db.Column(db.SmallInteger, default=0)

    def __repr__(self):
        return self.name

    def can_view(self, module):
        return bool(getattr(self, f"{module}_permissions", False) & Permission.View.value)

    def can_create(self, module):
        return bool(getattr(self, f"{module}_permissions", False) & Permission.Create.value)

    def can_edit(self, module):
        return bool(getattr(self, f"{module}_permissions", False) & Permission.Edit.value)
    
    def can_delete(self, module):
        return bool(getattr(self, f"{module}_permissions", False) & Permission.Delete.value)