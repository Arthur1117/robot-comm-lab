"""Robot communication workbench: visual selection, offline budgets and experiments."""
import copy
import hashlib
import json
from pathlib import Path
import sys

import pandas as pd
import streamlit as st
from pydantic import ValidationError
import yaml

sys.path.insert(0,str(Path(__file__).resolve().parent))
from robot_view import robot_figure
from robot_comm_lab import __version__
from robot_comm_lab.config import ProjectConfig, parse_config, error_report
from robot_comm_lab.workbench import Workspace, template, workspace_report, PARTS
from robot_comm_lab.editor import joint_rows, apply_rows
from robot_comm_lab.network import Ethernet, SpiBudget
from robot_comm_lab.simulation import simulate, SimOptions
from robot_comm_lab.scheduling import screen
from robot_comm_lab.mock_sdk import virtual_demo
from robot_comm_lab.replay import parse_log, jsonl, csv_export
from robot_comm_lab.planning import markdown_report
from capture_workbench import render_capture_workbench

st.set_page_config(page_title='RobotComm Studio',page_icon='🦾',layout='wide')
st.markdown('''<style>
.stApp{background:#f3f6fa} [data-testid="stSidebar"]{background:#101e30;color:#d8e6f5}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] p,[data-testid="stSidebar"] label{color:#d8e6f5}
[data-testid="stSidebar"] button p{color:#13253b!important}
[data-testid="stMetric"]{background:white;padding:16px;border:1px solid #e3eaf2;border-radius:12px}
h1{letter-spacing:-1px} .block-container{padding-top:2rem} button{border-radius:9px!important}
</style>''',unsafe_allow_html=True)
if 'ws' not in st.session_state:
    st.session_state.ws=template().model_dump(); st.session_state.revision=0

def commit(data):
    ws=Workspace.model_validate(data)
    st.session_state.ws=ws.model_dump(); st.session_state.revision+=1
    # Results are tied to their original input; discard them after edits.
    for key in ['sim_result','sim_input','screen_result']:
        st.session_state.pop(key,None)
    return ws

def error(exc):
    if isinstance(exc,ValidationError):
        for row in error_report(exc)['errors']: st.error(f"{row['path']}：{row['message']}")
    else: st.error(str(exc))

with st.sidebar:
    st.title('RC / STUDIO')
    st.caption(f'机器人通信工作台 · {__version__}')
    page=st.radio('工作区',['真实数据 · 双轮足','机器人与参数','容量与链路','时序仿真','虚拟电机与日志','工程与报告'],key='navigation')
    st.divider()
    if page!='真实数据 · 双轮足':
        preset=st.selectbox('参考模型',['26轴六路参考','26轴四路比较','12轴下肢参考'])
        if st.button('载入参考模型',width='stretch'):
            commit(template(preset).model_dump()); st.rerun()
        st.caption('参考模型为可编辑通信示意，不是机器人CAD或动力学模型。载入会替换当前会话，请先导出。')
    st.divider()
    st.markdown('**OFFLINE ONLY**\n\n物理设备接入：未实现\n\nFD 精确模型：未核实')

if page=='真实数据 · 双轮足':
    render_capture_workbench(Path(__file__).resolve().parents[1])
    st.stop()

ws=Workspace.model_validate(st.session_state.ws)
report=workspace_report(ws); can=report['can']
st.title('RobotComm Studio')
st.caption(f'{ws.title}　/　{len(ws.can.joints)} 驱动槽位　/　工作区 #{st.session_state.revision}　/　参数假设，不是硬件实测')
a,b,c,d=st.columns(4)
a.metric('关节 / 总线',f'{len(ws.can.joints)} / {len(ws.can.buses)}')
b.metric('CAN 最忙组上界','未核实' if can['busiest_utilization_upper'] is None else f"{can['busiest_utilization_upper']*100:.2f}%")
c.metric('以太网命令方向',f"{report['ethernet']['directions']['command']['utilization']*100:.4f}%")
d.metric('物理发送','0')

