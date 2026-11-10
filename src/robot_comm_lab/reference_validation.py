"""Compare an explicitly aligned, independent service-demand reference."""
from typing import Literal
from pydantic import Field
from .config import StrictModel
from .validation import content_budget


class ReferenceMeasurement(StrictModel):
    version: Literal['service-reference-v2'] = 'service-reference-v2'
    dataset_id: str = Field(min_length=1,max_length=100)
    domain: str = Field(min_length=1,max_length=1000)
    channel: str = Field(min_length=1,max_length=100)
    start_s: float = Field(ge=0,allow_inf_nan=False)
    end_s: float = Field(gt=0,allow_inf_nan=False)
    bitrate: int = Field(ge=1,le=10_000_000,strict=True)
    metric: Literal['normal_frame_service_including_ifs'] = 'normal_frame_service_including_ifs'
    measured_percent: float | None = Field(default=None,ge=0,le=100,allow_inf_nan=False)
    uncertainty_pp: float | None = Field(default=None,ge=0,le=100,allow_inf_nan=False)
    source_kind: Literal['independent_instrument','same_log_derived','synthetic_test'] = 'independent_instrument'
    instrument: str = Field(default='',max_length=2000)
    evidence: str = Field(default='',max_length=8000)
    uncertainty_includes_alignment_and_boundary: bool = False
    same_clock_window_verified: bool = False
    full_unfiltered_capture_verified: bool = False
    bitrate_verified: bool = False
    normal_frames_only_verified: bool = False
    ifs_definition_verified: bool = False
    frame_timestamp_assignment_verified: bool = False
    frame_format_verified: bool = False


def reference_template(dataset_id, domain, channel, start_s, end_s, bitrate=1_000_000):
    return ReferenceMeasurement(dataset_id=dataset_id, domain=domain, channel=channel,
        start_s=start_s,end_s=end_s,bitrate=bitrate).model_dump()


def compare_reference(path, reference):
    ref = ReferenceMeasurement.model_validate(reference)
    if ref.end_s<=ref.start_s:
        raise ValueError('参照窗口结束必须大于开始')
    model = content_budget(path,ref.domain,ref.channel,ref.start_s,ref.end_s,ref.bitrate)
    if model['window']['dataset_id'] != ref.dataset_id:
        raise ValueError('参照数据集ID不匹配')
    reasons=[]
    if ref.measured_percent is None:reasons.append('缺少独立实测值')
    if ref.uncertainty_pp is None:reasons.append('缺少不确定度（百分点）')
    if ref.source_kind!='independent_instrument':reasons.append('来源不是独立仪器')
    if not ref.instrument.strip() or not ref.evidence.strip():reasons.append('缺少仪器及测量依据')
    for key in ('uncertainty_includes_alignment_and_boundary','same_clock_window_verified',
        'full_unfiltered_capture_verified','bitrate_verified','normal_frames_only_verified',
        'ifs_definition_verified','frame_timestamp_assignment_verified','frame_format_verified'):
        if not getattr(ref,key):reasons.append('尚未确认：'+key)
    if model['window']['coverage']=='SAMPLED_RECORDS_ONLY':reasons.append('采样记录不能检验完整总线需求')
    if model['window']['unsupported_source_events']:reasons.append('源文件含未建模事件')
    if model['status']!='NORMAL_FRAME_DIGITAL_MODEL':reasons.append('帧格式不完整或空窗口')
    prediction=model['recorded_service_percent']
    delta=prediction-ref.measured_percent if prediction is not None and ref.measured_percent is not None else None
    verdict='NOT_ELIGIBLE' if reasons else ('AGREES_WITH_DECLARED_REFERENCE' if abs(delta)<=ref.uncertainty_pp else 'DISAGREES_WITH_DECLARED_REFERENCE')
    return dict(version='service-reference-comparison-v2',reference=ref.model_dump(),model=model,
        predicted_percent=prediction,difference_pp=delta,
        relative_error_pct=100*delta/ref.measured_percent if delta is not None and ref.measured_percent else None,
        verdict=verdict,ineligibility_reasons=reasons,physical_validation=False,
        conclusion_scope='仅此时间窗口内正常帧服务需求与用户声明的独立参照一致性；不证明端到端时延或电机精度',
        trust='测量条件由用户声明；软件不自动认证仪器、标定或采集完整性')
