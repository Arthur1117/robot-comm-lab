"""Validated parameter-table adapter for the robot workspace UI."""
import copy
from pydantic import Field
from .config import StrictModel, ProjectConfig
from .workbench import Workspace, PARTS

class JointRow(StrictModel):
    name: str = Field(min_length=1,max_length=100)
    part: str
    bus: str
    node_id: int = Field(ge=0)
    motor_label: str = '未定 / MOCK'
    command_period_us: int = Field(gt=0)
    feedback_period_us: int = Field(gt=0)
    command_bytes: int = Field(ge=0,le=8)
    feedback_bytes: int = Field(ge=0,le=8)
    frames_per_direction: int = Field(ge=1,le=4)
    extended: bool = False

def joint_rows(ws):
    rows=[]
    # Workbench-generated streams bind each joint with a stable name prefix.
    for i,j in enumerate(ws.can.joints):
        prefix=f'{j.name}__'
        commands=[s for s in ws.can.streams if s.name.startswith(prefix+'command')]
        feedbacks=[s for s in ws.can.streams if s.name.startswith(prefix+'feedback')]
        if not commands: commands=[ws.can.streams[2*i]]
        if not feedbacks: feedbacks=[ws.can.streams[2*i+1]]
        c,f=commands[0],feedbacks[0]
        rows.append(dict(name=j.name,part=ws.joint_parts[j.name],bus=j.bus,node_id=j.node_id,
            motor_label=ws.motor_labels.get(j.name,'未定 / MOCK'),command_period_us=c.traffic.period_us or c.traffic.min_interval_us,
            feedback_period_us=f.traffic.period_us or f.traffic.min_interval_us,command_bytes=c.payload_bytes,
            feedback_bytes=f.payload_bytes,frames_per_direction=len(commands),extended=c.extended))
    return rows

def apply_rows(ws: Workspace, raw_rows: list[dict]) -> Workspace:
    if not 1<=len(raw_rows)<=100: raise ValueError('工作台支持1..100个驱动槽位')
    rows=[JointRow.model_validate(r) for r in raw_rows]
    if any(r.part not in PARTS for r in rows): raise ValueError('无效部位')
    if len({r.name for r in rows})!=len(rows): raise ValueError('关节名称重复')
    data=ws.model_dump(); cfg=data['can']; cfg['nodes']=[]; cfg['streams']=[]; cfg['joints']=[]
    buses={b['name'] for b in cfg['buses']}
    for b in sorted(buses): cfg['nodes'].append(dict(name=f'host_{b}',bus=b,tx_queue='priority',queue_capacity=128,mailboxes=None))
    old={j.name:j.model_dump() for j in ws.can.joints}
    data['joint_parts']={}; data['motor_labels']={}
    for i,r in enumerate(rows):
        if r.bus not in buses: raise ValueError(f'{r.name}: 总线不存在')
        data['joint_parts'][r.name]=r.part; data['motor_labels'][r.name]=r.motor_label
        motor=f'motor_{i+1}'
        cfg['nodes'].append(dict(name=motor,bus=r.bus,tx_queue='priority',queue_capacity=32,mailboxes=None))
        j=copy.deepcopy(old.get(r.name,ws.can.joints[0].model_dump()))
        j.update(name=r.name,bus=r.bus,node_id=r.node_id); cfg['joints'].append(j)
        for role,period,payload,sender,base in [('command',r.command_period_us,r.command_bytes,f'host_{r.bus}',0x100),
                                               ('feedback',r.feedback_period_us,r.feedback_bytes,motor,0x400)]:
            for k in range(r.frames_per_direction):
                cfg['streams'].append(dict(name=f'{r.name}__{role}_{k+1}',bus=r.bus,sender=sender,
                    can_id=base+i*4+k,extended=r.extended,frame_type='data',is_fd=False,brs=False,payload_bytes=payload,padding_byte=0,
                    traffic=dict(kind='periodic',period_us=period,min_interval_us=None,burst=1,deadline_us=period,jitter_us=0,phase_us=0)))
    data['can']=ProjectConfig.model_validate(cfg)
    return Workspace.model_validate(data)
