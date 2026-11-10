"""Conservative busy-period screening from task-book 7.3, not formal full RTA."""
from .planning import plan

def screen(config):
    if len(config.streams)>200:
        return dict(status='UNSUPPORTED',reason='保守筛查资源预算最多200条流；容量规划仍可运行',streams=[])
    report=plan(config)
    if report['status']!='COMPLETE_ESTIMATE': return dict(status='UNSUPPORTED',reason='模型不完整',streams=[])
    if any(n.tx_queue!='priority' or n.mailboxes is not None for n in config.nodes):
        return dict(status='UNSUPPORTED',reason='仅理想优先级节点队列、无邮箱约束；FIFO/有限邮箱另行建模',streams=[])
    if any(s.extended or s.traffic.kind!='periodic' for s in config.streams):
        return dict(status='UNSUPPORTED',reason='保守筛查仅支持标准周期数据帧；非正式RTA',streams=[])
    times={s['name']:s['timing']['service_time_upper_ns_ceil'] for s in report['streams']}
    rows=[]
    for s in config.streams:
        higher=[k for k in config.streams if k.bus==s.bus and k.can_id<=s.can_id]
        blocking=max((times[k.name] for k in config.streams if k.bus==s.bus and k.can_id>s.can_id),default=0)
        length=blocking+sum(times[k.name] for k in higher)
        deadline=s.traffic.deadline_us*1000; jitter=s.traffic.jitter_us*1000; trace=[]; status='INCONCLUSIVE'
        for _ in range(1000):
            trace.append(length)
            if length+jitter>deadline: break
            new=blocking+sum(((length+k.traffic.jitter_us*1000+1+k.traffic.period_us*1000-1)//(k.traffic.period_us*1000))*times[k.name] for k in higher)
            if new==length:
                status='PASS_BOUND'; break
            length=new
        rows.append(dict(name=s.name,status=status,blocking_ns=blocking,busy_bound_ns=length if status=='PASS_BOUND' else None,
                         iterations=trace,deadline_ns=deadline))
    return dict(status='PASS_BOUND' if all(r['status']=='PASS_BOUND' for r in rows) else 'INCONCLUSIVE',streams=rows,
        model='task-book7.3 conservative whole busy period; NOT full Davis2007 RTA',
        assumptions=['理想最高优先级可发、完整帧非抢占、无错误、有界周期与抖动、无限邮箱可选性',
                     '每次到达曲线使用ceil((L+J+1ns)/T)；严格正epsilon采用1ns'],
        limitations=['不适用于真实驱动/有限邮箱/FIFO保证；未通过仅表示充分条件没有证明，不能写不可调度'])