if page=='机器人与参数':
    st.subheader('点击部位，编辑对应驱动与通信参数')
    available=[p for p in PARTS if p in ws.joint_parts.values()]
    if st.session_state.get('selected_part') not in available: st.session_state.selected_part=available[0]
    left,right=st.columns([1,1.4])
    with left:
        selection=st.plotly_chart(robot_figure(ws,st.session_state.selected_part),key='robot_canvas',
            on_select='rerun',selection_mode='points',width='stretch',config={'displayModeBar':False})
        points=selection.selection.points if selection and hasattr(selection,'selection') else []
        if points:
            part=points[-1].get('customdata')
            if part in available and part!=st.session_state.get('last_chart_part'):
                st.session_state.selected_part=part; st.session_state.last_chart_part=part; st.rerun()
        st.caption('部位标记和引线可点击。仅为通信分组示意，形状不参与计算。')
    with right:
        part=st.selectbox('当前部位',available,format_func=lambda p:PARTS[p],key='selected_part')
        rows=joint_rows(ws); subset=[r for r in rows if r['part']==part]
        st.markdown(f'**{PARTS[part]} · {len(subset)} 个驱动槽位**')
        st.caption('周期单位μs，载荷单位B。可增加/删除行；配置ID为MOCK规划ID，真实协议请在高级配置中录入。')
        edited=st.data_editor(subset,num_rows='dynamic',hide_index=True,width='stretch',
            column_config={'part':st.column_config.SelectboxColumn('部位',options=list(PARTS)),
                'bus':st.column_config.SelectboxColumn('总线',options=[b.name for b in ws.can.buses]),
                'command_period_us':'命令周期 μs','feedback_period_us':'反馈周期 μs','command_bytes':'命令 B',
                'feedback_bytes':'反馈 B','frames_per_direction':'每方向帧数','motor_label':'电机型号备注'},
            key=f'joints_{part}_{st.session_state.revision}')
        if st.button('应用部位参数',type='primary'):
            try:
                new_rows=[r for r in rows if r['part']!=part]+list(edited)
                commit(apply_rows(ws,new_rows).model_dump()); st.rerun()
            except Exception as exc: error(exc)
        st.caption('编辑未应用时不改变计算。应用后上方负载立即重算；既有仿真结果清除。')
        joint_names=[j.name for j in ws.can.joints if ws.joint_parts[j.name]==part]
        chosen=st.selectbox('关节限值与标定（只用于配置记录）',joint_names)
        joint=next(j for j in ws.can.joints if j.name==chosen)
        communication=next(r for r in rows if r['name']==chosen)
        with st.form('single_joint_communication'):
            st.markdown('**单轴通信快速编辑**')
            l,r=st.columns(2)
            cp=l.number_input('命令周期 μs',value=communication['command_period_us'],min_value=1,step=100)
            fp=r.number_input('反馈周期 μs',value=communication['feedback_period_us'],min_value=1,step=100)
            cb=l.number_input('命令载荷 B',value=communication['command_bytes'],min_value=0,max_value=8,step=1)
            fb=r.number_input('反馈载荷 B',value=communication['feedback_bytes'],min_value=0,max_value=8,step=1)
            selected_bus=l.selectbox('分配总线',[b.name for b in ws.can.buses],index=[b.name for b in ws.can.buses].index(communication['bus']))
            frame_count=r.number_input('每方向每周期帧数',value=communication['frames_per_direction'],min_value=1,max_value=4,step=1)
            label=st.text_input('电机型号备注（不自动选择协议）',communication['motor_label'])
            if st.form_submit_button('应用单轴通信参数'):
                changed=copy.deepcopy(rows)
                target=next(row for row in changed if row['name']==chosen)
                target.update(command_period_us=cp,feedback_period_us=fp,command_bytes=cb,feedback_bytes=fb,bus=selected_bus,frames_per_direction=frame_count,motor_label=label)
                try: commit(apply_rows(ws,changed).model_dump()); st.rerun()
                except Exception as exc: error(exc)
        with st.form('limits'):
            l,r=st.columns(2)
            pmin=l.number_input('位置下限 rad',value=joint.joint_limits.position_min_rad)
            pmax=r.number_input('位置上限 rad',value=joint.joint_limits.position_max_rad)
            vmax=l.number_input('速度上限 rad/s',value=joint.joint_limits.velocity_max_rad_s,min_value=0.001)
            tmax=r.number_input('力矩上限 Nm',value=joint.joint_limits.torque_max_Nm,min_value=0.001)
            zero=l.number_input('零偏 rad',value=joint.zero_offset_rad)
            direction=r.selectbox('方向',[-1,1],index=0 if joint.joint_direction==-1 else 1)
            if st.form_submit_button('保存限值和标定'):
                data=ws.model_dump(); j=next(j for j in data['can']['joints'] if j['name']==chosen)
                j.update(zero_offset_rad=zero,joint_direction=direction,joint_limits=dict(position_min_rad=pmin,position_max_rad=pmax,velocity_max_rad_s=vmax,torque_max_Nm=tmax))
                try: commit(data); st.rerun()
                except Exception as exc: error(exc)
    st.divider()
    with st.expander('全身驱动表 / 增加新的部位或驱动'):
        full=st.data_editor(joint_rows(ws),num_rows='dynamic',key=f'full_{st.session_state.revision}',hide_index=True)
        if st.button('应用全身驱动表'):
            try: commit(apply_rows(ws,list(full)).model_dump()); st.rerun()
            except Exception as exc: error(exc)

