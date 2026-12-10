from collections import defaultdict
from io import BytesIO
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom import minidom
from openpyxl import Workbook
from openpyxl.styles import Font
import re

from flask import Blueprint, render_template, request, send_file, abort, jsonify
from flask_login import current_user
from sqlalchemy import or_, and_, func, case, literal_column
from sqlalchemy.orm import selectinload


from src.models import Book, Paragraph, Word
from src.utils import make_word_matcher
from src.ext import db

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    books = Book.query.all()
    return render_template("main/index.html", books=books)

def text_filter(column, value, exact):
    if exact:
        return func.lower(column) == value.lower()
    return column.ilike(f"%{value}%")


def build_search_query(args):
    q_book = args.get('q_book')
    q_word = args.get('q_word', '').strip()
    q_lemma = args.get('q_lemma', '').strip()
    q_translation = args.get('q_translation', '').strip()
    q_grammar = args.get('q_grammar', '').strip()
    exact = args.get('match') == 'exact'

    if not any([q_word, q_lemma, q_translation, q_grammar]):
        return None, q_word, q_lemma, q_translation, q_grammar, exact

    query = Paragraph.query

    if q_book:
        query = query.filter(Paragraph.book.has(Book.title == q_book))

    if q_word:
        if exact:
            query = query.filter(
                Paragraph.words.any(func.lower(Word.text) == q_word)
            )
        else:
            query = query.filter(
                or_(
                    Paragraph.text.ilike(f"%{q_word}%"),
                    Paragraph.greek_text.ilike(f"%{q_word}%"),
                )
            )

    word_conditions = []
    if q_translation:
        word_conditions.append(
            or_(
                text_filter(Word.greek_text, q_translation, exact),
                text_filter(Word.armenian_text, q_translation, exact),
                text_filter(Word.english_text, q_translation, exact),
            )
        )
    if q_lemma:
        word_conditions.append(text_filter(Word.lemma, q_lemma, exact))
    if q_grammar:
        word_conditions.append(
            Word.grammar == q_grammar if exact
            else Word.grammar.ilike(f"{q_grammar}%")
        )

    if word_conditions:
        query = query.filter(Paragraph.words.any(and_(*word_conditions)))

    results = query.options(selectinload(Paragraph.words)).all()
    return results, q_word, q_lemma, q_translation, q_grammar, exact


@main_bp.route('/search')
def search():
    results, q_word, q_lemma, q_translation, q_grammar, exact = build_search_query(request.args)

    books = Book.query.all()

    grammar_list = sorted(
        row.grammar
        for row in Word.query.with_entities(Word.grammar).distinct()
        if row.grammar
    )

    return render_template(
        "main/search_results.html",
        results=results,
        query=q_word,
        books=books,
        grammar_list=grammar_list,
        word_match=make_word_matcher(q_word, q_lemma, q_translation, q_grammar),
        exact=exact
    )


