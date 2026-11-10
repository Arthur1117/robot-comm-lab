"""Streaming file import into a local SQLite index. Never opens a CAN bus."""
from contextlib import closing
import csv
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sqlite3
import uuid
import zlib

from . import telemetry

IMPORT_REVISION = 'capture-r1-2'
MAX_FILE_BYTES = 250 * 1024 * 1024
MAX_RECORDS = 1_000_000
SCHEMA = '''
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE sources(sid TEXT PRIMARY KEY, name TEXT, path TEXT, sha256 TEXT, bytes INTEGER, kind TEXT, metadata TEXT);
CREATE TABLE frames(fid INTEGER PRIMARY KEY, event_key TEXT UNIQUE, source_id TEXT, source_line INTEGER,
 domain TEXT, channel TEXT, t_ns INTEGER, can_id INTEGER, direction TEXT, dlc INTEGER, data_hex TEXT,
 extended INTEGER, is_fd INTEGER, sampling_hz REAL, gateway_seq INTEGER, wall_ns INTEGER,
 received_ns INTEGER, decoded TEXT, supplied TEXT, decode_status TEXT, issues TEXT);
CREATE TABLE origins(fid INTEGER, source_id TEXT, line INTEGER, raw TEXT, UNIQUE(fid,source_id,line));
CREATE TABLE diagnostics(source_id TEXT,line INTEGER,kind TEXT,text TEXT);
CREATE INDEX timeline ON frames(domain,channel,t_ns,fid);
CREATE INDEX signals ON frames(domain,channel,can_id,t_ns,fid);
CREATE INDEX origin_frame ON origins(fid);
'''

def js(value):
    return json.dumps(value, ensure_ascii=False, separators=(',',':'), allow_nan=False)

def strict_json(text):
    def reject(x): raise ValueError(f'JSON中不允许{x}')
    return json.loads(text, parse_constant=reject)

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def positive_integer(value, label, zero=True):
    if isinstance(value,bool) or not re.fullmatch(r'\d+',str(value)):
        raise ValueError(f'{label}必须为非负整数')
    n=int(value)
    if n > 2**63-1 or (not zero and n==0): raise ValueError(f'{label}超出范围')
    return n

def wall_ns(value):
    if value in ('',None): return None
    d=datetime.fromisoformat(value.replace('Z','+00:00'))
    if d.tzinfo is None: raise ValueError('日历时间必须注明时区')
    delta=d.astimezone(timezone.utc)-datetime(1970,1,1,tzinfo=timezone.utc)
    return (delta.days*86400+delta.seconds)*1_000_000_000+delta.microseconds*1000

def _decoded(ident,data,supplied=None):
    decoded,status=telemetry.decode(ident,data)
    issues=[]
    for k,v in decoded.items():
        if supplied is not None and k in supplied and not telemetry.equivalent(v,supplied[k]):
            issues.append('decoded:'+k)
    return decoded,status,issues

def _csv_rows(path,sid,metadata,diagnostic):
    required={'robot_id','can_id','gateway_boot_id','gateway_seq','dlc','data_hex','payload_json'}
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames is None or len(set(reader.fieldnames))!=len(reader.fieldnames) or not required<=set(reader.fieldnames):
            raise ValueError('CSV不是受支持的MD3568遥测导出，或表头重复/缺失')
        metadata['columns']=reader.fieldnames
        for record,row in enumerate(reader,2):
            line=reader.line_num
            try:
                if None in row or any(v is None for v in row.values()): raise ValueError('列数与表头不符')
                p=strict_json(row['payload_json']); supplied={k:v for k,v in row.items() if k not in ('payload_json','decoded_json')}
                if not isinstance(p,dict): raise ValueError('payload_json必须为对象')
                ident=int(row['can_id'],16)
                if not 0<=ident<=0x1FFFFFFF: raise ValueError('CAN ID超出范围')
                data=bytes.fromhex(row['data_hex'])
                dlc=positive_integer(row['dlc'],'dlc')
                if len(data)!=dlc or dlc>64: raise ValueError('DLC与数据长度不一致')
                seq=positive_integer(row['gateway_seq'],'gateway_seq')
                t=positive_integer(p['gateway_monotonic_ns'],'gateway_monotonic_ns')
                if not row['robot_id'] or not row['gateway_boot_id']: raise ValueError('机器人或启动会话为空')
                domain='gateway:'+js([row['robot_id'],row['gateway_boot_id']])
                channel=str(p.get('can_interface') or 'UNKNOWN_INTERFACE')
                sampling=p.get('sampling_max_hz_per_id')
                if sampling is not None:
                    if isinstance(sampling,bool): raise ValueError('采样上限必须为正数')
                    sampling=float(sampling)
                    if not math.isfinite(sampling) or sampling<=0: raise ValueError('采样上限必须为有限正数')
                decoded,status,issues=_decoded(ident,data,supplied)
                for k in ('robot_id','source','can_id','gateway_boot_id','gateway_seq','dlc','data_hex'):
                    if k in p and k in row and not telemetry.equivalent(p[k],row[k]): issues.append('payload:'+k)
                old=strict_json(row['decoded_json']) if row.get('decoded_json') else {}
                if not isinstance(old,dict): raise ValueError('decoded_json必须为对象')
                for k,v in old.items():
                    if k in supplied and not telemetry.equivalent(v,supplied[k]): issues.append('provided:'+k)
                raw=js(row)
                yield dict(event_key=domain+':'+str(seq),source_id=sid,source_line=line,domain=domain,
                    channel=channel,t_ns=t,can_id=ident,direction='recorded_device' if row.get('source')=='device' else 'unknown',
                    dlc=dlc,data_hex=data.hex().upper(),extended=None,is_fd=None,sampling_hz=sampling,
                    gateway_seq=seq,wall_ns=wall_ns(p.get('gateway_received_at')),received_ns=wall_ns(row.get('received_at')),
                    decoded=js(decoded),supplied=js({k:v for k,v in supplied.items() if v!='' and k in decoded}),decode_status=status,issues=js(issues)),raw
            except (ValueError,KeyError,TypeError,OverflowError) as exc:
                raise ValueError(f'{path.name} 第{line}行：{exc}') from exc