elif page=='容量与链路':
    with st.expander('通信拓扑示意：上下位机、Ethernet、板内桥接与各总线'):
        quoted=lambda x:json.dumps(str(x),ensure_ascii=False)
        dot=['digraph G {rankdir=LR; node [shape=box,style="rounded,filled",fillcolor="#eaf2fb",fontname="Microsoft YaHei"];',
             f'upper[label={quoted(ws.upper_computer)}]; lower[label={quoted(ws.lower_computer)}];',
             f'upper -> lower [label={quoted(str(ws.ethernet.bitrate//1000000)+" Mbit/s UDP/IPv4") }];']
        for index,bus in enumerate(ws.can.buses):
            count=sum(j.bus==bus.name for j in ws.can.joints)
            dot.extend([f'b{index}[label={quoted(bus.name+" / "+str(count)+"轴")}];',f'lower -> b{index} [label="CAN"];'])
        st.graphviz_chart('\n'.join(dot+['}']),width='stretch')
        st.caption('逻辑拓扑示意，板内共享 SPI 的详细占用另见 SPI 页；不表示实际板卡已实装这些控制器。')
    tabs=st.tabs(['CAN 总线','上下位机 Ethernet','板内 SPI','保守调度筛查'])
    with tabs[0]:
        st.subheader('现有分组的长期容量')
        rows=[dict(总线=b['name'],关节=b['joint_count'],业务流=b['stream_count'],
            下界百分比=None if b['utilization_lower'] is None else round(b['utilization_lower']*100,4),
            上界百分比=None if b['utilization_upper'] is None else round(b['utilization_upper']*100,4),
            预算余量=None if b['margin_upper_budget'] is None else round(b['margin_upper_budget']*100,4),状态=b['capacity_status']) for b in can['buses']]
        st.dataframe(rows,hide_index=True,width='stretch')
        if can['status']=='COMPLETE_ESTIMATE': st.bar_chart(rows,x='总线',y=['下界百分比','上界百分比'],stack=False)
        else: st.warning('INCOMPLETE_MODEL：FD/时长来源未核实，未知项不当作零。')
        st.warning('容量预算通过不代表截止期或硬件通过。下界与上界都是结构范围，不是逐帧精确重建。')
        with st.expander('总线参数表（可增加总线，删除仍有引用的总线会拒绝）'):
            buses=st.data_editor([b.model_dump() for b in ws.can.buses],num_rows='dynamic',key=f'buses_{st.session_state.revision}',hide_index=True)
            target=st.number_input('规划负载目标',value=ws.can.analysis.planning_load_target,min_value=0.01,max_value=1.0)
            if st.button('应用总线参数'):
                data=ws.model_dump(); data['can']['buses']=list(buses); data['can']['analysis']['planning_load_target']=target
                try: commit(data); st.rerun()
                except Exception as exc: error(exc)
        with st.expander('逐流计算 / IFS / 精确分数'):
            st.json(can)
        with st.expander('发送节点队列（priority/fifo、容量、邮箱假设）'):
            nodes=st.data_editor([n.model_dump() for n in ws.can.nodes],hide_index=True,key=f'nodes_{st.session_state.revision}')
            if st.button('应用节点队列参数'):
                data=ws.model_dump(); data['can']['nodes']=list(nodes)
                try: commit(data); st.rerun()
                except Exception as exc: error(exc)
    with tabs[1]:
        st.subheader('上位机 → Ethernet → 下位机 → CAN')
        st.caption('普通全双工 UDP/IPv4 模型；EtherCAT、TSN 和 TCP 不套用此模型。每方向独立预算，支持应用层自动分包。')
        with st.form('ethernet'):
            upper=st.text_input('上位机',ws.upper_computer); lower=st.text_input('下位机',ws.lower_computer)
            values={}
            names={'bitrate':'以太网速率 bit/s','command_bytes_per_joint':'每轴命令 B','state_bytes_per_joint':'每轴状态 B',
                'application_header_bytes':'每包应用头 B','period_us':'以太网包周期 μs','hops':'同速率存储转发跳数',
                'processing_budget_us':'处理预算 μs（用户假设）','packing_budget_us':'凑包预算 μs（用户假设）'}
            for key,label in names.items(): values[key]=st.number_input(label,value=getattr(ws.ethernet,key),min_value=0 if key in ('application_header_bytes','processing_budget_us','packing_budget_us') else 1,step=1)
            values['vlan']=st.checkbox('包含 VLAN 标签',ws.ethernet.vlan)
            values['tagged_min_frame_bytes']=st.selectbox('VLAN 短包最小 MAC 帧 B（按设备选择，默认68保守）',[64,68],index=0 if ws.ethernet.tagged_min_frame_bytes==64 else 1)
            known=st.checkbox('已知排队预算（否则端到端预算为空）',ws.ethernet.queue_budget_us is not None)
            queue=st.number_input('排队预算 μs（整条路径，用户假设）',value=ws.ethernet.queue_budget_us or 0,min_value=0,step=1)
            if st.form_submit_button('应用链路参数'):
                values['queue_budget_us']=queue if known else None
                try:
                    data=ws.model_dump(); data.update(upper_computer=upper,lower_computer=lower,ethernet=Ethernet(**values).model_dump()); commit(data); st.rerun()
                except Exception as exc: error(exc)
        st.json(report['ethernet'])
    with tabs[2]:
        st.caption('SPI 与 CAN 是两段不同的资源。每 CAN 帧综合 SPI 字节数为待测假设，可包含驱动读写/TEF开销。')
        text=st.text_area('SPI 分组 JSON',json.dumps([s.model_dump() for s in ws.spi_groups],ensure_ascii=False,indent=2),height=230,key=f'spi_{st.session_state.revision}')
        if st.button('应用 SPI 参数'):
            try:
                data=ws.model_dump(); data['spi_groups']=[SpiBudget.model_validate(g).model_dump() for g in json.loads(text)]; commit(data); st.rerun()
            except Exception as exc: error(exc)
        st.dataframe(report['spi'],hide_index=True,width='stretch')
    with tabs[3]:
        st.warning('仅任务书 §7.3 的整体忙期充分条件；不是完整修正 RTA，也不是实际设备保证。')
        if st.button('运行保守筛查'): st.session_state.screen_result=screen(ws.can)
        if 'screen_result' in st.session_state: st.json(st.session_state.screen_result)

