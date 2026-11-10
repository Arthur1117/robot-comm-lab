"""Queries, sampling-aware statistics, playback and structural demand budgets."""
from bisect import bisect_left
from collections import Counter, defaultdict
from contextlib import closing
import json
import math
from pathlib import Path
import statistics
import zlib

from .capture import read_connection, js, IMPORT_REVISION
from .planning import ClassicalFrame, frame_timing
from .telemetry import SIGNALS, MEANINGS

def stats(values):
    x=sorted(values)
    if not x:return None
    def q(p):
        pos=(len(x)-1)*p; index=int(pos)
        return x[index]+(x[min(index+1,len(x)-1)]-x[index])*(pos-index)
    return dict(count=len(x),min=x[0],median=q(.5),p95=q(.95),p99=q(.99),max=x[-1],mean=statistics.fmean(x))

def metadata(path):
    with closing(read_connection(path)) as c:
        meta={r['key']:json.loads(r['value']) for r in c.execute('SELECT * FROM meta')}
        if meta.get('revision')!=IMPORT_REVISION: raise ValueError('会话索引版本不兼容，请重新导入')
        sources=[dict(r) for r in c.execute('SELECT * FROM sources ORDER BY sha256')]
        for r in sources:r['metadata']=json.loads(r['metadata'])
        groups=[dict(r) for r in c.execute('SELECT domain,channel,COUNT(*) records,MIN(t_ns) first_ns,MAX(t_ns) last_ns FROM frames GROUP BY domain,channel ORDER BY domain,channel')]
    return dict(meta=meta,sources=sources,groups=groups)

def summarize(path):
    result=metadata(path); streams=[];clock_events=[];wall_diffs=[];invalid=Counter();issues=Counter()
    with closing(read_connection(path)) as c:
        result['unsupported_events']=c.execute('SELECT COUNT(*) FROM diagnostics').fetchone()[0]
        result['diagnostic_examples']=[dict(r) for r in c.execute('SELECT * FROM diagnostics LIMIT 20')]
        for g in result['groups']:
            for row in c.execute('SELECT DISTINCT can_id FROM frames WHERE domain=? AND channel=? ORDER BY can_id',(g['domain'],g['channel'])):
                ident=row[0]; times=[];sampling=Counter(); seqs=[];seq_deltas=[];mcu_prev=None; dlcs=Counter();statuses=Counter(); raw_directions=Counter()
                for f in c.execute('SELECT t_ns,sampling_hz,gateway_seq,decoded,issues,dlc,decode_status,direction FROM frames WHERE domain=? AND channel=? AND can_id=? ORDER BY t_ns,fid',(g['domain'],g['channel'],ident)):
                    times.append(f['t_ns']);sampling[str(f['sampling_hz'])]+=1;dlcs[f['dlc']]+=1;statuses[f['decode_status']]+=1;raw_directions[f['direction']]+=1
                    if f['gateway_seq'] is not None:seqs.append(f['gateway_seq'])
                    d=json.loads(f['decoded']); issues.update(json.loads(f['issues']))
                    for k,v in d.items():
                        if k.endswith('_valid') and v is False:invalid[k]+=1
                    if 'mcu_seq' in d:
                        if mcu_prev is not None:seq_deltas.append((d['mcu_seq']-mcu_prev)%256)
                        mcu_prev=d['mcu_seq']
                periods=[(b-a)/1e6 for a,b in zip(times,times[1:])]
                streams.append(dict(domain=g['domain'],channel=g['channel'],can_id=ident,can_id_hex=f'0x{ident:X}',
                    meaning=MEANINGS.get(ident,'未绑定协议'),records=len(times),observed_hz=len(times)/((g['last_ns']-g['first_ns'])/1e9) if g['last_ns']>g['first_ns'] else None,
                    interval_ms=stats(periods),sampling_hz=dict(sampling),dlc=dict(dlcs),decode_status=dict(statuses),
                    directions=dict(raw_directions),sequence_deltas_mod256=dict(Counter(seq_deltas).most_common(10)),
                    gaps_over_1s=sum(t>1000 for t in periods),observed_only=True))
        domain_reports=[]
        for domain, in c.execute('SELECT DISTINCT domain FROM frames ORDER BY domain'):
            prev=None; seqs=[]; fmin=fmax=None
            for f in c.execute('SELECT fid,t_ns,wall_ns,received_ns,gateway_seq,source_id,source_line FROM frames WHERE domain=? ORDER BY t_ns,fid',(domain,)):
                if fmin is None:fmin=f['t_ns']
                fmax=f['t_ns']
                if f['gateway_seq'] is not None:seqs.append(f['gateway_seq'])
                if f['wall_ns'] is not None:
                    if prev is not None:
                        delta=(f['wall_ns']-prev['wall_ns'])-(f['t_ns']-prev['t_ns'])
                        if abs(delta)>100_000_000:
                            clock_events.append(dict(domain=domain,before_seq=prev['gateway_seq'],after_seq=f['gateway_seq'],
                                offset_change_s=delta/1e9,source_id=f['source_id'],line=f['source_line']))
                    prev=dict(f)
                    if f['received_ns'] is not None:wall_diffs.append((f['received_ns']-f['wall_ns'])/1e6)
            ordered=sorted(set(seqs))
            domain_reports.append(dict(domain=domain,first_ns=fmin,last_ns=fmax,span_s=(fmax-fmin)/1e9,
                gateway_seq_min=min(seqs) if seqs else None,gateway_seq_max=max(seqs) if seqs else None,
                gateway_seq_duplicate_records=len(seqs)-len(ordered),
                gateway_seq_integer_gaps=sum(max(0,b-a-1) for a,b in zip(ordered,ordered[1:])) if seqs else None,
                completeness_scope='recorded_gateway_sequence_only' if seqs else 'file_records_only'))
    result.update(status='FILE_ANALYSIS_ONLY',streams=streams,domains=domain_reports,invalid_flags=dict(invalid),
        comparison_mismatches=dict(issues),wall_clock_events=clock_events,
        wall_clock_difference_ms=stats(wall_diffs),negative_wall_differences=sum(x<0 for x in wall_diffs),
        one_way_latency=None,physical_tx_count=0,
        limitations=['记录序号连续不证明采样前总线无丢帧','日历时间差不是单向通信时延','协议为数据集候选，未审核厂商固件','不同域不自动对齐；采样记录不代表全量流量'])
    return result

