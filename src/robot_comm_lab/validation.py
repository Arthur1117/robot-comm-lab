"""Recorded-traffic validation and explicitly assumed bus scenarios.

Receive timestamps constrain an arrival process; they do not identify controller
release times or hardware latency. Training always precedes the held-out window.
"""
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
import math
import random

from .capture import read_connection
from .capture_analysis import metadata, stats
from .classical_bits import content_bits, MODEL_REVISION

REVISION = 'record-constrained-v2-1'
MAX_ROWS = 200_000
MAX_EVENTS = 50_000


def _finite(value, label, low=0, high=float('inf')):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(label + '超出允许范围')
    return value


def group_info(path, domain, channel):
    m = metadata(path)
    g = next((g for g in m['groups'] if g['domain'] == domain and g['channel'] == channel), None)
    if g is None:
        raise ValueError('数据集中没有该时间域/通道')
    return m, g


def window_rows(path, domain, channel, start_s=0, end_s=None):
    m, g = group_info(path, domain, channel)
    maximum = (g['last_ns'] - g['first_ns'] + 1) / 1e9
    end_s = maximum if end_s is None else end_s
    _finite(start_s, '窗口开始', 0, maximum)
    _finite(end_s, '窗口结束', 0, maximum)
    start = g['first_ns'] + round(start_s * 1e9)
    end = g['first_ns'] + round(end_s * 1e9)
    if end <= start:
        raise ValueError('窗口结束必须晚于开始，最小分辨率1ns')
    with closing(read_connection(path)) as c:
        rows = [dict(r) for r in c.execute(
            'SELECT fid,t_ns,can_id,data_hex,dlc,extended,is_fd,sampling_hz FROM frames '
            'WHERE domain=? AND channel=? AND t_ns>=? AND t_ns<? ORDER BY t_ns,fid LIMIT ?',
            (domain, channel, start, end, MAX_ROWS + 1))]
        diagnostics = c.execute('SELECT COUNT(*) FROM diagnostics WHERE source_id IN '
            '(SELECT DISTINCT source_id FROM frames WHERE domain=? AND channel=?)', (domain, channel)).fetchone()[0]
    if len(rows) > MAX_ROWS:
        raise ValueError('窗口超过200,000条，请缩短窗口')
    return rows, dict(dataset_id=m['meta']['dataset_id'], domain=domain, channel=channel,
        start_s=start_s, end_s=end_s, start_ns=start, end_ns=end, duration_s=(end-start)/1e9,
        interval='[start,end)', records=len(rows), unsupported_source_events=diagnostics,
        coverage='SAMPLED_RECORDS_ONLY' if any(r['sampling_hz'] is not None for r in rows) else 'RECORDED_FRAMES_ONLY')


def _frame(row, assume_standard_classic):
    if row['is_fd'] or row['dlc'] > 8:
        return None
    if row['extended'] is None or row['is_fd'] is None:
        if not assume_standard_classic:
            return None
    try:
        return content_bits(row['can_id'], bytes.fromhex(row['data_hex']), bool(row['extended']))
    except (ValueError, TypeError):
        return None


def content_budget(path, domain, channel, start_s=0, end_s=None, bitrate=None, assume_standard_classic=False):
    if bitrate is not None and (type(bitrate) is not int or not 1 <= bitrate <= 10_000_000):
        raise ValueError('速率须为1至10,000,000的整数')
    rows, window = window_rows(path, domain, channel, start_s, end_s)
    totals = Counter(); unknown = assumed = 0
    for row in rows:
        f = _frame(row, assume_standard_classic)
        if f is None:
            unknown += 1
            continue
        assumed += row['extended'] is None or row['is_fd'] is None
        for key in ('service_bits', 'structural_lower_bits', 'structural_upper_bits', 'stuff_bits'):
            totals[key] += f[key]
    complete = bool(rows) and unknown == 0
    percent = totals['service_bits'] / window['duration_s'] / bitrate * 100 if complete and bitrate else None
    return dict(revision=REVISION, model_revision=MODEL_REVISION, window=window,
        status='NORMAL_FRAME_DIGITAL_MODEL' if complete else 'INCOMPLETE_FORMAT_OR_EMPTY',
        totals=dict(totals), unmodeled_records=unknown, assumed_format_records=assumed, bitrate=bitrate,
        recorded_service_percent=percent, measured_bus_utilization=None, physical_validation=False,
        assumptions=['正常经典CAN数据帧；CRC15与动态填充按ID及数据计算',
            'IFS计入一次；按记录时间归属窗口，不自动解释为SOF/EOF占用',
            '不含错误、重传、过载帧和硬件处理；速率与全量采集需要另证'])