elif page=='时序仿真':
    st.subheader('有限队列与非抢占仲裁 · SimPy')
    st.caption('观察值与解析上界分开。模拟采用经典帧服务上界；未知邮箱/USB/电气行为不补成真实数据。')
    with st.form('simulation'):
        a,b,c=st.columns(3)
        duration=a.number_input('仿真窗口 ms',min_value=1,max_value=10000,value=200,step=50)
        seed=b.number_input('随机种子',min_value=0,value=1,step=1)
        drop=c.number_input('合成失败概率',min_value=0.0,max_value=1.0,value=0.0,step=0.01)
        a,b=st.columns(2)
        retries=a.number_input('合成重试上限',min_value=0,max_value=3,value=0,step=1)
        extra=b.number_input('每次额外服务时间 μs（假设）',min_value=0,max_value=100000,value=0,step=10)
        if st.form_submit_button('运行离线仿真',type='primary'):
            options=SimOptions(duration_ms=duration,seed=seed,drop_probability=drop,max_retries=retries,extra_service_us=extra)
            st.session_state.sim_result=simulate(ws.can,options); st.session_state.sim_input=report['workspace_hash']
    if 'sim_result' in st.session_state:
        result=st.session_state.sim_result
        st.write('状态：',result['status']); st.json(result['metrics'])
        if result['events']:
            events=pd.DataFrame(result['events'])
            complete=events[events['completion_ns'].notna()].copy()
            if not complete.empty:
                complete['response_ms']=complete['response_ns']/1e6
                st.line_chart(complete,x='release_ns',y='response_ms',color='bus')
            st.dataframe(events,hide_index=True,width='stretch')
            st.download_button('下载事件 CSV',events.to_csv(index=False),file_name='simulation_events.csv',mime='text/csv')
        bundle=dict(input_config=ws.can.model_dump(),workspace_hash=st.session_state.sim_input,result=result)
        st.download_button('下载仿真 JSON',json.dumps(bundle,ensure_ascii=False,indent=2),file_name='simulation.json',mime='application/json')
        st.caption('末端排队/在途记录保留；deadline_misses 包含观察到的晚到或已超期积压。QUEUE_FULL 单独计数。')
        with st.expander('模型假设与未建模项'): st.json({k:v for k,v in result.items() if k!='events'})

