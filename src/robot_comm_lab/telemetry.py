"""Read-only dataset candidate, decoded with cantools; no command encoder."""
from functools import lru_cache
from importlib.resources import files
import hashlib
import math
from pathlib import Path
import cantools

PROFILE = 'md3568_dataset_candidate_20261110'
MEANINGS = {0x203:'机器人姿态', 0x204:'底盘', 0x206:'高度与轮速', 0x207:'电池'}
SIGNALS = {
    'pitch_rad':(0x203,'俯仰角','rad'), 'pitch_rate_rad_s':(0x203,'俯仰角速度','rad/s'),
    'linear_vel_m_s':(0x204,'底盘线速度','m/s'), 'angular_vel_rad_s':(0x204,'底盘角速度','rad/s'),
    'height_m':(0x206,'高度','m'), 'left_wheel_rpm':(0x206,'左轮速','rpm'),
    'right_wheel_rpm':(0x206,'右轮速','rpm'), 'battery_voltage_v':(0x207,'电池电压','V'),
    'battery_current_a':(0x207,'电池电流','A'), 'battery_soc_pct':(0x207,'电池SOC','%')}

def dbc_text():
    return files('robot_comm_lab').joinpath('assets/md3568_candidate.dbc').read_text(encoding='utf-8')

def profile_hash():
    return hashlib.sha256((PROFILE + dbc_text()).encode()+Path(__file__).read_bytes()).hexdigest()

@lru_cache(maxsize=1)
def _database():
    return cantools.database.load_string(dbc_text(), database_format='dbc', strict=True)

def decode(can_id: int, data: bytes):
    if can_id not in MEANINGS:
        return {}, 'UNKNOWN_ID'
    if len(data) != 8:
        return {}, 'UNSUPPORTED_LENGTH'
    d = _database().decode_message(can_id, data, decode_choices=False)
    flags = int(d['flags'])
    if can_id in (0x203, 0x206):
        d['protocol_version'] = flags >> 4
    if d['protocol_version'] != 1:
        return {}, 'UNSUPPORTED_PROTOCOL_VERSION'
    if can_id == 0x203:
        d['imu_valid'] = bool(flags & 4)
        if not d['imu_valid']:
            d['pitch_rad'] = d['pitch_rate_rad_s'] = None
    elif can_id == 0x204:
        d.update(balance_enabled=bool(flags & 1), follow_enabled=bool(flags & 2),
                 imu_valid=bool(flags & 4), wheel_valid=bool(flags & 8), forward_state=(flags >> 4) & 3)
        d['forward_state_name'] = {0:'DRIVE',1:'BRAKE',2:'HOLD'}.get(d['forward_state'],'UNKNOWN')
        # Preserve reported chassis values even when wheel_valid is false. That
        # flag's relation to derived estimates needs the firmware specification.
    else:
        spec = [('height_valid','height_m'), ('left_wheel_valid','left_wheel_rpm'),
                ('right_wheel_valid','right_wheel_rpm')] if can_id == 0x206 else [
                ('voltage_valid','battery_voltage_v'), ('current_valid','battery_current_a'),
                ('soc_valid','battery_soc_pct')]
        for bit,(valid,value) in enumerate(spec):
            d[valid] = bool(flags & (1 << bit))
            if not d[valid]: d[value] = None
    return d, 'DATASET_CANDIDATE'

def equivalent(a, b):
    """Compare independent supplied fields, preserving blank vs zero."""
    if a in ('',None) or b in ('',None):
        return a in ('',None) and b in ('',None)
    if type(a) is type(b) and a==b:return True
    if isinstance(a,bool) or isinstance(b,bool):
        return str(a).lower() == str(b).lower()
    try:
        av,bv=float(a),float(b)
        return math.isfinite(av) and math.isfinite(bv) and math.isclose(av,bv,abs_tol=1e-9,rel_tol=1e-10)
    except (TypeError,ValueError):
        return str(a)==str(b)
