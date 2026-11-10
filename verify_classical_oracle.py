"""Re-run the separately ported reference algorithm, with optional private ASC DB."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
from robot_comm_lab.classical_bits import content_bits


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--asc-db',type=Path)
    args=parser.parse_args();root=Path(__file__).resolve().parent
    golden=json.loads((root/'tests/oracles/classical_vectors.json').read_text())
    cases=[{k:v for k,v in row.items() if k!='service_bits'} for row in golden]
    if args.asc_db:
        with sqlite3.connect(args.asc_db.resolve().as_uri()+'?mode=ro',uri=True) as c:
            for ident,payload,ext,fd in c.execute('SELECT can_id,data_hex,extended,is_fd FROM frames ORDER BY fid'):
                if ext is None or fd is None or fd:raise ValueError('Oracle corpus must contain known Classical CAN frames')
                cases.append(dict(can_id=ident,data_hex=payload,extended=bool(ext)))
    tmp=root/'tmp/oracle_verification';tmp.mkdir(parents=True,exist_ok=True)
    request=tmp/'requests.json';response=tmp/'results.json'
    request.write_text(json.dumps(cases),encoding='utf-8')
    subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(root/'tests/oracles/run_oracle.ps1'),
        '-Requests',str(request),'-Output',str(response)],check=True,capture_output=True,text=True)
    expected=json.loads(response.read_text(encoding='utf-8-sig'))
    assert len(expected)==len(cases)
    mismatches=sum(content_bits(c['can_id'],bytes.fromhex(c['data_hex']),c['extended'])['service_bits']!=e for c,e in zip(cases,expected))
    assert all(c['service_bits']==e for c,e in zip(golden,expected))
    report=dict(method='Python bitwise vs C# bitmap/table port of can-utils (original C not executed)',
        cases=len(cases),synthetic=len(golden),actual_asc=len(cases)-len(golden),mismatches=mismatches,
        input_sha256=hashlib.sha256(request.read_bytes()).hexdigest(),
        oracle_sha256=hashlib.sha256((root/'tests/oracles/CanUtilsOracle.cs').read_bytes()).hexdigest(),physical_validation=False)
    (root/'reports/V2-frame-oracle.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report));assert mismatches==0


if __name__=='__main__':main()
