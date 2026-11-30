"""Populate the frozen approved templates from a journey content JSON file."""
from pathlib import Path
import argparse
import html
import json
import re

root = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser()
parser.add_argument('content', type=Path)
parser.add_argument('--print-only', action='store_true', help='Build print source while images are pending')
args = parser.parse_args()
data = json.loads(args.content.read_text(encoding='utf-8'))
step_id = data['id']
assert re.fullmatch(r'chapter-\d{2}-step-\d{2}', step_id)
assert step_id != 'chapter-01-step-01', 'The approved baseline must not be regenerated.'
baseline = root / 'specs/003-journey-card-template/reference/site'
escape = html.escape

def copy_html(value):
    values = value if isinstance(value, list) else [value]
    return '</p><p>'.join(escape(v) for v in values)

def questions_html(activity):
    if not activity.get('questions'):
        return ''
    return '<div class="guidance-questions">' + ''.join(f'<p>{digits(i)}. {escape(q)}</p>' for i,q in enumerate(activity['questions'],1)) + '</div>'

digits = lambda value: str(value).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))
screens = {screen['id']: screen for screen in data['screenshots']}
title = escape(data['title'])
if data.get('title_emphasis'):
    emphasis = escape(data['title_emphasis'])
    assert emphasis in title
    title = title.replace(emphasis, f'<span>{emphasis}</span>', 1)
elif ' یا ' in title:
    first, second = title.split(' یا ', 1)
    title = f'{first} <span>یا {second}</span>'
elif '؛ ' in title:
    first, second = title.split('؛ ', 1)
    title = f'{first}؛ <span>{second}</span>'
chapter_label = escape(data['chapter']['label'])
step_label = escape(data['step']['label'])
counselor = data.get('counselor_use')

def substitute(pattern, replacement, text):
    result, count = re.subn(pattern, lambda match: replacement(match) if callable(replacement) else replacement,
                            text, count=1, flags=re.S)
    assert count == 1, f'Template slot not found: {pattern}'
    return result

def base(text):
    text = text.replace('chapter-01-step-01', step_id)
    text = text.replace('فصل اول', chapter_label).replace('قدم ۱', step_label)
    text = text.replace('فصل ۱', f'فصل {digits(data["chapter"]["number"])}')
    text = substitute(r'<title>.*?</title>', f'<title>{escape(data["title"])} | نوراتو</title>', text)
    return text

def figure(screen, hero=False):
    if data.get('image_mode') == 'placeholder':
        kind = 'hero-preview' if hero else 'screen-card'
        return f'<figure class="{kind} screenshot-placeholder"><div class="image-placeholder" role="img" aria-label="جای تصویر این قدم"><span>جای تصویر این قدم</span></div><figcaption>تصویر این بخش به‌زودی اضافه می‌شود</figcaption></figure>'
    src = screen['local_path'].removeprefix('site/')
    kind = 'hero-preview' if hero else 'screen-card'
    priority = 'fetchpriority="high"' if hero else 'loading="lazy"'
    return (f'<figure class="{kind}"><a href="{escape(src)}" aria-label="بزرگ‌نمایی: {escape(screen["alt"])}">'
            f'<img src="{escape(src)}" width="{screen["width"]}" height="{screen["height"]}" '
            f'alt="{escape(screen["alt"])}" {priority}></a><figcaption>{escape(screen["caption"])}'
            '<span>برای بزرگ‌نمایی تصویر، لمس کنید</span></figcaption></figure>')

