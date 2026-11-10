"""Portable replay settings; source manifests have no transport instructions."""
from typing import Literal
from pydantic import Field
from .config import StrictModel
from .robot_reference import RobotReference, company_reference

class Annotation(StrictModel):
    domain: str = Field(min_length=1,max_length=400)
    start_s: float = Field(ge=0,allow_inf_nan=False)
    end_s: float = Field(ge=0,allow_inf_nan=False)
    label: str = Field(min_length=1,max_length=200)

class CaptureProject(StrictModel):
    project_version: Literal['capture-r1'] = 'capture-r1'
    dataset_id: str = Field(pattern=r'^[0-9a-f]{24}$')
    reference: RobotReference = Field(default_factory=company_reference)
    bindings: dict[str,str] = Field(default_factory=dict)
    annotations: list[Annotation] = Field(default_factory=list,max_length=1000)
    stale_ms: int = Field(default=500,gt=0,le=60000)
    standard_classic_assumption: bool = False
    selected_group: str | None = None
    cursor_s: float = Field(default=0,ge=0,allow_inf_nan=False)
    selected_part: Literal['body','chassis','height','wheel_left','wheel_right','battery','joint_left','joint_right','network'] = 'body'

def validate_project(project, summary):
    p=CaptureProject.model_validate(project)
    if p.dataset_id!=summary['meta']['dataset_id']:raise ValueError('工程与当前数据集不匹配，请先导入工程列出的原文件')
    known={g['domain']+'|'+g['channel'] for g in summary['groups']}
    buses={b.key for b in p.reference.buses}
    if not set(p.bindings)<=known or not set(p.bindings.values())<=buses:raise ValueError('通道绑定引用无效')
    if p.selected_group is not None:
        if p.selected_group not in known:raise ValueError('保存的回放通道不存在')
        g=next(x for x in summary['groups'] if x['domain']+'|'+x['channel']==p.selected_group)
        if p.cursor_s>(g['last_ns']-g['first_ns'])/1e9+1e-6:raise ValueError('保存的回放游标超出范围')
    domains={x['domain']:x for x in summary['domains']}
    for a in p.annotations:
        if a.domain not in domains or a.end_s<a.start_s or a.end_s>domains[a.domain]['span_s']+1e-6:
            raise ValueError('工况标签超出本会话范围或起止顺序错误')
    return p
