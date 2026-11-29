"""Check the reusable specification package without mutating page outputs."""
from pathlib import Path
import hashlib
import json
import re

root = Path(__file__).resolve().parent.parent
feature = root / 'specs/003-journey-card-template'
errors = []
documents = list(feature.glob('*.md')) + list((feature / 'checklists').glob('*.md'))
for document in documents:
    text = document.read_text(encoding='utf-8-sig')
    for label, target in re.findall(r'\[([^\]]+)\]\(([^)]+)\)', text):
        if '://' not in target and not target.startswith('#'):
            destination = document.parent / target.split('#')[0]
            if not destination.exists():
                errors.append(f'Missing document link: {document.name} -> {target}')

spec = (feature / 'spec.md').read_text(encoding='utf-8')
assert len(set(re.findall(r'\*\*FR-(\d+)\*\*', spec))) == 21
assert len(set(re.findall(r'\*\*SC-(\d+)\*\*', spec))) == 8
for section in ['User Scenarios & Testing', 'Requirements', 'Success Criteria',
                'Assumptions & Dependencies', 'Scope Boundaries']:
    if f'## {section}' not in spec:
        errors.append(f'Missing specification section: {section}')
if '[NEEDS CLARIFICATION' in spec:
    errors.append('Unresolved clarification marker in specification.')

for source in feature.glob('*.json'):
    json.loads(source.read_text(encoding='utf-8-sig'))
manifest = json.loads((feature / 'reference-manifest.json').read_text(encoding='utf-8'))
for entry in manifest['files']:
    snapshot = feature / entry['snapshot']
    if not snapshot.is_file() or hashlib.sha256(snapshot.read_bytes()).hexdigest() != entry['sha256']:
        errors.append(f'Baseline snapshot missing or changed: {entry["snapshot"]}')
index = json.loads((feature / 'delivery-index.json').read_text(encoding='utf-8'))
ids = [entry['id'] for entry in index['pages']]
if len(ids) != len(set(ids)):
    errors.append('Duplicate step identity in delivery index.')
for entry in index['pages']:
    for key in ['web_path', 'pdf_path', 'print_source_path', 'preview_path']:
        if not (root / entry[key].lstrip('/')).is_file():
            errors.append(f'Missing deliverable: {entry[key]}')
    if index['public_base_url'] is None:
        if entry['public_url'] is not None or entry['qr']['status'] != 'pending_public_url':
            errors.append('Public URL/QR state does not match the deferred domain.')
active = json.loads((root / '.specify/feature.json').read_text(encoding='utf-8-sig'))
if active['feature_directory'] != feature.relative_to(root).as_posix():
    errors.append('Spec Kit active feature pointer differs from this package.')
assert not errors, '\n'.join(errors)
print(f'PASS: {len(documents)} documents; 21 functional requirements; 8 success criteria; '
      f'{len(manifest["files"])} verified baseline snapshots; {len(ids)} indexed step.')
print('Public domain and final QR intentionally pending user input.')
