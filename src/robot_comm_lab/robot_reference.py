"""Editable evidence profiles separate from the old fully specified planner."""
from typing import Literal
from pydantic import Field, model_validator
from .config import StrictModel

class ReferenceBus(StrictModel):
    key: str = Field(min_length=1,max_length=100)
    label: str = Field(min_length=1,max_length=100)
    description: str = Field(max_length=1000)
    bitrate: int | None = Field(default=None,gt=0,le=10_000_000)
    bitrate_basis: Literal['unknown','assumed','confirmed'] = 'unknown'
    evidence: str = Field(default='',max_length=2000)

    @model_validator(mode='after')
    def rate_source(self):
        if (self.bitrate is None)!=(self.bitrate_basis=='unknown'):
            raise ValueError('未知速率应留空；有速率时须注明假设或已确认')
        if self.bitrate_basis=='confirmed' and not self.evidence.strip():raise ValueError('确认速率需要填写来源')
        return self

class ReferenceDevice(StrictModel):
    key: str = Field(min_length=1,max_length=100)
    label: str = Field(min_length=1,max_length=100)
    bus: str | None = None
    motor_model: str = Field(default='待确认',max_length=200)
    document_id: str = Field(default='',max_length=100)
    id_basis: str = Field(default='数制及帧ID映射待确认',max_length=200)
    notes: str = Field(default='',max_length=1000)

class RobotReference(StrictModel):
    reference_version: Literal['1.0'] = '1.0'
    title: str = Field(default='公司双轮足机器人',min_length=1,max_length=200)
    upper_computer: str = Field(default='MD3568Li4 / RK3568J',max_length=200)
    lower_computer: str = Field(default='S32K312 / S32K314待核实',max_length=200)
    buses: list[ReferenceBus] = Field(min_length=1,max_length=100)
    devices: list[ReferenceDevice] = Field(min_length=1,max_length=100)
    ethernet_enabled: bool = False
    spi_enabled: bool = False
    notes: list[str] = Field(default_factory=list,max_length=100)

    @model_validator(mode='after')
    def unique_keys(self):
        buses=[x.key for x in self.buses];devices=[x.key for x in self.devices]
        if len(set(buses))!=len(buses) or len(set(devices))!=len(devices):raise ValueError('总线和设备key必须唯一')
        if any(d.bus and d.bus not in buses for d in self.devices):raise ValueError('设备引用了不存在的总线')
        return self

def company_reference():
    return RobotReference(buses=[
        ReferenceBus(key='uplink_can',label='CAN1 · 工控机与通信板',description='图中上行总线；与Linux can1/ASC通道号不自动对应'),
        ReferenceBus(key='joint_imu_can',label='CAN2 · 关节与IMU',description='左右关节电机及IMU共享'),
        ReferenceBus(key='wheel_can',label='CAN3 · 左右轮毂',description='左右轮毂电机共享')],devices=[
        ReferenceDevice(key='joint_left',label='左关节电机',bus='joint_imu_can',document_id='3'),
        ReferenceDevice(key='joint_right',label='右关节电机',bus='joint_imu_can',document_id='2'),
        ReferenceDevice(key='wheel_left',label='左轮毂电机',bus='wheel_can',document_id='97'),
        ReferenceDevice(key='wheel_right',label='右轮毂电机',bus='wheel_can',document_id='98')],notes=[
        '参考公司硬件架构材料第1、2、4至6页。图例100k的适用范围和采集时版本待确认。',
        '通信板型号、完整订货号、实装网口与固件待确认；网口资源不表示已用于上下位机控制。',
        '两个PWM自锁舵机及GPIO/继电器蜗杆电机不计作CAN节点。',
        '图中ID数制未注明；不能与ASC十六进制帧ID直接等同。'])