def demand_budget(path, domain, channel, bitrate=None, bitrate_basis='assumed', assume_standard_classic=False):
    if bitrate is not None and (isinstance(bitrate,bool) or not isinstance(bitrate,int) or bitrate<=0):raise ValueError('速率必须为正整数或未知')
    if bitrate_basis not in ('assumed','confirmed'):raise ValueError('速率来源必须为assumed或confirmed')
    with closing(read_connection(path)) as c:
        bounds=c.execute('SELECT MIN(t_ns),MAX(t_ns),COUNT(*) FROM frames WHERE domain=? AND channel=?',(domain,channel)).fetchone()
        if not bounds[2]:raise ValueError('未找到该会话/通道')
        rows=c.execute('SELECT dlc,extended,is_fd,COUNT(*) n FROM frames WHERE domain=? AND channel=? GROUP BY dlc,extended,is_fd',(domain,channel)).fetchall()
        sampled=c.execute('SELECT COUNT(*) FROM frames WHERE domain=? AND channel=? AND sampling_hz IS NOT NULL',(domain,channel)).fetchone()[0]>0
        diagnostic_count=c.execute('SELECT COUNT(*) FROM diagnostics WHERE source_id IN (SELECT DISTINCT source_id FROM frames WHERE domain=? AND channel=?)',(domain,channel)).fetchone()[0]
    low=upper=unknown=0
    for row in rows:
        dlc,ext,fd,n=row
        if (ext is None or fd is None) and not assume_standard_classic: unknown+=n;continue
        if fd or dlc>8:unknown+=n;continue
        timing=frame_timing(ClassicalFrame(payload_bytes=dlc,extended=bool(ext),nominal_bitrate=bitrate or 1_000_000))
        low+=timing['service_bits_lower']*n;upper+=timing['service_bits_upper']*n
    span=(bounds[1]-bounds[0])/1e9
    bps=[low/span,upper/span] if span>0 and not unknown else None
    return dict(domain=domain,channel=channel,records=bounds[2],span_s=span,service_bits_lower=low,service_bits_upper=upper,
        unmodeled_records=unknown,equivalent_bps=bps,bitrate=bitrate,bitrate_basis=bitrate_basis if bitrate else 'unknown',
        format_assumption='standard_classic' if assume_standard_classic else None,
        recorded_demand_percent=[v/bitrate*100 for v in bps] if bitrate and bps else None,
        coverage='SAMPLED_RECORDS_ONLY' if sampled else 'RECORDED_FRAMES_ONLY',unsupported_events=diagnostic_count,
        measured_bus_utilization=None,status='INCOMPLETE_FORMAT' if unknown else 'ZERO_SPAN' if not span else 'STRUCTURAL_RECORD_BUDGET',
        boundary='Count assigned to first..last timestamp span; not exact SOF/EOF occupancy. IFS counted once.',
        limitations=['非硬件实测利用率；未证明全流量、无过滤或无丢帧','未知IDE/FD不会默认为标准经典帧','未计错误、重传或队列处理时间','确认速率不自动升级流量完整性'])

