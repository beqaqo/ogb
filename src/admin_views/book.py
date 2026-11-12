from datetime import datetime
import pandas as pd

from flask import request, jsonify
from flask_admin import expose
from flask_ckeditor import CKEditorField
from flask_login import current_user

from src.ext import db
from src.admin_views.base import SecureModelView
from src.models import User, Book, Paragraph, Note
from src.utils import populate_words

REQUIRED_COLUMNS = ['CHAPTER', 'VERSE', 'GEORGIAN', 'GREEK']
NOTE_MAX_LENGTH = 256

class BookView(SecureModelView):
    column_list = ("title", "additional_details")
    form_excluded_columns = ("date_created", "paragraphs", "date_modified", "users")
    form_overrides = {"additional_details": CKEditorField}
    edit_template = 'admin/book/edit.html'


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

    @expose('/upload_excel', methods=['POST'])
    def upload_excel(self):
        file = request.files.get('file')
        book_id = request.form.get('book_id', type=int)

        if not file or not file.filename:
            return jsonify(error='No file uploaded'), 400
        if not file.filename.lower().endswith('.xlsx'):
            return jsonify(error='File must be .xlsx'), 400
        if book_id is None:
            return jsonify(error='book_id is required'), 400

        book = db.session.get(Book, book_id)

        if not current_user.role.can_create('role') and current_user not in book.users:
            return jsonify(error='You do not have access to this book'), 403

        try:
            df = pd.read_excel(file)
        except Exception as e:
            return jsonify(error=f'Could not read Excel file: {e}'), 400

        df.columns = [str(c).strip().upper() for c in df.columns]
        missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
        if missing:
            return jsonify(error=f'Missing columns: {", ".join(missing)}'), 400
        if 'NOTES' not in df.columns:
            df['NOTES'] = None

        df = df[REQUIRED_COLUMNS + ['NOTES']].dropna(how='all')

        def clean(value):
            if pd.isna(value):
                return None
            value = str(value).strip()
            return value or None

        # Existing paragraphs of this book, so re-uploading updates instead of duplicating
        existing = {
            (p.chapter_number, p.index): p
            for p in db.session.query(Paragraph).filter_by(book_id=book.id)
        }

        word_cache = {}
        errors, seen = [], set()
        try:
            for i, row in df.iterrows():
                line = i + 2  # +1 for header, +1 for 1-based Excel rows

                try:
                    chapter, verse = int(row['CHAPTER']), int(row['VERSE'])
                except (TypeError, ValueError):
                    errors.append(f'Row {line}: CHAPTER and VERSE must be whole numbers')
                    continue

                text, greek, note_text = clean(row['GEORGIAN']), clean(row['GREEK']), clean(row['NOTES'])

                if not text or not greek:
                    errors.append(f'Row {line}: GEORGIAN and GREEK must not be empty')
                    continue
                if note_text and len(note_text) > NOTE_MAX_LENGTH:
                    errors.append(f'Row {line}: NOTES is longer than {NOTE_MAX_LENGTH} characters')
                    continue
                if (chapter, verse) in seen:
                    errors.append(f'Row {line}: duplicate chapter {chapter} verse {verse}')
                    continue
                seen.add((chapter, verse))

                paragraph = existing.get((chapter, verse))
                if paragraph:
                    text_changed = paragraph.text != text
                    paragraph.text = text
                    paragraph.greek_text = greek
                else:
                    text_changed = True
                    paragraph = Paragraph(book_id=book.id, chapter_number=chapter, index=verse,
                                          text=text, greek_text=greek)
                    db.session.add(paragraph)

                if text_changed:
                    populate_words(paragraph, word_cache)

                if note_text and note_text not in [n.text for n in paragraph.notes]:
                    db.session.add(Note(paragraph=paragraph, text=note_text))

            if errors:
                db.session.rollback()
                return jsonify(error='Invalid data, nothing was saved', details=errors), 400

            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return jsonify(error=f'Failed to save data: {e}'), 500

        return jsonify(message='OK'), 200