def _arrivals(fits, duration_ns, kind, seed):
    rng = random.Random(seed); events = []
    for ident, fit in sorted(fits.items()):
        intervals = fit['intervals_ns']
        period = fit['median_ns']
        # Initial phase is an assumption drawn only from training statistics.
        t = round(rng.random() * (period if kind == 'periodic_median' else rng.choice(intervals)))
        while t < duration_ns:
            payload = fit['payloads'][rng.randrange(len(fit['payloads']))]
            events.append(dict(arrival_ns=t, can_id=ident, **payload))
            if len(events) > MAX_EVENTS:
                raise ValueError('生成超过50,000个事件，请缩短检验时间')
            t += period if kind == 'periodic_median' else rng.choice(intervals)
    return sorted(events, key=lambda r: (r['arrival_ns'], r['can_id']))


def _traffic_metrics(rows, origin_ns, duration_ns, bins=20):
    times = defaultdict(list); histogram = [0]*bins
    for row in rows:
        t = row.get('arrival_ns') if 'arrival_ns' in row else row['t_ns'] - origin_ns
        times[row['can_id']].append(t)
        histogram[min(bins-1, t*bins//duration_ns)] += 1
    streams = {}
    for ident, ts in times.items():
        streams[str(ident)] = dict(records=len(ts), hz=len(ts)*1e9/duration_ns,
            interval_ms=stats([(b-a)/1e6 for a,b in zip(ts,ts[1:])]))
    return dict(records=len(rows), streams=streams, histogram=histogram)


def train_validate(path, domain, channel, train_fraction=.6, test_duration_s=10., seed=20261110):
    _finite(train_fraction, '建模比例', .2, .8)
    _finite(test_duration_s, '检验时长', .001, 30)
    if type(seed) is not int or not 0 <= seed <= 0xFFFFFFFF:
        raise ValueError('随机种子无效')
    m, g = group_info(path, domain, channel)
    total_ns = g['last_ns'] - g['first_ns'] + 1
    cut_ns = round(total_ns * train_fraction)
    duration_ns = min(total_ns-cut_ns, round(test_duration_s*1e9))
    training, train_window = window_rows(path, domain, channel, 0, cut_ns/1e9)
    observed, test_window = window_rows(path, domain, channel, cut_ns/1e9, (cut_ns+duration_ns)/1e9)
    grouped = defaultdict(list)
    for row in training:
        grouped[row['can_id']].append(row)
    fits = {}; excluded = []; training_fingerprint = hashlib.sha256()
    for row in training:
        training_fingerprint.update(json.dumps(row, sort_keys=True).encode())
    for ident, rows in sorted(grouped.items()):
        intervals = [b['t_ns']-a['t_ns'] for a,b in zip(rows,rows[1:])]
        median = stats(intervals)['median'] if intervals else 0
        if len(rows) < 4 or median < 1:
            excluded.append(ident)
            continue
        fits[ident] = dict(intervals_ns=intervals, median_ns=max(1,round(median)),
            payloads=[{k:r[k] for k in ('data_hex','dlc','extended','is_fd','sampling_hz')} for r in rows])
    if not fits or not observed:
        raise ValueError('建模段每ID至少需4帧及正的间隔中位数，检验段至少需1帧')
    actual = _traffic_metrics(observed, test_window['start_ns'], duration_ns)
    models = {}
    for kind in ('periodic_median', 'empirical_intervals'):
        arrivals = _arrivals(fits, duration_ns, kind, seed)
        predicted = _traffic_metrics(arrivals, 0, duration_ns)
        per_id = []
        for ident in sorted(set(actual['streams']) | set(predicted['streams']), key=int):
            a = actual['streams'].get(ident, {}); p = predicted['streams'].get(ident, {})
            delta = p.get('records',0)-a.get('records',0)
            entry = dict(can_id=int(ident), actual_count=a.get('records',0), predicted_count=p.get('records',0),
                count_error=delta, count_error_pct=100*delta/a['records'] if a.get('records') else None)
            for key in ('median','p95','p99'):
                av = (a.get('interval_ms') or {}).get(key); pv = (p.get('interval_ms') or {}).get(key)
                entry[key+'_error_ms'] = pv-av if av is not None and pv is not None else None
            per_id.append(entry)
        models[kind] = dict(metrics=predicted, comparison=per_id,
            count_absolute_error=sum(abs(x['count_error']) for x in per_id),
            histogram_mae_frames=sum(abs(a-b) for a,b in zip(actual['histogram'],predicted['histogram']))/20,
            arrivals=arrivals)
    params = {str(k):dict(training_records=len(v['payloads']), interval_ns=stats(v['intervals_ns'])) for k,v in fits.items()}
    return dict(revision=REVISION, status='HELD_OUT_RECORDED_TRAFFIC_ONLY', seed=seed,
        train_window=train_window, test_window=test_window, training_hash=training_fingerprint.hexdigest(),
        fitted_parameters=params, excluded_training_ids=excluded,
        unseen_test_ids=sorted(set(r['can_id'] for r in observed)-set(fits)),
        observed=actual, models=models, physical_validation=False,
        limitations=['前段建模、紧接其后的留出段检验；没有使用检验段拟合',
            '经验模型仅独立重采样间隔，未保留跨ID相关性/工况转换；单种子结果不保证改善',
            '接收时间仅作观测流到达场景，不是真实控制器释放时刻',
            '采样CSV仅检验采样后的流量；不输出真实排队/单向延迟精度'])


def simulate_bus(arrivals, duration_s, bitrate, capacity=64, policy='priority', extra_service_us=0,
                 assume_standard_classic=False, length_model='content'):
    """One aggregate waiting queue, nonpreemptive service and integer-ns clock.

    Arrivals at a completion time join before arbitration. Capacity excludes the
    in-flight frame. All traffic is assumed to belong to this ONE virtual queue.
    """
    _finite(duration_s, '仿真时长', .000001, 30)
    _finite(extra_service_us, '附加服务时间', 0, 100_000)
    if type(bitrate) is not int or not 1 <= bitrate <= 10_000_000:
        raise ValueError('速率无效')
    if type(capacity) is not int or not 1 <= capacity <= 100_000 or policy not in ('priority','fifo') or length_model not in ('content','structural_upper'):
        raise ValueError('队列或帧长模式无效')
    if len(arrivals) > MAX_EVENTS:
        raise ValueError('事件超过50,000个')
    horizon = round(duration_s*1e9); ordered = []
    for i, source in enumerate(arrivals):
        row = dict(source); t = row.get('arrival_ns')
        if type(t) is not int or not 0 <= t < horizon:
            raise ValueError('到达时间须为窗口内的整数ns')
        f = _frame(row, assume_standard_classic)
        if f is None:
            raise ValueError('帧格式不明或非经典数据帧，请确认格式假设')
        bits = f['service_bits'] if length_model == 'content' else f['structural_upper_bits']
        row.update(index=i, bits=bits, service_ns=(bits*1_000_000_000+bitrate-1)//bitrate,
            start_ns=None, completion_ns=None, status='NOT_ARRIVED')
        ordered.append(row)
    ordered.sort(key=lambda r:(r['arrival_ns'],r['index']))
    def priority(r):
        ext = bool(r['extended']); ident = r['can_id']
        return ((ident>>18,1,ident&0x3FFFF) if ext else (ident,0,0)) + (r['index'],)
    queue=[]; current=None; cursor=0; now=0; busy_until=None; high_water=0; wire_ns=0; turnaround_ns=0
    extra_ns=round(extra_service_us*1000)
    while cursor<len(ordered) or current is not None or queue:
        next_arrival=ordered[cursor]['arrival_ns'] if cursor<len(ordered) else horizon
        now=min(next_arrival, busy_until if current is not None else horizon)
        if now>=horizon:
            break
        if current is not None and busy_until==now:
            current['completion_ns']=now;current['status']='COMPLETED';current=None;busy_until=None
        while cursor<len(ordered) and ordered[cursor]['arrival_ns']==now:
            r=ordered[cursor];cursor+=1
            if len(queue)>=capacity:r['status']='QUEUE_FULL'
            else:queue.append(r);r['status']='QUEUED';high_water=max(high_water,len(queue))
        if current is None and queue:
            current=min(queue,key=priority) if policy=='priority' else queue[0]
            queue.remove(current);current['start_ns']=now;current['status']='IN_FLIGHT'
            busy_until=now+current['service_ns']+extra_ns
            wire_ns+=min(current['service_ns'],horizon-now)
            turnaround_ns+=max(0,min(extra_ns,horizon-now-current['service_ns']))
        if current is None and cursor>=len(ordered):break
    for r in ordered:
        if r['status']=='IN_FLIGHT':r['status']='IN_FLIGHT_AT_HORIZON'
        elif r['status']=='QUEUED':r['status']='QUEUED_AT_HORIZON'
    completed=[r for r in ordered if r['completion_ns'] is not None]
    return dict(status='ASSUMED_SINGLE_QUEUE_SCENARIO', duration_s=duration_s, bitrate=bitrate,
        options=dict(capacity=capacity,policy=policy,extra_service_us=extra_service_us,length_model=length_model,
            assume_standard_classic=assume_standard_classic),
        metrics=dict(arrivals=len(ordered),completed=len(completed),queue_full=sum(r['status']=='QUEUE_FULL' for r in ordered),
            pending=sum(r['status'].endswith('AT_HORIZON') for r in ordered),queue_high_water=high_water,
            wire_service_percent=100*wire_ns/horizon,extra_service_percent=100*turnaround_ns/horizon,
            queue_wait_ms=stats([(r['start_ns']-r['arrival_ns'])/1e6 for r in ordered if r['start_ns'] is not None]),
            response_ms=stats([(r['completion_ns']-r['arrival_ns'])/1e6 for r in completed])),
        trace=[{k:r[k] for k in ('index','arrival_ns','can_id','bits','start_ns','completion_ns','status')} for r in ordered],
        physical_validation=False, assumptions=['单个聚合等待队列，非抢占发送，容量不含正在发送帧',
            '同刻到达先入队后仲裁；溢出丢弃新到帧；仿真末端不清空积压',
            '额外服务时间是用户假设的服务器占用，不是已测MCU时延',
            '未建模真实节点/邮箱/电气错误/重传；响应时间不是实测单向延迟'])


def public_validation_report(result):
    """Export metrics and provenance; omit generated payload/event arrays."""
    return {**result, 'models':{k:{a:b for a,b in v.items() if a!='arrivals'} for k,v in result['models'].items()}}


def repeat_validation(path, domain, channel, test_duration_s=10.):
    """Predeclared partitions/seeds. Reports degradation as well as improvement.

    Windows can overlap: these are sensitivity checks, not independent trials or
    a confidence interval. Do not select a seed or partition using these scores.
    """
    rows=[]
    for fraction in (.5,.6,.7):
        for seed in (1,17,20261110):
            r=train_validate(path,domain,channel,fraction,test_duration_s,seed)
            p=r['models']['periodic_median'];e=r['models']['empirical_intervals']
            rows.append(dict(train_fraction=fraction,seed=seed,train_end_s=r['train_window']['end_s'],
                test_end_s=r['test_window']['end_s'],training_hash=r['training_hash'],
                periodic_count_error=p['count_absolute_error'],empirical_count_error=e['count_absolute_error'],
                count_error_change=e['count_absolute_error']-p['count_absolute_error'],
                periodic_histogram_mae=p['histogram_mae_frames'],empirical_histogram_mae=e['histogram_mae_frames']))
    return dict(revision=REVISION,checks=rows,physical_validation=False,
        improved=sum(r['count_error_change']<0 for r in rows),tied=sum(r['count_error_change']==0 for r in rows),
        degraded=sum(r['count_error_change']>0 for r in rows),
        scope='预先固定3个时间划分及3个种子的敏感性复测；窗口可能重叠，不是独立试验或置信区间')