def frame_page(path, domain, channel, start_ns, end_ns, offset=0, limit=100):
    if not 1<=limit<=500 or offset<0 or end_ns<start_ns:raise ValueError('无效查询范围')
    with closing(read_connection(path)) as c:
        rows=[dict(r) for r in c.execute('SELECT * FROM frames WHERE domain=? AND channel=? AND t_ns BETWEEN ? AND ? ORDER BY t_ns,fid LIMIT ? OFFSET ?',
            (domain,channel,start_ns,end_ns,limit,offset))]
        for r in rows:
            r['decoded']=json.loads(r['decoded']);r['supplied']=json.loads(r['supplied']);r['issues']=json.loads(r['issues'])
            r['origins']=[dict(x) for x in c.execute('SELECT source_id,line FROM origins WHERE fid=?',(r['fid'],))]
    return rows

def source_record(path, fid):
    with closing(read_connection(path)) as c:
        rows=[dict(r) for r in c.execute('SELECT s.name,s.sha256,s.path,o.line,o.raw FROM origins o JOIN sources s ON s.sid=o.source_id WHERE o.fid=?',(fid,))]
        for row in rows:row['raw']=zlib.decompress(row['raw']).decode('utf-8')
        return rows

def snapshot(path, domain, channel, time_ns, stale_ms=500):
    if stale_ms<=0 or not math.isfinite(stale_ms):raise ValueError('过期时间必须为有限正数')
    result={}
    with closing(read_connection(path)) as c:
        for ident in MEANINGS:
            row=c.execute('SELECT fid,t_ns,decoded,decode_status FROM frames WHERE domain=? AND channel=? AND can_id=? AND t_ns<=? ORDER BY t_ns DESC,fid DESC LIMIT 1',
                (domain,channel,ident,time_ns)).fetchone()
            if row is None:result[ident]=dict(state='NOT_YET_OBSERVED',decoded={});continue
            age=(time_ns-row['t_ns'])/1e6
            result[ident]=dict(fid=row['fid'],t_ns=row['t_ns'],age_ms=age,state='STALE' if age>stale_ms else 'OBSERVED',
                decoded=json.loads(row['decoded']),decode_status=row['decode_status'])
    return result

def signal_series(path, domain, channel, signal, start_ns, end_ns, max_points=1800):
    if signal not in SIGNALS or not 12<=max_points<=10000 or end_ns<=start_ns:raise ValueError('无效信号或绘图范围')
    ident=SIGNALS[signal][0];bucket_count=max_points//6; width=max(1,(end_ns-start_ns+bucket_count)//bucket_count)
    bins=defaultdict(list)
    with closing(read_connection(path)) as c:
        query="SELECT fid,t_ns,json_extract(decoded,?) value FROM frames WHERE domain=? AND channel=? AND can_id=? AND t_ns BETWEEN ? AND ? ORDER BY t_ns,fid"
        # Each bucket retains first, min, max, last and first/last invalid points.
        # Full-resolution records remain in SQLite for statistics and inspection.
        current=None; group=[]
        def collect(g):
            if not g:return []
            valid=[x for x in g if x['value'] is not None]; nulls=[x for x in g if x['value'] is None]
            chosen=[g[0],g[-1]]
            if valid:chosen.extend([min(valid,key=lambda x:x['value']),max(valid,key=lambda x:x['value'])])
            if nulls:chosen.extend([nulls[0],nulls[-1]])
            return sorted({x['fid']:dict(x) for x in chosen}.values(),key=lambda x:(x['t_ns'],x['fid']))
        output=[]
        for row in c.execute(query,('$.'+signal,domain,channel,ident,start_ns,end_ns)):
            bucket=(row['t_ns']-start_ns)//width
            if current is not None and bucket!=current:output.extend(collect(group));group=[]
            current=bucket;group.append(row)
        output.extend(collect(group))
    return output

