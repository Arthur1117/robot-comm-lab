"""Package current source and evidence; exclude private captures and environments."""
import hashlib
import json
from pathlib import Path
import zipfile
from xml.etree import ElementTree as ET

def main():
    root=Path(__file__).resolve().parent
    output=root/'output/release/RobotCommStudio_1.1.0_R1_源码与指南.zip'
    output.parent.mkdir(parents=True,exist_ok=True)
    root_files=['pyproject.toml','uv.lock','README.md','.gitignore','start.cmd','启动软件.cmd','先读我.txt',
        'setup.ps1','build_release.py','build_r1_release.py','build_manual.py','build_r1_manual.py',
        'prepare_company_capture.py','export_evidence.py','benchmark_planning.py']
    selected=[root/x for x in root_files if (root/x).is_file()]
    for folder in ('src','ui','configs','schemas','tests','docs','protocols','output/pdf'):
        selected.extend(p for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='capture_examples.json')
    selected.extend(p for p in (root/'reports').glob('R1*') if p.suffix in ('.xml','.json','.md','.png') and p.name not in ('R1-manifest.json',))
    junit=ET.parse(root/'reports/R1-tests.xml').getroot()
    suites=[junit] if junit.tag=='testsuite' else list(junit)
    tests=sum(int(x.get('tests','0')) for x in suites)
    assert sum(int(x.get('failures','0'))+int(x.get('errors','0')) for x in suites)==0
    files=sorted(set(selected))
    manifest=dict(version='1.1.0',stage='R1_REAL_CAPTURE_OFFLINE',tests=tests,
        test_evidence='reports/R1-tests.xml',full_data_evidence='reports/R1-real-data.json',
        private_data_included=False,physical_hardware_tests='NOT_RUN',
        files={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    manifest_path=root/'reports/R1-manifest.json'
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[manifest_path]:z.write(p,'robot-comm-lab/'+p.relative_to(root).as_posix())
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        assert not any('/data/' in x or '/.venv/' in x or '/tmp/' in x or '/__pycache__/' in x for x in z.namelist())
    report=dict(file=output.name,bytes=output.stat().st_size,sha256=hashlib.sha256(output.read_bytes()).hexdigest(),tests=tests,private_data_included=False)
    output.with_suffix('.sha256.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
