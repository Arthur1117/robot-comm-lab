"""Versioned robot workspaces. Parameters are editable; templates are assumptions."""
import hashlib
import json
from typing import Literal
from pydantic import Field, model_validator
from .config import StrictModel, ProjectConfig
from .network import Ethernet, SpiBudget, ethernet_budget, spi_budget
from .planning import plan
from .scenarios import TeachingScenario, teaching_config

PARTS={'left_leg':'左腿','right_leg':'右腿','left_arm':'左臂','right_arm':'右臂','waist':'腰部','neck':'颈部','left_hand':'左手','right_hand':'右手'}

class Workspace(StrictModel):
    workspace_version: Literal['1.0'] = '1.0'
    title: str = Field(default='参数化机器人', min_length=1, max_length=200)
    robot_style: Literal['humanoid','compact','lower_body'] = 'humanoid'
    can: ProjectConfig
    joint_parts: dict[str,str]
    motor_labels: dict[str,str] = Field(default_factory=dict)
    upper_computer: str = 'NVIDIA / 通用上位机（可修改）'
    lower_computer: str = 'RK3588 / 通用下位机（可修改）'
    ethernet: Ethernet = Field(default_factory=Ethernet)
    spi_groups: list[SpiBudget] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=lambda:['MOCK_ONLY：参数假设，尚未冻结设备与协议'])

    @model_validator(mode='after')
    def references(self):
        names={j.name for j in self.can.joints}
        if not 1<=len(names)<=100:
            raise ValueError('可视化工作区需要1..100个驱动槽位；纯流量配置请使用CLI plan')
        if set(self.joint_parts) != names or any(v not in PARTS for v in self.joint_parts.values()):
            raise ValueError('joint_parts 必须完整覆盖关节名且使用有效部位')
        if not set(self.motor_labels) <= names:
            raise ValueError('motor_labels 引用了未知关节')
        buses={b.name for b in self.can.buses}
        used=[]
        for group in self.spi_groups:
            if not group.buses or not set(group.buses)<=buses:
                raise ValueError('SPI 组需要存在的非空总线列表')
            used.extend(group.buses)
        if len(used)!=len(set(used)):
            raise ValueError('一个 CAN 总线只能分配给一个 SPI 组')
        if len({g.name for g in self.spi_groups}) != len(self.spi_groups):
            raise ValueError('SPI 组名重复')
        return self

def template(name='26轴六路参考') -> Workspace:
    if name=='12轴下肢参考':
        counts=[6,6,0,0,0,0,0,0]; buses=2; style='lower_body'
    else:
        counts=[6,6,5,5,2,2,0,0]; buses=4 if name=='26轴四路比较' else 6
        style='compact' if buses==4 else 'humanoid'
    cfg=teaching_config(TeachingScenario(joints=sum(counts),bus_count=buses,period_us=5000)).model_dump()
    placements={}; index=0
    for part,count in zip(PARTS, counts):
        for k in range(count):
            joint=cfg['joints'][index]; old=joint['name']; new=f'{part}_{k+1}'
            joint['name']=new; placements[new]=part
            bus_num=(list(PARTS).index(part)+1) if buses==6 else (index%buses+1)
            if buses==2: bus_num=1 if part=='left_leg' else 2
            bus=f'bus_{bus_num}'
            joint['bus']=bus
            cfg['nodes'][buses+index]['bus']=bus
            for stream in cfg['streams'][2*index:2*index+2]:
                stream['bus']=bus
                if stream['name'].endswith('command'): stream['sender']=f'host_{bus_num}'
            index+=1
    cfg['project']['name']=name
    groups=[SpiBudget(name=f'SPI_{i+1}',buses=[cfg['buses'][j]['name'] for j in pair]) for i,pair in enumerate(([0,2],[1,3],[4,5]) if buses==6 else ([list(range(buses))]))]
    return Workspace(title=name,robot_style=style,can=ProjectConfig.model_validate(cfg),joint_parts=placements,spi_groups=groups,
        notes=['MOCK_ONLY；26轴六路参考来自既有2026-10-28设计草案，参数可变，非实物规格',
               '双腿各6、双臂各5、腰2、颈2；每轴命令/反馈各1帧；200Hz、1Mbit/s为教学输入',
               '参考上位NVIDIA→Ethernet→RK3588→SPI/CAN，电机型号和板级实现仍待定'])

def workspace_report(ws: Workspace) -> dict:
    ws=Workspace.model_validate(ws.model_dump())
    can=plan(ws.can)
    raw=json.dumps(ws.model_dump(),ensure_ascii=False,sort_keys=True,separators=(',',':'))
    return dict(stage='OFFLINE_V1',workspace_hash=hashlib.sha256(raw.encode()).hexdigest(),input_workspace=ws.model_dump(),
        can=can,ethernet=ethernet_budget(ws.ethernet,len(ws.can.joints)),spi=spi_budget(ws.spi_groups,can),
        status='OFFLINE_ESTIMATES_ONLY',not_run=['physical_hardware','ISO_FD_exact','formal_RTA','robot_dynamics'])