def export_report(summary, settings, budgets=None):
    return dict(report_version='real-capture-r1',analysis=summary,settings=settings,recorded_demand_budgets=budgets or [],
        reproducibility=dict(import_revision=IMPORT_REVISION,dataset_id=summary['meta']['dataset_id'],profile_hash=summary['meta']['profile_hash']),
        status='OBSERVED_FILE_DATA_ONLY',physical_tx_count=0)

def markdown_capture_report(summary, settings, budgets):
    def cell(value):return str(value).replace('|','\\|').replace('\n',' ')
    domains={x['domain']:i+1 for i,x in enumerate(summary['domains'])}
    lines=['# 真实通信数据分析报告','',f"数据集：{summary['meta']['dataset_id']}",
        f"记录：{summary['meta']['record_count']:,}；源文件：{len(summary['sources'])}；物理发送：0。",'',
        '结果属于文件观测。候选协议已与提供的字段作一致性比较，不能据此证明电机物理精度或完整实时性。','',
        '## 观测周期','', '| 时间域 | 通道 | ID | 记录 | 间隔中位数 ms | P99 ms |', '|---|---|---|---:|---:|---:|']
    for s in summary['streams']:
        p=s['interval_ms'] or {};lines.append('| '+' | '.join(cell(x) for x in [domains[s['domain']],s['channel'],s['can_id_hex'],s['records'],p.get('median','无'),p.get('p99','无')])+' |')
    lines+=['','## 数据质量','',f"字段比较差异：{js(summary['comparison_mismatches'])}",f"无效标记计数：{js(summary['invalid_flags'])}",
        f"未支持事件：{summary['unsupported_events']}；日历时间差为负：{summary['negative_wall_differences']}条。",'',
        '日历时间差不是单向网络延迟；序号完整性只针对已记录网关输出，不证明采样前无丢帧。','',
        '| 时间域 | 相邻序号 | 日历时钟相对单调时钟偏移变化 s |','|---|---|---:|']
    for e in summary['wall_clock_events']:lines.append(f"| {domains[e['domain']]} | {e['before_seq']}至{e['after_seq']} | {e['offset_change_s']:+.9f} |")
    lines+=['','## 录得位需求预算','', '结构预算含一次3bit IFS；不是硬件实测利用率。未知格式或速率保留未知。', '',
        '| 时间域 | 通道 | 下界 bit/s | 上界 bit/s | 速率 bit/s及来源 | 折算百分比 | 覆盖 |','|---|---|---:|---:|---|---|---|']
    for b in budgets:
        rates=b['equivalent_bps'] or [None,None]
        lines.append('| '+' | '.join(cell(x) for x in [domains[b['domain']],b['channel'],*rates,f"{b['bitrate']} / {b['bitrate_basis']}",b['recorded_demand_percent'],b['coverage']])+' |')
    lines+=['','## 时间域与来源','']
    for d in summary['domains']:lines.append(f"- 时间域{domains[d['domain']]}：{d['span_s']:.9f}秒；{cell(d['domain'])}。网关序号缺口：{d['gateway_seq_integer_gaps']}。")
    for s in summary['sources']:lines.append(f"- {cell(s['name'])}；SHA-256：{s['sha256']}；{s['bytes']}字节。")
    lines+=['','## 工况与参数','', '```json',json.dumps(settings,ensure_ascii=False,indent=2),'```','',
        '导入版本：'+summary['meta']['revision']+'；候选协议hash：'+summary['meta']['profile_hash'], '']
    return '\n'.join(lines)
