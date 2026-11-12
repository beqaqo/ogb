from datetime import datetime

from flask_login import current_user
from flask_admin.model import InlineFormAdmin
from wtforms.fields import StringField

from src.admin_views.base import SecureModelView
from src.models import Note, Word, Paragraph, User, Book
from src.utils import populate_words
from src.utils import remove_punctuation, remove_trailing_spaces

class InlineNote(InlineFormAdmin):
    form_excluded_columns = ('date_created', 'date_modified')

class ParagraphView(SecureModelView):
    column_list = ("book", "chapter_number", "index", "text", "greek_text")
    column_searchable_list = ("text", "greek_text")

    form_columns = ("book", "index", "chapter_number", "text", "greek_text", "notes", "old_text")
    form_extra_fields = {"old_text": StringField("")}
    form_widget_args = {"old_text": {"style": "display: none"}}

    inline_models = [InlineNote(Note)]

    def on_form_prefill(self, form, id):
        form.old_text.data = form.text.data

    def on_model_change(self, form, model, is_created):
        model.date_modified = datetime.now()
        if is_created or form.text.data != form.old_text.data:
            populate_words(model)

    def _apply_user_filter(self, query):
        if current_user.role.can_create('role'):
            return query

        return query.filter(
            Paragraph.book.has(
                Book.users.any(User.id == current_user.id)
            )
        )

    def get_query(self):
        return self._apply_user_filter(super().get_query())

    def get_count_query(self):
        return self._apply_user_filter(super().get_count_query())