@main_bp.route('/search/export')
def export_search():
    results, *_ = build_search_query(request.args)
    results = list(results)
    if not results:
        abort(404)

    wb = Workbook()

    #Sheet 1: search results
    ws = wb.active
    ws.title = "Search results"

    ws.append(["search link: ", request.url.replace('/export', '')])
    ws.append([])
    ws.append(["Book", "Chapter", "Paragraph", "Text", "Greek text"])
    for cell in ws[3]:
        cell.font = Font(bold=True)

    for p in results:
        ws.append([
            p.book.title,
            p.chapter_number,
            p.index,
            p.text,
            p.greek_text or "",
        ])

    ws.freeze_panes = "A4"  # keep the header row (row 3) visible
    for col, width in zip("ABCDE", (30, 10, 10, 100, 100)):
        ws.column_dimensions[col].width = width

    #Sheet 2: words
    ws_words = wb.create_sheet("Words")
    ws_words.append([
        "Book", "Chapter", "Paragraph",
        "Position", "Text", "Greek text", "Armenian text", "English text",
        "Lemma", "Grammar",
    ])
    for cell in ws_words[1]:
        cell.font = Font(bold=True)

    # Fetch all words for the paragraphs in the results (chunked)
    paragraph_ids = [p.id for p in results]
    words_by_paragraph = defaultdict(list)
    CHUNK = 500
    for i in range(0, len(paragraph_ids), CHUNK):
        chunk = paragraph_ids[i:i + CHUNK]
        words = (
            Word.query
            .filter(Word.paragraph_id.in_(chunk))
            .order_by(Word.paragraph_id, Word.position)
            .all()
        )
        for w in words:
            words_by_paragraph[w.paragraph_id].append(w)

    # Write rows in the same order as the search results
    for p in results:
        for w in words_by_paragraph.get(p.id, []):
            ws_words.append([
                p.book.title,
                p.chapter_number,
                p.index,
                w.position,
                w.text,
                w.greek_text or "",
                w.armenian_text or "",
                w.english_text or "",
                w.lemma or "",
                w.grammar or "",
            ])

    ws_words.freeze_panes = "A2"
    for col, width in zip("ABCDEFGHIJ", (30, 10, 10, 10, 20, 20, 20, 20, 20, 25)):
        ws_words.column_dimensions[col].width = width
    ws_words.auto_filter.ref = ws_words.dimensions  # filter dropdowns on the header

    #Output
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)

    return send_file(
        buf,
        as_attachment=True,
        download_name="search_results.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

@main_bp.route("/book")
@main_bp.route("/book/<int:book_id>")
@main_bp.route("/book/<int:book_id>/<int:chapter_number>")
@main_bp.route("/book/<int:book_id>/<int:chapter_number>/<int:paragraph_index>")
def view_book(book_id=1, chapter_number=1, paragraph_index=None):
    book = Book.query.get(book_id)

    paragraphs = Paragraph.query.filter_by(book_id=book_id, chapter_number=chapter_number)
    if paragraph_index is not None:
        paragraphs = paragraphs.filter_by(index=paragraph_index)

    paragraphs = paragraphs.order_by(Paragraph.index).all()
    return render_template("main/view_book.html", book=book, paragraphs=paragraphs)

@main_bp.route("/export_xml/<int:book_id>")
def export_xml(book_id):
    book = Book.query.get(book_id)

    root = Element("book")
    metadata = SubElement(root, "metadata")
    title = SubElement(metadata, "Title")
    title.text = book.title

    details = SubElement(metadata, "Details")
    details.text = book.additional_details or ""

    chapters_el = SubElement(root, "chapters")
    chapters = defaultdict(list)

    for paragraph in sorted(book.paragraphs, key=lambda p: (p.chapter_number, p.index)):
        chapters[paragraph.chapter_number].append(paragraph)

    for chapter_number, paragraphs in sorted(chapters.items()):
        chapter_el = SubElement(chapters_el,"chapter",{"index": str(chapter_number)})
        paragraphs_el = SubElement(chapter_el, "paragraphs")

        for paragraph in paragraphs:
            paragraph_el = SubElement(
                paragraphs_el,"paragraph",{
                    "index": str(paragraph.index),
                    "text": paragraph.text,
                    "greek": paragraph.greek_text,
                },
            )

            notes_el = SubElement(paragraph_el, "notes")
            for note in paragraph.notes:
                note_attrs = {"text": note.text}
                if note.color:
                    note_attrs["color"] = note.color
                SubElement(notes_el, "note", note_attrs)

            words_el = SubElement(paragraph_el, "words")

            for word in sorted(paragraph.words, key=lambda w: w.position):
                SubElement(
                    words_el,
                    "word",
                    {
                        "index": str(word.position),
                        "content": word.text or "",
                        "lemma": word.lemma or "",
                        "gram": word.grammar or "",
                        "grc": word.greek_text or "",
                        "arm": word.armenian_text or "",
                        "eng": word.english_text or "",
                    },
                )

    xml_bytes = minidom.parseString(tostring(root, encoding="utf-8")).toprettyxml(
        indent="\t", encoding="utf-8"
    )
    xml_string = xml_bytes.decode("utf-8")
    buffer = BytesIO(xml_string.encode("utf-8"))
    return send_file(
        buffer,
        mimetype="application/xml",
        as_attachment=True,
        download_name=f"{book.title}.xml",
    )


@main_bp.route("/word/<int:word_id>", methods=["GET", "POST"])
def tagger(word_id):
    if not current_user.is_authenticated:
        return "Unauthorized", 401

    word = Word.query.get(word_id)
    if word is None:
        return "Word not found", 404

    if not current_user.can_access_book(word.paragraph.book_id):
        return "unauthorized", 401

    if request.method == "GET":
        fields = {
            "lemma": Word.lemma,
            "grammar": Word.grammar,
            "greek": Word.greek_text,
            "armenian": Word.armenian_text,
            "english": Word.english_text,
        }
        # NULL and "" count as the same value when grouping
        values = [func.coalesce(column, literal_column("''")) for column in fields.values()]

        match = Word.text == word.text
        if word.lemma:
            match = or_(match, Word.lemma == word.lemma)

        exact_match = func.max(case((Word.text == word.text, 1), else_=0))
        usage_count = func.count(Word.id)

        rows = (
            db.session.query(
                *(value.label(name) for name, value in zip(fields, values)),
                usage_count.label("count"),
            )
            .filter(
                Word.id != word.id,
                match,
                or_(*(column != "" for column in fields.values())),  # also excludes all-NULL rows
            )
            .group_by(*values)
            .order_by(exact_match.desc(), usage_count.desc(), func.max(Word.id).desc())
            .limit(5)
            .all()
        )
        return jsonify([dict(row._mapping) for row in rows])

    elif request.method == "POST":
        word.lemma = request.json["lemma"] if request.json["lemma"] != "None" else None
        word.greek_text = (
            request.json["greek"] if request.json["greek"] != "None" else None
        )
        word.english_text = (
            request.json["english"] if request.json["english"] != "None" else None
        )
        word.armenian_text = (
            request.json["armenian"] if request.json["armenian"] != "None" else None
        )
        word.grammar = (
            request.json["grammar"] if request.json["grammar"] != "None" else None
        )
        word.save()
        return "Success", 200


    return "Method not allowed", 405


@main_bp.route("/about")
def about():
    return render_template("main/about.html")


@main_bp.route("/methodology")
def methodology():
    return render_template("main/methodology.html")
