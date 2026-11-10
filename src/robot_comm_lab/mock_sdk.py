"""MOCK_ONLY codec, bounded VirtualBus exchange, ownership and TTL gates."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN
from importlib.resources import files
import math
import time
import uuid

import cantools
from can import Message
from can.interfaces.virtual import VirtualBus

class LabError(ValueError):
    def __init__(self, code): self.code=code; super().__init__(code)

@dataclass(frozen=True)
class JointCommand:
    sequence: int
    position: float
    velocity: float
    effort: float
    created_ns: int
    expires_ns: int

class MockCodec:
    def __init__(self, variant='mock_le'):
        if variant not in ('mock_le','mock_be'): raise LabError('UNSUPPORTED_PROTOCOL')
        self.variant=variant
        self.database=cantools.database.load_string(files('robot_comm_lab').joinpath(f'assets/{variant}.dbc').read_text(encoding='utf-8'),database_format='dbc')

    def encode(self, command: JointCommand, feedback=False):
        if type(command.sequence) is not int or not 0<=command.sequence<=65535: raise LabError('INVALID_ARGUMENT')
        values={'sequence':command.sequence}
        for key in ('position','velocity','effort'):
            value=getattr(command,key)
            if type(value) not in (float,int) or not math.isfinite(value): raise LabError('INVALID_ARGUMENT')
            integer=int((Decimal(str(value))/Decimal('0.001')).quantize(Decimal('1'),rounding=ROUND_HALF_EVEN))
            if not -32768<=integer<=32767: raise LabError('INVALID_ARGUMENT')
            values[key]=integer/1000
        return self.database.encode_message('MockFeedback' if feedback else 'MockCommand',values,strict=True)

    def decode(self, arbitration_id, data):
        if arbitration_id not in (257,385): raise LabError('PROTOCOL_MISMATCH')
        if len(data)!=8: raise LabError('INVALID_LENGTH')
        return self.database.decode_message(arbitration_id,data,decode_choices=False)

class VirtualJoint:
    """Single-process mock controller. Feedback mirrors setpoint, not motor dynamics."""
    def __init__(self, variant='mock_le', clock=time.monotonic_ns, lease_ms=500, feedback_timeout_ms=50, command_ttl_ms=20):
        if any(type(v) is not int or v<=0 for v in (lease_ms,feedback_timeout_ms,command_ttl_ms)):
            raise LabError('INVALID_ARGUMENT')
        self.codec=MockCodec(variant); self.clock=clock; self.lease_ns=lease_ms*1_000_000
        self.feedback_timeout_ns=feedback_timeout_ms*1_000_000
        self.command_ttl_ns=command_ttl_ms*1_000_000; self.rejections=[]
        self.state='OFFLINE'; self.owner=None; self.lease_until=0; self.events=[]; self.virtual_tx_count=0
        self.feedback=None; self.last_sequence=None; self.host=None; self.motor=None

    def connect(self):
        if self.state!='OFFLINE': raise LabError('INVALID_STATE')
        channel=f'MOCK_ONLY_{uuid.uuid4()}'
        self.host=VirtualBus(channel=channel,rx_queue_size=16)
        self.motor=VirtualBus(channel=channel,rx_queue_size=16)
        self.state='READY'

    def request_owner(self):
        if self.state=='OFFLINE': raise LabError('INVALID_STATE')
        now=self.clock()
        if self.owner is not None and now<self.lease_until: raise LabError('OWNER_CONFLICT')
        if self.owner is not None:
            self.state='FAULT'; self.owner=None
            raise LabError('LEASE_EXPIRED_RECONNECT_REQUIRED')
        self.owner=str(uuid.uuid4()); self.lease_until=now+self.lease_ns
        return self.owner

    def gate(self, token):
        if token!=self.owner or self.owner is None: self.reject('OWNER_CONFLICT')
        if self.clock()>=self.lease_until:
            self.state='FAULT'; self.reject('LEASE_EXPIRED')

    def reject(self, code):
        self.rejections.append(dict(code=code,time_ns=self.clock(),state=self.state))
        raise LabError(code)

    def arm(self, token, interlock):
        self.gate(token)
        if self.state!='READY': self.reject('INVALID_STATE')
        if interlock is not True: self.reject('INTERLOCK_OPEN')
        self.state='ARMED'

    def _log(self,direction,message):
        self.events.append(dict(index=len(self.events),source='MOCK_ONLY',bus='virtual',direction=direction,
             arbitration_id=message.arbitration_id,extended=False,is_fd=False,data_hex=bytes(message.data).hex(),
             host_monotonic_ns=self.clock(),timestamp_domain='host_monotonic',timestamp_point='application',
             device_timestamp=None,device_timestamp_reason='virtual mock has no device clock'))

    def command(self, cmd, token, timeout_s=0.02, drop_feedback=False):
        self.gate(token)
        if self.state not in ('ARMED','ACTIVE'): self.reject('INTERLOCK_OPEN')
        now=self.clock()
        if type(cmd.created_ns) is not int or type(cmd.expires_ns) is not int or cmd.created_ns>now or not now<cmd.expires_ns:
            self.reject('STALE_COMMAND')
        if not 0<cmd.expires_ns-cmd.created_ns<=self.command_ttl_ns: self.reject('INVALID_TTL')
        if type(timeout_s) not in (float,int) or not math.isfinite(timeout_s) or not 0<timeout_s<=1: self.reject('INVALID_ARGUMENT')
        if self.last_sequence is not None and cmd.sequence != (self.last_sequence+1)%65536:
            self.reject('SEQUENCE_MISMATCH')
        # Explicit virtual limits; never silently use them for a real device.
        if abs(cmd.position)>1 or abs(cmd.velocity)>0.5 or abs(cmd.effort)>1: self.reject('LIMIT_EXCEEDED')
        try: payload=self.codec.encode(cmd)
        except LabError as exc: self.reject(exc.code)
        message=Message(arbitration_id=257,is_extended_id=False,data=payload)
        self.host.send(message,timeout=timeout_s); self.virtual_tx_count+=1; self._log('command',message)
        received=self.motor.recv(timeout=timeout_s)
        if received is None: self.state='FAULT'; raise LabError('TIMEOUT')
        values=self.codec.decode(received.arbitration_id,received.data)
        if not drop_feedback:
            feedback=Message(arbitration_id=385,is_extended_id=False,data=self.codec.encode(cmd,feedback=True))
            self.motor.send(feedback,timeout=timeout_s)
        feedback=self.host.recv(timeout=timeout_s)
        if feedback is None: self.state='FAULT'; raise LabError('TIMEOUT')
        self._log('feedback',feedback)
        self.feedback={'values':self.codec.decode(feedback.arbitration_id,feedback.data),'received_ns':self.clock(),
                       'model':'MOCK setpoint echo; no dynamics'}
        self.last_sequence=cmd.sequence; self.state='ACTIVE'
        return self.feedback

    def get_state(self):
        if self.feedback is None: raise LabError('NO_STATE')
        if self.clock()-self.feedback['received_ns']>self.feedback_timeout_ns: raise LabError('STALE_STATE')
        return self.feedback

    def close(self):
        if self.host is not None: self.host.shutdown()
        if self.motor is not None: self.motor.shutdown()
        self.host=self.motor=None; self.owner=None; self.state='OFFLINE'
        self.feedback=None; self.last_sequence=None

    def __enter__(self): self.connect(); return self
    def __exit__(self,*args): self.close()

def virtual_demo(variant='mock_le',position=0.2,velocity=0.1,effort=0.0,drop_feedback=False):
    with VirtualJoint(variant) as joint:
        token=joint.request_owner(); joint.arm(token,True); now=time.monotonic_ns()
        try:
            feedback=joint.command(JointCommand(1,position,velocity,effort,now,now+20_000_000),token,drop_feedback=drop_feedback)
            error=None
        except LabError as exc:
            error=exc.code; feedback=None
        return dict(protocol=variant,state=joint.state,feedback=feedback,error=error,
            events=joint.events,rejections=joint.rejections,physical_tx_count=0,virtual_tx_count=joint.virtual_tx_count,
            limitation='MOCK_ONLY；命令回显，不模拟电机动力学；VirtualBus不验证线速/仲裁')
