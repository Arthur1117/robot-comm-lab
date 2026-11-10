"""Bounded frame-level SimPy simulation; never opens any transport."""
import random
from pydantic import Field
import simpy
from .config import StrictModel, ProjectConfig
from .planning import ClassicalFrame, frame_timing

class SimOptions(StrictModel):
    duration_ms: int = Field(default=200,ge=1,le=10000)
    seed: int = Field(default=1,ge=0,le=0xFFFFFFFF)
    drop_probability: float = Field(default=0.0,ge=0,le=1,allow_inf_nan=False)
    extra_service_us: int = Field(default=0,ge=0,le=100000)
    max_retries: int = Field(default=0,ge=0,le=3)
    max_events: int = Field(default=50000,ge=1,le=100000)

def arbitration_key(stream):
    return (stream.can_id>>18,1,stream.can_id & 0x3FFFF) if stream.extended else (stream.can_id,0,0)

def simulate(config: ProjectConfig, options: SimOptions) -> dict:
    config=ProjectConfig.model_validate(config.model_dump()); options=SimOptions.model_validate(options.model_dump())
    if any(s.is_fd for s in config.streams) or any(b.timing_source!='structural_upper' for b in config.buses):
        return dict(status='UNSUPPORTED',reason='仿真只使用已核实经典帧结构上界',events=[],metrics={})
    env=simpy.Environment(); rng=random.Random(options.seed); horizon=options.duration_ms*1_000_000
    busmap={b.name:b for b in config.buses}; nodes={n.name:n for n in config.nodes}
    queues={n.name:[] for n in config.nodes}; busy={b.name:False for b in config.buses}
    arrivals=[]; sequence=0
    for stream in sorted(config.streams,key=lambda s:s.name):
        t=stream.traffic; interval=(t.period_us if t.kind=='periodic' else t.min_interval_us)*1000
        burst=1 if t.kind=='periodic' else t.burst
        release=t.phase_us*1000
        # The generation budget is enforced before allocating all release events.
        count=max(0,(horizon-1-release)//interval+1)*burst
        if len(arrivals)+count>options.max_events:
            return dict(status='RESOURCE_LIMIT',reason='释放事件超出预算；缩短时长/降低频率',events=[],metrics={})
        while release<horizon:
            for _ in range(burst):
                actual=release+rng.randrange(t.jitter_us*1000+1)
                if actual<horizon:
                    arrivals.append((actual,sequence,stream)); sequence+=1
            release+=interval
    arrivals.sort(key=lambda x:(x[0],x[2].name,x[1]))
    trace=[]; active={}; high_water={n:0 for n in nodes}
    wire={s.name:frame_timing(ClassicalFrame(payload_bytes=s.payload_bytes,extended=s.extended,
          nominal_bitrate=busmap[s.bus].nominal_bitrate))['service_time_upper_ns_ceil'] for s in config.streams}
    def dispatcher(bus):
        while True:
            # Zero-time barrier gathers every release at this timestamp before arbitration.
            yield env.timeout(0)
            candidates=[]
            for name,q in queues.items():
                if nodes[name].bus!=bus or not q: continue
                head=min(q,key=lambda f:(arbitration_key(f['stream']),f['index'])) if nodes[name].tx_queue=='priority' else q[0]
                candidates.append(head)
            if not candidates:
                busy[bus]=False; return
            frame=min(candidates,key=lambda f:(arbitration_key(f['stream']),f['index']))
            stream=frame['stream']; queues[stream.sender].remove(frame)
            row=frame['row']; row['start_ns']=env.now; row['queue_wait_ns']=env.now-row['release_ns']
            # Entire frame is non-preemptive. Synthetic failed attempts occupy a
            # complete frame plus explicit user penalty; not an ISO error model.
            attempt=0; failed=False
            while True:
                yield env.timeout(wire[stream.name]+options.extra_service_us*1000)
                failed=rng.random()<options.drop_probability
                if not failed or attempt>=options.max_retries: break
                attempt+=1
            row.update(completion_ns=env.now,retries=attempt,status='DROPPED_FAULT' if failed else 'COMPLETED',
                       deadline_missed=env.now>row['deadline_ns'],response_ns=env.now-row['release_ns'])
    def releases():
        cursor=0
        while cursor<len(arrivals):
            timestamp=arrivals[cursor][0]
            yield env.timeout(timestamp-env.now)
            affected=set()
            while cursor<len(arrivals) and arrivals[cursor][0]==timestamp:
                when,idx,s=arrivals[cursor]; cursor+=1
                row=dict(index=idx,stream=s.name,bus=s.bus,sender=s.sender,can_id=s.can_id,
                         release_ns=when,deadline_ns=when+s.traffic.deadline_us*1000,
                         start_ns=None,completion_ns=None,status='QUEUED',deadline_missed=None)
                trace.append(row)
                q=queues[s.sender]
                if len(q)>=nodes[s.sender].queue_capacity:
                    row.update(status='QUEUE_FULL',deadline_missed=None)
                else:
                    q.append(dict(index=idx,stream=s,row=row)); affected.add(s.bus)
                    high_water[s.sender]=max(high_water[s.sender],len(q))
            for bus in sorted(affected):
                if not busy[bus]: busy[bus]=True; env.process(dispatcher(bus))
    env.process(releases()); env.run(until=horizon)
    for row in trace:
        if row['status']=='QUEUED':
            row['status']='IN_FLIGHT_AT_HORIZON' if row['start_ns'] is not None else 'QUEUED_AT_HORIZON'
            row['deadline_missed']=row['deadline_ns']<horizon
    complete=[r for r in trace if r['completion_ns'] is not None]
    return dict(status='OBSERVED_ONLY',options=options.model_dump(),events=sorted(trace,key=lambda r:r['index']),
        metrics=dict(released=len(trace),completed=sum(r['status']=='COMPLETED' for r in trace),
            queue_full=sum(r['status']=='QUEUE_FULL' for r in trace),fault_dropped=sum(r['status']=='DROPPED_FAULT' for r in trace),
            deadline_misses=sum(bool(r['deadline_missed']) for r in trace),pending=len(trace)-len(complete)-sum(r['status']=='QUEUE_FULL' for r in trace),
            observed_max_response_ns=max((r['response_ns'] for r in complete),default=None),queue_high_water=high_water),
        assumptions=['每总线非抢占服务器、每节点有限队列；当前帧服务上界含IFS',
            'mailboxes未建模：直接取节点队首；不能用于有限邮箱设备保证',
            'drop_probability表示合成整帧失败尝试；并非真实CAN错误状态机',
            'jitter在[0,J]独立采样；deadline相对实际入队释放；固定seed与配置可重现'],
        limitations=['仅有限观察窗口，未见违约不能证明WCRT；末端积压不会被静默清空',
            '无USB/设备处理/真实电气模型；不产生动力学或电机运动结果'])
