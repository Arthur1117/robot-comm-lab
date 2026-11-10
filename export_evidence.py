"""Export installed dependency metadata and hashes; never access devices."""

import hashlib
from importlib import metadata
import json
from pathlib import Path
import platform

from robot_comm_lab import __version__
from robot_comm_lab.config import error_report, load_config, validation_report
from pydantic import ValidationError
from robot_comm_lab.planning import plan, markdown_report
from robot_comm_lab.workbench import Workspace, workspace_report

root = Path(__file__).resolve().parent
dependencies = []
for dist in sorted(metadata.distributions(), key=lambda d: d.metadata['Name'].lower()):
    license_files = [str(f) for f in (dist.files or [])
                     if 'license' in str(f).lower() or 'notice' in str(f).lower()]
    dependencies.append({'name': dist.metadata['Name'], 'version': dist.version,
                         'license_expression': dist.metadata.get('License-Expression'),
                         'license': dist.metadata.get('License'),
                         'license_classifiers': [c for c in dist.metadata.get_all('Classifier', []) if c.startswith('License')],
                         'license_files': license_files})
(root / 'reports/dependencies.json').write_text(json.dumps(dependencies, ensure_ascii=False, indent=2), encoding='utf-8')
for file in sorted((root / 'configs').rglob('*.yaml')):
    try:
        result = validation_report(load_config(file))
    except ValidationError as exc:
        result = error_report(exc)
    (root / f'reports/{file.stem}.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    if result['status'] == 'VALID_CONFIG':
        capacity = plan(load_config(file))
        (root / f'reports/{file.stem}-plan.json').write_text(json.dumps(capacity, ensure_ascii=False, indent=2), encoding='utf-8')
        (root / f'reports/{file.stem}-plan.md').write_text(markdown_report(capacity), encoding='utf-8')
for file in sorted((root/'configs').rglob('*.workspace.json')):
    ws=Workspace.model_validate_json(file.read_text(encoding='utf-8'))
    result=workspace_report(ws)
    (root/f'reports/{file.stem}-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
files = [root / p for p in ('pyproject.toml', 'uv.lock', 'README.md', 'start.cmd', 'setup.ps1', 'export_evidence.py', 'benchmark_planning.py','build_manual.py','build_release.py')]
for folder in ('src', 'ui', 'configs', 'schemas', 'tests', 'docs','protocols','output/pdf'):
    files.extend(p for p in (root / folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
files.extend(p for p in (root / 'reports').iterdir() if p.suffix in ('.md', '.json', '.xml', '.png') and p.name != 'manifest.json')
manifest = {'version': __version__, 'python': platform.python_version(), 'platform': platform.platform(),
            'test_evidence': 'V1-tests.xml', 'stage': 'OFFLINE_V1',
            'files': {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}}
(root / 'reports/manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
print('Wrote dependency metadata, example reports and SHA-256 manifest.')
