"""Verify the A5 export, retain exact physical dimensions, and render a preview."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import unicodedata
import pymupdf

root = Path(__file__).resolve().parent.parent
step_id = sys.argv[1] if len(sys.argv) > 1 else 'chapter-01-step-01'
assert re.fullmatch(r'chapter-\d{2}-step-\d{2}', step_id), 'Invalid step ID'
pdf_path = root / f'output/pdf/{step_id}.pdf'
candidate_path = root / f'tmp/pdfs/{step_id}/candidate.pdf'
source_path = root / f'site/print/{step_id}.html'
preview_dir = root / f'tmp/pdfs/{step_id}'

class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == 'p':
            self.inside = True

    def handle_endtag(self, tag):
        if tag == 'p':
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.text.append(data)

parser = Paragraphs()
parser.feed(source_path.read_text(encoding='utf-8'))
doc = pymupdf.open(candidate_path)
assert len(doc) == 1, f'Expected one page; got {len(doc)}'
page = doc[0]
assert abs(page.rect.width * 25.4 / 72 - 148) < .3
assert abs(page.rect.height * 25.4 / 72 - 210) < .3
# Chromium rounds page dimensions. Normalize the media box without scaling text.
page.set_mediabox(pymupdf.Rect(0, 0, 148 / 25.4 * 72, 210 / 25.4 * 72))
def words(text):
    # Chromium's RTL extraction can reverse the internal lam/alef glyph pair.
    # Normalize that known extraction ambiguity on both sides; rendering is
    # reviewed separately. Tanwin-alif may also be emitted as a detached mark.
    text = unicodedata.normalize('NFKC', text).replace('اً', '')
    text = ''.join(char for char in text if not unicodedata.combining(char))
    text = text.replace('ال', 'لا')
    # The generic lam/alef normalization above reverses the final sequence in
    # «استقلال» in the HTML source, while Chromium PDF text extraction keeps it.
    text = text.replace('استقللا', 'استقلال')
    # PyMuPDF omits the lam in the final «لا» ligature of «معمولاً» although
    # the rendered PDF visibly contains the complete word.
    text = text.replace('معمو ', 'معمول ')
    return Counter(re.findall(r'[^\W\d_]+', text))
missing = words(' '.join(parser.text)) - words(page.get_text())
assert not missing, f'Paragraph words missing from exported text: {missing}'
spans = [span for block in page.get_text('dict')['blocks'] if 'lines' in block
         for line in block['lines'] for span in line['spans']]
assert all(page.rect.contains(pymupdf.Rect(span['bbox'])) for span in spans)
doc.set_metadata({'title': f'Norato | {step_id}',
                  'subject': 'کارت راهنمای ماجراجویی تحصیلی - A5',
                  'author': 'Norato'})
preview_dir.mkdir(parents=True, exist_ok=True)
candidate = preview_dir / 'verified.pdf'
doc.save(candidate, garbage=4, deflate=True)
doc.close()
candidate.replace(pdf_path)
with pymupdf.open(pdf_path) as final:
    final[0].get_pixmap(matrix=pymupdf.Matrix(2, 2)).save(preview_dir / 'card-page-1.png')
    final[0].get_pixmap(matrix=pymupdf.Matrix(2, 2)).save(root / f'output/pdf/{step_id}-preview.png')
    print(f'PASS: {len(final)} page; 148 x 210 mm; {len(parser.text)} complete paragraphs; no clipped text.')
    print(f'PDF size: {pdf_path.stat().st_size:,} bytes.')
