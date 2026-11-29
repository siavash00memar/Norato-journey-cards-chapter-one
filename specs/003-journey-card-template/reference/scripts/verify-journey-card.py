"""Verify the A5 export, retain exact physical dimensions, and render a preview."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
import pymupdf

root = Path(__file__).resolve().parent.parent
pdf_path = root / 'output/pdf/chapter-01-step-01.pdf'
source_path = root / 'site/print/chapter-01-step-01.html'
preview_dir = root / 'tmp/pdfs'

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
doc = pymupdf.open(pdf_path)
assert len(doc) == 1, f'Expected one page; got {len(doc)}'
page = doc[0]
assert abs(page.rect.width * 25.4 / 72 - 148) < .3
assert abs(page.rect.height * 25.4 / 72 - 210) < .3
# Chromium rounds page dimensions. Normalize the media box without scaling text.
page.set_mediabox(pymupdf.Rect(0, 0, 148 / 25.4 * 72, 210 / 25.4 * 72))
words = lambda text: Counter(re.findall(r'[^\W\d_]+', text))
missing = words(' '.join(parser.text)) - words(page.get_text())
assert not missing, f'Paragraph words missing from exported text: {missing}'
spans = [span for block in page.get_text('dict')['blocks'] if 'lines' in block
         for line in block['lines'] for span in line['spans']]
assert all(page.rect.contains(pymupdf.Rect(span['bbox'])) for span in spans)
doc.set_metadata({'title': 'نوراتو | فصل اول، قدم ۱ - آغاز ماجراجویی',
                  'subject': 'کارت راهنمای ماجراجویی تحصیلی - A5',
                  'author': 'Norato'})
preview_dir.mkdir(parents=True, exist_ok=True)
candidate = preview_dir / 'chapter-01-step-01-verified.pdf'
doc.save(candidate, garbage=4, deflate=True)
doc.close()
candidate.replace(pdf_path)
with pymupdf.open(pdf_path) as final:
    final[0].get_pixmap(matrix=pymupdf.Matrix(2, 2)).save(preview_dir / 'card-page-1.png')
    print(f'PASS: {len(final)} page; 148 x 210 mm; {len(parser.text)} complete paragraphs; no clipped text.')
    print(f'PDF size: {pdf_path.stat().st_size:,} bytes.')