if not args.print_only:
    web = base((baseline / 'chapter-01-step-01.html').read_text(encoding='utf-8-sig'))
    web = substitute(r'<h1 id="page-title">.*?</h1>', f'<h1 id="page-title">{title}</h1>', web)
    web = substitute(r'(<p class="intro-note">).*?(</p>)',
                     lambda m: m[1] + escape(data['intro']) + m[2], web)
    web = substitute(r'<figure class="hero-preview">.*?</figure>', figure(screens[data['hero_screenshot_id']], True), web)
    activities = []
    for number, activity in enumerate(data['activities'], 1):
        takeaway = (f'<div class="step-takeaway"><span aria-hidden="true">↗</span>{escape(activity["takeaway"])}</div>'
                    if activity.get('takeaway') else '')
        activities.append(f'<li><div class="step-copy"><span class="step-number" aria-hidden="true">{digits(number)}</span>'
                          f'<span class="web-kicker">فعالیت {digits(number)}</span><h3>{escape(activity["title"])}</h3>'
                      f'<p>{copy_html(activity["body"])}</p>{questions_html(activity)}{takeaway}</div>'
                      f'{figure(screens[activity["screenshot_id"]]) if activity.get("screenshot_id") else ""}</li>')
        if not activity.get('screenshot_id'):
            activities[-1] = activities[-1].replace('<li>', '<li class="activity-text-only">', 1)
    web = substitute(r'<ol class="steps">.*?</ol>', '<ol class="steps">' + ''.join(activities) + '</ol>', web)
    count_label = {1: 'یک', 2: 'دو', 3: 'سه', 4: 'چهار'}.get(len(activities), digits(len(activities)))
    web = web.replace('دو تجربه برای برداشتن اولین قدم در ماجراجویی تحصیلی.',
                      f'{count_label} فعالیت برای {step_label} ماجراجویی تحصیلی.')
    for class_name, key in [('purpose', 'purpose'), ('result', 'output'), ('achievement', 'achievement'), ('counselor', None)]:
        if key is None and not counselor:
            web = substitute(r'<aside class="counselor".*?</aside>', '', web)
            web = substitute(r'<a href="#counselor-title".*?</a>', '', web)
            web = web.replace('</head>', '<style>.section-nav{grid-template-columns:repeat(3,minmax(0,1fr))}</style>\n</head>')
            continue
        value = counselor if key is None else data[key]
        web = substitute(rf'(<(?:section|aside) class="{class_name}".*?<p>).*?(</p>)',
                         lambda m, value=value: m[1] + copy_html(value) + m[2], web)
    web = web.replace('بخش‌های راهنمای قدم اول', f'بخش‌های راهنمای {step_label}')
    web = re.sub(r'(\.pdf)\?v=\d+', rf'\1?v={data["pdf_revision"]}', web)
    if any(not activity.get('screenshot_id') for activity in data['activities']):
        web = web.replace('</head>', '<style>.steps>li.activity-text-only{grid-template-columns:1fr}.steps>li.activity-text-only .step-copy{grid-column:auto;grid-row:auto}</style>\n</head>')

printed = base((baseline / 'print/chapter-01-step-01.html').read_text(encoding='utf-8-sig'))
if data.get('print_stylesheet'):
    printed = printed.replace('</head>', f'<link rel="stylesheet" href="{escape(data["print_stylesheet"])}">\n</head>')
printed = substitute(r'<h1 id="title">.*?</h1>', f'<h1 id="title">{title}</h1>', printed)
items = ''.join(f'<li><span class="number" aria-hidden="true">{digits(n)}</span><div>'
                f'<h3>{escape(a["title"])}</h3><p>{copy_html(a["body"])}</p>{questions_html(a)}</div></li>'
                for n, a in enumerate(data['activities'], 1))
printed = substitute(r'<ol>.*?</ol>', f'<ol>{items}</ol>', printed)
for class_name, key in [('purpose', 'purpose'), ('output', 'output'), ('achievement', 'achievement'), ('counselor', None)]:
    if key is None and not counselor:
        printed = substitute(r'<aside class="counselor".*?</aside>', '', printed)
        continue
    value = counselor if key is None else data[key]
    printed = substitute(rf'(<(?:section|div|aside) class="{class_name}".*?<p>).*?(</p>)',
                         lambda m, value=value: m[1] + copy_html(value) + m[2], printed)
if data.get('image_mode') == 'placeholder' and not args.print_only:
    web = web.replace('</head>', '<link rel="stylesheet" href="journey-placeholders.css">\n</head>')
extra_css = '<style>.guidance-questions{margin-top:1mm;padding-inline-start:2mm;border-inline-start:2px solid #e7c54b}.guidance-questions p{margin-top:.5mm}p+p{margin-top:1.2mm}</style>'
printed = printed.replace('</head>',extra_css+'\n</head>')
outputs = [('print_source' , printed)] if args.print_only else [('web', web), ('print_source', printed)]
for key, text in outputs:
    destination = root / data['paths'][key]
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding='utf-8')
    print(destination.relative_to(root))