elif page=='虚拟电机与日志':
    st.subheader('MOCK_ONLY SDK 与只读日志')
    st.warning('虚拟电机回显设定值，不模拟动力学。页面只触发一次有界虚拟事务，不承担周期收发。')
    with st.form('virtual'):
        variant=st.selectbox('虚构协议',['mock_le','mock_be'])
        a,b,c=st.columns(3)
        position=a.number_input('虚拟位置 rad',min_value=-1.0,max_value=1.0,value=0.2)
        velocity=b.number_input('虚拟速度 rad/s',min_value=-0.5,max_value=0.5,value=0.1)
        effort=c.number_input('虚拟力矩 Nm',min_value=-1.0,max_value=1.0,value=0.0)
        drop=st.checkbox('丢弃反馈（验证超时）')
        if st.form_submit_button('执行一次虚拟事务'):
            st.session_state.virtual_result=virtual_demo(variant,position,velocity,effort,drop)
    if 'virtual_result' in st.session_state:
        result=st.session_state.virtual_result
        st.json({k:v for k,v in result.items() if k!='events'})
        st.dataframe(result['events'],hide_index=True,width='stretch')
        st.download_button('下载原始 JSONL',jsonl(result['events']),file_name='MOCK_frames.jsonl',mime='text/plain')
        st.download_button('下载帧 CSV',csv_export(result['events']),file_name='MOCK_frames.csv',mime='text/csv')
    st.divider(); st.subheader('只读回放 / 逐帧解码')
    log=st.file_uploader('上传本软件的 MOCK JSONL（最大1MB）',type=['jsonl'],max_upload_size=1)
    replay_variant=st.selectbox('日志编码协议',['mock_le','mock_be'],key='replay_variant')
    if log:
        try:
            frames=parse_log(log.getvalue().decode('utf-8-sig'),replay_variant)
            st.dataframe(frames,hide_index=True)
            if frames:
                index=st.slider('逐帧查看',0,len(frames)-1,0) if len(frames)>1 else 0
                st.json(frames[index])
            st.info('只读解码完成。回放不持有任何物理发送句柄，也不会重发日志。')
        except Exception as exc: error(exc)

else:
    st.subheader('保存工程、来源与完整报告')
    st.write('工程包含：关节部位/型号备注、CAN配置、上下位机名称、Ethernet、SPI及参数假设。')
    a,b=st.columns(2)
    a.download_button('导出完整工程 JSON',ws.model_dump_json(indent=2),file_name='robot_workspace.json',mime='application/json')
    b.download_button('导出联合计算报告 JSON',json.dumps(report,ensure_ascii=False,indent=2),file_name='robot_report.json',mime='application/json')
    st.download_button('导出经典 CAN 报告 Markdown',markdown_report(can),file_name='can_report.md',mime='text/markdown')
    uploaded=st.file_uploader('导入完整工程 JSON（最大1MB）',type=['json'],max_upload_size=1)
    if uploaded and st.button('验证并载入工程'):
        try: commit(json.loads(uploaded.getvalue().decode('utf-8-sig'))); st.rerun()
        except Exception as exc: error(exc)
    st.write('工作区 SHA-256：',report['workspace_hash'])
    st.json(ws.notes)
    with st.expander('高级 CAN YAML（支持自定义帧 ID、抖动、相位、FIFO、FD 配置等）'):
        raw=st.text_area('高级配置',yaml.safe_dump(ws.can.model_dump(),allow_unicode=True,sort_keys=False),height=400,key=f'advanced_{st.session_state.revision}')
        if st.button('验证并应用高级配置'):
            try:
                cfg=parse_config(raw); data=ws.model_dump(); data['can']=cfg.model_dump()
                data['joint_parts']={j.name:ws.joint_parts.get(j.name,'left_leg') for j in cfg.joints}
                data['motor_labels']={k:v for k,v in ws.motor_labels.items() if k in data['joint_parts']}
                data['spi_groups']=[]
                commit(data); st.rerun()
            except Exception as exc: error(exc)
    st.info('范围：离线通信规划、帧级仿真、MOCK SDK验证。FD精确模型/完整RTA/硬件/整机动力学未完成；不把这些合并为一个绿色验收。')
    manual=Path(__file__).resolve().parents[1]/'output/pdf/机器人通信工作台_操作手册.pdf'
    if manual.exists(): st.download_button('下载 PDF 操作手册',manual.read_bytes(),file_name=manual.name,mime='application/pdf')
