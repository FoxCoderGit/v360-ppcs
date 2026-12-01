"""Verify snapshot hashes and reject private/binary payloads without printing values."""
from pathlib import Path
import hashlib, json, re
root = Path(__file__).resolve().parent.parent
manifest = json.loads((root/'SOURCE_MANIFEST.json').read_text(encoding='utf-8'))
errors = []
for relative, expected in manifest['sha256'].items():
    path = root/relative
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        errors.append('Manifest mismatch: '+relative)
for path in root.rglob('*'):
    relative = path.relative_to(root)
    if any(part in ('.git', '.venv', '__pycache__', 'build', 'dist') or part.endswith('.egg-info') for part in relative.parts):
        continue
    if not path.is_file():
        continue
    if path.suffix.lower() in ('.apk','.apks','.dex','.so','.o','.mp4','.jpg','.png','.bin','.pem','.key'):
        errors.append('Forbidden payload: '+str(relative))
        continue
    text = path.read_text(encoding='utf-8')
    if re.search(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----', text):
        errors.append('Private key: '+str(relative))
if errors:
    raise SystemExit('\n'.join(errors))
print('Public snapshot: hashes and file types OK')
