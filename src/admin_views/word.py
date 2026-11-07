from datetime import datetime

from flask_login import current_user

from src.admin_views.base import SecureModelView
from src.models import User, Book, Paragraph, Word

class WordView(SecureModelView):
    edit_modal = True

    column_list = ("paragraph", "text", "position")
    column_editable_list = ("text", "position")
    column_searchable_list = ("paragraph.text", "text", "position")
    column_filters = ("paragraph", "text", "position")

    form_edit_rules = (
        "paragraph",
        "position",
        "text",
        "lemma",
        "grammar",
        "greek_text", 
        "armenian_text", 
        "english_text",)

    column_labels = {
        'paragraph': 'მუხლი',
        'text': 'სიტყვა',
        'position': 'რიგითობა',
        'lemma': 'ლემა',
        'grammar': 'მორფოლოგიური თეგები',
        'greek_text': 'ბერძნული თარგმანი',
        'armenian_text': 'სომხური თარგმანი',
        'english_text': 'ინგლისური თარგმანი',
    }

    def _apply_user_filter(self, query):
        if current_user.role.can_create('role'):
            return query

        return query.filter(
            Word.paragraph.has(
                Paragraph.book.has(
                    Book.users.any(User.id == current_user.id)
                )
            )
        )

    def get_query(self):
        return self._apply_user_filter(super().get_query())

    def get_count_query(self):
        return self._apply_user_filter(super().get_count_query())