_ASC = re.compile(r'(?P<t>\d+\.\d+)\s+(?P<ch>\d+)\s+(?P<ident>[\da-fA-F]+[xX]?)\s+(?P<direction>Rx|Tx)\s+d\s+(?P<dlc>[\da-fA-F]+)(?:\s+(?P<data>.*))?')

def _asc_rows(path,sid,metadata,diagnostic):
    # Reuse public ASCReader per validated record. Supplying a minimal header in
    # memory avoids its scan consuming the first frame in simplified exports.
    from can import ASCReader
    base=16; block=0; frames_in_block=0; clock_grid=0; first=None
    metadata.update(headers=[],supported_format='classic ASC data frames; other events reported separately')
    with path.open(encoding='utf-8-sig') as f:
        for line_no,line in enumerate(f,1):
            text=line.strip()
            if not text: continue
            if text.lower().startswith('base '):
                if 'timestamps relative' in text.lower(): raise ValueError(f'{path.name} 第{line_no}行：增量时间ASC尚不支持')
                if re.search(r'\bhex\b',text,re.I): base=16
                elif re.search(r'\bdec\b',text,re.I): base=10
                else: raise ValueError(f'{path.name} 第{line_no}行：未知数制')
                metadata['headers'].append(text); continue
            if text.lower().startswith('begin triggerblock'):
                if frames_in_block: block+=1; frames_in_block=0; first=None
                metadata['headers'].append(text); continue
            if text.startswith(('date ','//')) or text.lower() in ('end triggerblock','internal events logged','no internal events logged'):
                if len(metadata['headers'])<100: metadata['headers'].append(text)
                continue
            m=_ASC.fullmatch(text)
            if not m:
                diagnostic(sid,line_no,'UNSUPPORTED_ASC_EVENT',text[:400]); continue
            try:
                values=m.groupdict(); dlc=int(values['dlc'],base); data=bytes(int(x,base) for x in (values['data'] or '').split())
                if not 0<=dlc<=8 or len(data)!=dlc: raise ValueError('经典帧DLC与数据字节数不符')
                t_decimal=Decimal(values['t'])*1_000_000_000
                if t_decimal!=t_decimal.to_integral() or t_decimal>2**63-1: raise ValueError('时间戳超出整数纳秒范围')
                t=int(t_decimal)
                header=f"base {'hex' if base==16 else 'dec'} timestamps absolute\nno internal events logged\n"
                with ASCReader(io.StringIO(header+text+'\n')) as reader:
                    msg=next(iter(reader))
                if int(values['ch'])<1 or not 0<=msg.arbitration_id<=(0x1FFFFFFF if msg.is_extended_id else 0x7FF):
                    raise ValueError('通道或CAN ID超出范围')
                if msg.is_fd or msg.is_remote_frame or msg.is_error_frame: raise ValueError('当前ASC路径仅支持经典数据帧')
                if first is None:first=t
                clock_grid=math.gcd(clock_grid,t-first)
                # A known ID alone does not prove the MD3568 protocol on an ASC bus.
                # ASC never enables the dataset decoder implicitly.
                decoded,status={},'RAW_ASC'
                frames_in_block+=1
                yield dict(event_key=None,source_id=sid,source_line=line_no,domain=f'asc:{sid}:block{block}',
                    channel='ASC:'+str(int(values['ch'])),t_ns=t,can_id=msg.arbitration_id,direction=values['direction'],
                    dlc=dlc,data_hex=data.hex().upper(),extended=int(msg.is_extended_id),is_fd=0,sampling_hz=None,
                    gateway_seq=None,wall_ns=None,received_ns=None,decoded=js(decoded),supplied='{}',decode_status=status,issues='[]'),text
            except (ValueError,StopIteration,TypeError) as exc:
                raise ValueError(f'{path.name} 第{line_no}行：{exc}') from exc
    metadata['observed_timestamp_grid_ns']=clock_grid

