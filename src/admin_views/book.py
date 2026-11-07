from datetime import datetime
from flask_ckeditor import CKEditorField
from flask_login import current_user

from src.admin_views.base import SecureModelView
from src.models import User, Book

class BookView(SecureModelView):
    column_list = ("title", "additional_details")
    form_excluded_columns = ("date_created", "paragraphs", "date_modified", "users")
    form_overrides = {"additional_details": CKEditorField}

    def on_model_change(self, form, model, is_created):
        model.date_modified = datetime.now()

        if is_created and not current_user.role.can_create('role'):
            model.users.append(current_user)

    def _apply_user_filter(self, query):
        if current_user.role.can_create("role"):
            return query

        return query.filter(
            Book.users.any(User.id == current_user.id)
        )

    def get_query(self):
        return self._apply_user_filter(super().get_query())

    def get_count_query(self):
        return self._apply_user_filter(super().get_count_query())