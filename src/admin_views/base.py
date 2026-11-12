from flask_admin import AdminIndexView, expose
from flask_admin.contrib.sqla import ModelView
from flask_login import current_user
from flask import redirect, url_for, request
from sqlalchemy import or_

from src.models.word import Word


class SecureModelView(ModelView):
    def is_accessible(self):
        return current_user.is_authenticated and current_user.role.can_view(self.endpoint)

    def inaccessible_callback(self, name, **kwargs):
        return redirect(url_for('auth.login', next=request.url))

    @property
    def can_create(self):
        default = super().can_create
        if default != False and not current_user.role.can_create(self.endpoint):
            return False
        return default

    @property
    def can_edit(self):
        default = super().can_edit
        if default != False and not current_user.role.can_edit(self.endpoint):
            return False
        return default

    @property
    def can_delete(self):
        default = super().can_delete
        if default != False and not current_user.role.can_delete(self.endpoint):
            return False
        return default

class SecureIndexView(AdminIndexView):
    def is_accessible(self):
        return current_user.is_authenticated

    def inaccessible_callback(self, name, **kwargs):
        return redirect(url_for('auth.login', next=request.url))

    @expose('/')
    def index(self):
        untagged_words = Word.query.filter(
            or_(
                Word.lemma.in_([None, ""]),
                Word.grammar.in_([None, ""]),
                Word.greek_text.in_([None, ""]),
                Word.english_text.in_([None, ""]),
                Word.armenian_text.in_([None, ""])
            )
        ).limit(20).all()

        return self.render('admin/dashboard.html', untagged_words=untagged_words)