def read_connection(path):
    conn=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
    conn.row_factory=sqlite3.Row
    return conn

def build_capture(paths, directory, display_names=None):
    """Create/reuse a content-addressed index; fail atomically on conflicts."""
    directory=Path(directory); directory.mkdir(parents=True,exist_ok=True)
    sources={}; aliases=[]
    for index,item in enumerate(paths):
        path=Path(item).resolve()
        if not path.is_file() or path.suffix.lower() not in ('.csv','.asc'): raise ValueError('仅接受存在的ASC或MD3568 CSV文件')
        size=path.stat().st_size
        if size>MAX_FILE_BYTES: raise ValueError('单文件上限250MiB')
        sha=digest(path); name=display_names[index] if display_names else path.name
        if sha in sources:aliases.append(dict(sha256=sha,name=name)); continue
        sources[sha]=dict(path=path,name=name,size=size,sha=sha)
    if not sources: raise ValueError('请选择至少一个采集文件')
    if sum(x['size'] for x in sources.values())>500*1024*1024: raise ValueError('本次导入总量上限500MiB')
    key=hashlib.sha256((IMPORT_REVISION+telemetry.profile_hash()+''.join(sorted(sources))).encode()).hexdigest()[:24]
    target=directory/(key+'.sqlite')
    if target.exists():
        with closing(read_connection(target)) as c:
            if strict_json(c.execute("SELECT value FROM meta WHERE key='revision'").fetchone()[0])!=IMPORT_REVISION: raise ValueError('索引版本不兼容')
        return target
    temp=directory/('.'+key+'.'+uuid.uuid4().hex+'.tmp')
    conn=sqlite3.connect(temp)
    columns=['event_key','source_id','source_line','domain','channel','t_ns','can_id','direction','dlc','data_hex','extended','is_fd','sampling_hz','gateway_seq','wall_ns','received_ns','decoded','supplied','decode_status','issues']
    insert='INSERT OR IGNORE INTO frames('+','.join(columns)+') VALUES('+','.join('?' for _ in columns)+')'
    count=0; duplicates=0
    try:
        conn.executescript(SCHEMA)
        conn.execute('PRAGMA cache_size=-16000')
        def diagnostic(sid,line,kind,text):
            conn.execute('INSERT INTO diagnostics VALUES(?,?,?,?)',(sid,line,kind,text))
        for sha,source in sorted(sources.items()):
            path=source['path']; metadata={}; sid=sha[:24]
            conn.execute('INSERT INTO sources VALUES(?,?,?,?,?,?,?)',(sid,source['name'],str(path),sha,source['size'],path.suffix.lower()[1:],'{}'))
            rows=_csv_rows(path,sid,metadata,diagnostic) if path.suffix.lower()=='.csv' else _asc_rows(path,sid,metadata,diagnostic)
            file_records=0
            for frame,raw in rows:
                cursor=conn.execute(insert,[frame[k] for k in columns])
                if cursor.rowcount:
                    fid=cursor.lastrowid;count+=1
                else:
                    old=conn.execute('SELECT * FROM frames WHERE event_key=?',(frame['event_key'],)).fetchone()
                    old=dict(zip(['fid']+columns,old))
                    # Receipt wall time/DB primary key may differ between exports;
                    # physical event identity and independent decode checks may not.
                    fields=['domain','channel','t_ns','can_id','dlc','data_hex','sampling_hz','wall_ns','decoded','issues']
                    if any(old[k]!=frame[k] for k in fields): raise ValueError(f'{source["name"]} 第{frame["source_line"]}行：同一网关序号内容冲突')
                    fid=old['fid'];duplicates+=1
                conn.execute('INSERT OR IGNORE INTO origins VALUES(?,?,?,?)',(fid,sid,frame['source_line'],zlib.compress(raw.encode('utf-8'),level=3)))
                file_records+=1
                if count>MAX_RECORDS: raise ValueError('记录上限100万条，请分会话导入')
                if file_records%2000==0:conn.commit()
            if not file_records: raise ValueError(f'{source["name"]}没有可导入的受支持记录')
            metadata['parsed_records']=file_records
            conn.execute('UPDATE sources SET metadata=? WHERE sid=?',(js(metadata),sid))
            if digest(path)!=sha: raise ValueError('分析期间源文件发生改变，请重新导入')
        for k,v in dict(revision=IMPORT_REVISION,dataset_id=key,profile=telemetry.PROFILE,
                profile_hash=telemetry.profile_hash(),record_count=count,duplicate_records=duplicates,duplicate_sources=aliases,
                physical_tx_count=0,mode='FILE_ONLY').items():
            conn.execute('INSERT INTO meta VALUES(?,?)',(k,js(v)))
        conn.commit();conn.close();temp.replace(target)
        return target
    except BaseException:
        conn.close()
        temp.unlink(missing_ok=True)
        raise
