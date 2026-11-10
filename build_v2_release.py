"""Package current V2 source and aggregate evidence, excluding private raw data."""
import hashlib
import json
from pathlib import Path
import zipfile
from xml.etree import ElementTree as ET


def main():
    root=Path(__file__).resolve().parent
    junit=ET.parse(root/'reports/V2-tests.xml').getroot()
    suites=[junit] if junit.tag=='testsuite' else list(junit)
    assert sum(int(x.get('failures',0))+int(x.get('errors',0)) for x in suites)==0
    tests=sum(int(x.get('tests',0)) for x in suites);skipped=sum(int(x.get('skipped',0)) for x in suites)
    real=json.loads((root/'reports/V2-real-data.json').read_text(encoding='utf-8'))
    oracle=json.loads((root/'reports/V2-frame-oracle.json').read_text())
    assert oracle['mismatches']==0 and real['independent_references']==0
    rows=['# V2 实录约束仿真交付记录','','版本1.2.0；2026-11-10。',
        f'自动测试：{tests}项，失败0，跳过{skipped}。逐帧数字算法交叉核对{oracle["cases"]:,}组，差异0。',
        '参考为can-utils位图/查表算法的C#移植，原C未在本机编译执行。',
        f'实际记录：{sum(g["records"] for g in real["groups"]):,}条；5个时间域/通道组。',
        '独立硬件参照0；实物发送0；硬件测试NOT_RUN。',
        '','## 预先固定的复测','',
        '每组按50%/60%/70%时间划分，各用1/17/20261110种子；检验上限10秒。指标为各ID帧数绝对误差之和，经验模型与周期中位数基线比较。窗口可能重叠，不能当作独立试验或未来保证。','',
        '| 对象 | 记录数 | 改善 | 持平 | 退化 |','|---|---:|---:|---:|---:|']
    for g in real['groups']:
        r=g['repeated_checks'];label='采样CSV' if g['domain'].startswith('gateway:') else 'ASC '+g['domain'][4:12]
        rows.append(f'| {label} / {g["channel"]} | {g["records"]:,} | {r["improved"]} | {r["tied"]} | {r["degraded"]} |')
    rows+=['','## 本阶段可以使用的能力','',
        '- 正常经典帧的实际内容长度、结构上下界；保留格式/速率假设与采样范围。',
        '- 仅用建模段拟合周期/经验间隔；留出段逐ID计数、间隔和分箱误差检验。',
        '- 单个聚合队列的非抢占离散事件场景，保留溢出和末端积压；不是实测延迟。',
        '- 独立测量模板、窗口与口径检查、百分点差和声明不确定度对照；不会自动缩放模型。',
        '','## 未完成的物理验证','',
        '没有独立同窗口总线需求测量、同步事务链路时间、真实节点队列观测或独立电机物理参照。',
        '没有整机动力学参数辨识；画面是实录反馈和通信示意。本轮不声称已完成原始的实物精度目标。',
        '下一轮测量要求与具体软件操作见docs/V2_实录约束仿真与验证.md及新版PDF。',
        '','## 复现与证据','',
        'V2-tests.xml、V2-frame-oracle.json、V2-real-data.json、V2-ui-validation.png。',
        '运行validate_v2_captures.py检查本地数据，verify_classical_oracle.py复测参考算法，build_release.py打包。',
        '源码包不含公司原始采集、索引和环境，包含统计证据；本机data目录继续保留。']
    (root/'reports/V2.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')
    root_files=['pyproject.toml','uv.lock','README.md','.gitignore','start.cmd','启动软件.cmd','先读我.txt','setup.ps1',
        'build_release.py','build_v2_release.py','build_v2_manual.py','build_r1_release.py','build_r1_manual.py','build_manual.py',
        'prepare_company_capture.py','export_evidence.py','benchmark_planning.py','validate_v2_captures.py','verify_classical_oracle.py']
    files=[root/x for x in root_files if (root/x).is_file()]
    for folder in ('src','ui','configs','schemas','tests','docs','protocols','output/pdf'):
        files.extend(p for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='capture_examples.json')
    files.extend(p for p in (root/'reports').glob('V2*') if p.suffix in ('.xml','.json','.md','.png') and p.name!='V2-manifest.json')
    files=sorted(set(files))
    manifest=dict(version='1.2.0',stage='V2_RECORD_CONSTRAINED_SIMULATION',tests=tests,skipped=skipped,
        physical_hardware_tests='NOT_RUN',private_raw_captures_included=False,aggregate_evidence_included=True,
        files={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    mf=root/'reports/V2-manifest.json';mf.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    output=root/'output/release/RobotCommStudio_1.2.0_V2_源码与操作书.zip'
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[mf]:z.write(p,'robot-comm-lab/'+p.relative_to(root).as_posix())
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        assert not any('/data/' in x or '/.venv/' in x or '/tmp/' in x or '/__pycache__/' in x for x in z.namelist())
    result=dict(file=output.name,bytes=output.stat().st_size,sha256=hashlib.sha256(output.read_bytes()).hexdigest(),tests=tests,skipped=skipped)
    output.with_suffix('.sha256.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
