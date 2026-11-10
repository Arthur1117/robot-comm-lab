"""Real capture workbench. File reads and replay only; no transport objects."""
import hashlib
import json
import math
from pathlib import Path
import time
import uuid

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from robot_comm_lab.capture import build_capture, digest
from robot_comm_lab.capture_analysis import (summarize, metadata, snapshot, signal_series,
    frame_page, source_record, demand_budget, export_report, markdown_capture_report)
from robot_comm_lab.capture_project import CaptureProject, validate_project
from robot_comm_lab.robot_reference import RobotReference
from robot_comm_lab.telemetry import SIGNALS, MEANINGS, PROFILE
from capture_view import wheelleg_figure, PARTS, PART_SIGNALS
from validation_workbench import render_validation

@st.cache_data(show_spinner=False,max_entries=8)
def _summary(path,stamp):
    return summarize(path)

@st.cache_data(show_spinner=False,max_entries=64)
def _series(path,stamp,domain,channel,signal,start,end):
    return signal_series(path,domain,channel,signal,start,end)

def _activate(path):
    s=_summary(str(path),path.stat().st_mtime_ns)
    st.session_state.real_capture_path=str(path)
    st.session_state.real_project=CaptureProject(dataset_id=s['meta']['dataset_id']).model_dump()
    st.session_state.real_playing=False
    st.session_state.real_cursor=0.0
    st.session_state.real_group=None
    st.session_state.real_part='body'
    st.session_state.pop('real_export',None)

def _store_upload(upload,root):
    directory=root/'data/uploads';directory.mkdir(parents=True,exist_ok=True)
    suffix=Path(upload.name).suffix.lower()
    if suffix not in ('.asc','.csv'):raise ValueError('请选择ASC或CSV')
    temp=directory/(uuid.uuid4().hex+'.upload');h=hashlib.sha256();count=0
    try:
        upload.seek(0)
        with temp.open('wb') as f:
            for chunk in iter(lambda:upload.read(1024*1024),b''):
                count+=len(chunk)
                if count>250*1024*1024:raise ValueError('单文件上限250MiB')
                h.update(chunk);f.write(chunk)
        target=directory/(h.hexdigest()+suffix)
        if target.exists():temp.unlink()
        else:temp.replace(target)
        return target
    except BaseException:
        temp.unlink(missing_ok=True);raise

def _number(value):
    return '—' if value is None else f'{value:.3f}'

def render_capture_workbench(root):
    root=Path(root)
    st.title('真实数据 · 双轮足')
    st.caption('机器人状态回放、原始报文与通信计算对照。物理发送为0。')
    with st.expander('打开采集记录',expanded='real_capture_path' not in st.session_state):
        st.write('同一次采集的两份CSV请一起导入。同名文件可同时保留；不同时间域不会自动拼接。')
        examples_path=root/'configs/capture_examples.json'
        examples=json.loads(examples_path.read_text(encoding='utf-8')) if examples_path.exists() else []
        cols=st.columns(2)
        for index,example in enumerate(examples):
            title='打开公司状态记录' if example['key']=='telemetry' else '打开原始CAN记录'
            if cols[index%2].button(title,key='example_'+example['key'],width='stretch'):
                try:
                    paths=[]
                    for item in example['files']:
                        path=(root/item['path']).resolve()
                        if not path.is_relative_to(root.resolve()) or not path.is_file():raise ValueError('工作目录缺少原始数据副本，请上传对应文件')
                        if digest(path)!=item['sha256']:raise ValueError('示例源文件hash发生改变')
                        paths.append(path)
                    with st.spinner('建立或读取本地索引…'):
                        db=build_capture(paths,root/'data/sessions',display_names=[x['name'] for x in example['files']]);_activate(db)
                    st.rerun()
                except Exception as exc:st.error(str(exc))
        uploads=st.file_uploader('上传ASC或MD3568 CSV，可多选',type=['asc','csv'],accept_multiple_files=True,max_upload_size=250,key='real_upload')
        if st.button('导入上传文件',disabled=not uploads,key='import_real_upload'):
            try:
                with st.spinner('分批解析并保存本地索引…'):
                    paths=[_store_upload(x,root) for x in uploads]
                    _activate(build_capture(paths,root/'data/sessions',display_names=[x.name for x in uploads]))
                st.rerun()
            except Exception as exc:st.error(str(exc))
        saved={}
        for path in sorted((root/'data/sessions').glob('*.sqlite')):
            try:
                m=metadata(path); saved[str(path)]=f"{m['meta']['record_count']:,}条 · {m['sources'][0]['name']} · {path.stem[:6]}"
            except (ValueError,KeyError):continue
        if saved:
            chosen=st.selectbox('本地已有数据集',list(saved),format_func=saved.get,key='saved_real_dataset')
            if st.button('打开所选数据集'):_activate(Path(chosen));st.rerun()
        st.caption('打开其他数据集会重置当前未导出的回放工程。数据副本和索引保存在本工作文件夹的data目录。')
    if 'real_capture_path' not in st.session_state:
        st.info('先打开公司记录或上传文件，即可查看真实曲线与双轮足回放。')
        st.plotly_chart(wheelleg_figure({},'body'),width='stretch',config={'displayModeBar':False})
        st.caption('公司参考：工控机与通信板CAN1；关节＋IMU CAN2；轮毂CAN3。实际速率和日志通道绑定待确认。')
        return
    path=Path(st.session_state.real_capture_path);stamp=path.stat().st_mtime_ns
    summary=_summary(str(path),stamp)
    pending=st.session_state.pop('pending_real_project',None)
    if pending is not None:
        restored=validate_project(pending,summary)
        st.session_state.real_project=restored.model_dump()
        st.session_state.real_group=restored.selected_group
        st.session_state.last_real_group=restored.selected_group
        st.session_state.real_cursor=restored.cursor_s
        st.session_state.real_part=restored.selected_part
        st.session_state.real_playing=False
    project=validate_project(st.session_state.real_project,summary)
    a,b,c,d=st.columns(4)
    a.metric('记录',f"{summary['meta']['record_count']:,}")
    b.metric('源文件',len(summary['sources']))
    c.metric('独立时间域',len(summary['domains']))
    d.metric('解码比较差异',sum(summary['comparison_mismatches'].values()))
    if summary['comparison_mismatches']:st.warning('发现字段不一致，请在质量检查中查看；原始记录已保留。')
    if summary['unsupported_events']:st.warning(f"有{summary['unsupported_events']}行事件尚不支持，完整性未确认，请查看质量检查。")
    names={x['sid']:x['name'] for x in summary['sources']}
    groups=summary['groups'];group_keys=[g['domain']+'|'+g['channel'] for g in groups]
    labels={}
    for g,k in zip(groups,group_keys):
        source=next((x['name'] for x in summary['sources'] if x['kind']=='csv'),'网关状态') if g['domain'].startswith('gateway:') else names.get(g['domain'].split(':')[1],'ASC')
        labels[k]=f"{source} / {g['channel']} / {g['records']:,}条"
    if st.session_state.get('real_group') not in group_keys:st.session_state.real_group=group_keys[0]
    group_key=st.selectbox('时间域与采集通道',group_keys,format_func=labels.get,key='real_group')
    g=groups[group_keys.index(group_key)];span=(g['last_ns']-g['first_ns'])/1e9
    old_group=st.session_state.get('last_real_group')
    if old_group!=group_key:
        st.session_state.real_cursor=0.0;st.session_state.real_playing=False;st.session_state.last_real_group=group_key
    tabs=st.tabs(['机器人回放','周期与质量','通信计算对照','原始报文','机器人与链路参数','工况与导出','仿真校验'])
    with tabs[0]:
        st.caption('仅回放文件，日志中的Tx也不会发到设备。网关数据最高每ID 10Hz；图中不补造关节角、转矩或三轴姿态。')
        ca,cb,cc,cd=st.columns([1,1,1,2])
        if ca.button('播放',disabled=span<=0):
            st.session_state.real_playing=True;st.session_state.real_tick=time.monotonic();st.rerun()
        if cb.button('暂停'):
            st.session_state.real_playing=False;st.rerun()
        if cc.button('回到开始'):
            st.session_state.real_cursor=0.0;st.session_state.real_playing=False;st.rerun()
        speed=cd.selectbox('回放速度',[.25,1.0,2.0,5.0,10.0],index=1,format_func=lambda x:f'{x:g}倍',key='real_speed')
        window=st.number_input('曲线显示窗口 s',min_value=5,max_value=600,value=30,step=5,key='real_window')

        @st.fragment(run_every=.25 if st.session_state.get('real_playing') else None)
        def replay_panel():
            now=time.monotonic()
            if st.session_state.get('real_playing'):
                previous=st.session_state.get('real_tick',now)
                st.session_state.real_cursor=min(span,st.session_state.real_cursor+max(0,now-previous)*speed)
                st.session_state.real_tick=now
                if st.session_state.real_cursor>=span:
                    st.session_state.real_playing=False;st.rerun()
            if span>0:
                cursor=st.slider('记录时间 s',0.0,float(span),step=min(.1,float(span)),key='real_cursor')
            else:cursor=0.0;st.info('当前时间域只有一个时刻，显示静态记录。')
            t=g['first_ns']+round(cursor*1e9)
            states=snapshot(path,g['domain'],g['channel'],t,project.stale_ms)
            left,right=st.columns([1,1.25])
            selected=st.session_state.get('real_part','body')
            with left:
                def choose_robot_part():
                    event=st.session_state.get('real_robot_plot',{})
                    points=event.get('selection',{}).get('points',[])
                    if points and points[-1].get('customdata') in PARTS:
                        st.session_state.real_part=points[-1]['customdata']
                st.plotly_chart(wheelleg_figure(states,selected),key='real_robot_plot',on_select=choose_robot_part,selection_mode='points',
                    width='stretch',config={'displayModeBar':False})
                selected=st.selectbox('查看部位',list(PARTS),format_func=PARTS.get,key='real_part')
                if selected.startswith('joint_'):st.info('当前没有真实关节角或转矩反馈；这里只显示设备档案及关联高度。')
                if selected=='network':
                    st.graphviz_chart('digraph G {rankdir=LR;node[shape=box];upper[label="MD3568 工控机"];lower[label="通信板 型号待确认"];joint[label="左右关节 + IMU"];wheel[label="左右轮毂"];upper->lower[label="图中CAN1"];lower->joint[label="图中CAN2"];lower->wheel[label="图中CAN3"];}')
                    st.caption('此图为公司参考，采集通道尚未自动绑定。PWM/GPIO执行器不计入CAN。')
                for device in project.reference.devices:
                    if device.key==selected:
                        with st.expander('设备档案'):
                            st.write('设备：'+device.label)
                            st.write('型号：'+device.motor_model)
                            st.write('资料ID：'+device.document_id+'；'+device.id_basis)
                            st.caption('型号和总线分配可在“机器人与链路参数”编辑。')
            with right:
                fields=PART_SIGNALS[selected]
                for field in fields:
                    ident,label,unit=SIGNALS[field];state=states[ident]
                    value=state['decoded'].get(field)
                    if state['state']!='OBSERVED':value=None
                    st.metric(label+f' ({unit})',_number(value))
                    status={'OBSERVED':'已观察','STALE':'已过期','NOT_YET_OBSERVED':'尚无记录'}[state['state']]
                    age=f" · 距记录{state['age_ms']:.1f}ms" if 'age_ms' in state else ''
                    st.caption(f'0x{ident:X} · {status}{age}'+(' · 数值无效或未解码' if value is None and status=='已观察' else ''))
                if fields and span>0:
                    start=max(0,min(cursor-window/2,span-window));end=min(span,start+window)
                    fig=make_subplots(rows=len(fields),cols=1,shared_xaxes=True,vertical_spacing=.12)
                    for index,field in enumerate(fields,1):
                        rows=_series(str(path),stamp,g['domain'],g['channel'],field,g['first_ns']+round(start*1e9),g['first_ns']+round(end*1e9))
                        x=[];y=[];last=None
                        for p in rows:
                            if last is not None and p['t_ns']-last>project.stale_ms*1_000_000:
                                x.append((p['t_ns']-g['first_ns'])/1e9);y.append(None)
                            x.append((p['t_ns']-g['first_ns'])/1e9);y.append(p['value']);last=p['t_ns']
                        fig.add_trace(go.Scatter(x=x,y=y,mode='lines',connectgaps=False,name=SIGNALS[field][1],line=dict(color='#168b92'),
                            hovertemplate='%{x:.3f}s / %{y:.4f}<extra></extra>'),row=index,col=1)
                        fig.update_yaxes(title_text=SIGNALS[field][2],row=index,col=1)
                    fig.add_vline(x=cursor,line_dash='dash',line_color='#e37d38')
                    fig.update_layout(height=max(270,185*len(fields)),showlegend=True,margin=dict(l=10,r=10,t=45,b=45),
                        legend=dict(orientation='h',y=1.15,x=0),uirevision=group_key+selected)
                    fig.update_xaxes(title_text='会话相对时间 s',row=len(fields),col=1)
                    st.plotly_chart(fig,width='stretch',key='real_signal_plot')
                    st.caption('曲线按窗口保留极值与无效点；统计使用全量记录。过期空档不连线。')
                relevant={SIGNALS[x][0] for x in fields}
                for ident in sorted(relevant):
                    state=states[ident]
                    with st.expander(f'查看0x{ident:X}当前记录与来源'):
                        st.json(state)
                        if 'fid' in state:st.json(source_record(path,state['fid']))
            current=dict(st.session_state.real_project)
            current.update(selected_group=group_key,cursor_s=cursor,selected_part=selected)
            st.session_state.real_project=current
        replay_panel()
    with tabs[1]:
        st.subheader('观测周期与数据质量')
        rows=[]
        for s in summary['streams']:
            if s['domain']!=g['domain'] or s['channel']!=g['channel']:continue
            p=s['interval_ms'] or {}
            rows.append(dict(ID=s['can_id_hex'],用途=s['meaning'],记录=s['records'],平均记录频率_Hz=s['observed_hz'],
                间隔中位数_ms=p.get('median'),间隔P99_ms=p.get('p99'),最大间隔_ms=p.get('max'),采样上限_Hz=str(s['sampling_hz'])))
        st.dataframe(rows,hide_index=True,width='stretch')
        st.info('这些是记录后的间隔。采样上限、有效位与数据缺口需要一起看；MCU序号跳跃不直接等于丢包。')
        a,b=st.columns(2)
        a.write('无效标记计数（整个数据集）');a.dataframe([dict(字段=k,记录=v) for k,v in summary['invalid_flags'].items()],hide_index=True)
        b.write('解码比较差异（整个数据集）');b.json(summary['comparison_mismatches'] or {'结果':'未发现不一致；只证明内部自洽'})
        st.write('日历时钟偏移突变（不作为网络延迟）')
        st.dataframe(summary['wall_clock_events'],hide_index=True,width='stretch')
        st.caption(f"日历时间差为负的记录：{summary['negative_wall_differences']:,}；单向时延未计算。")
        with st.expander('序号完整性、来源、未支持事件和完整统计'):st.json(summary)
    with tabs[2]:
        st.subheader('录得流量与结构计算')
        labels_bus={'':'未绑定 · 不推断实物接线',**{b.key:b.label for b in project.reference.buses}}
        selected_bus=project.bindings.get(group_key,'')
        binding=st.selectbox('当前采集通道对应的逻辑总线',list(labels_bus),index=list(labels_bus).index(selected_bus),format_func=labels_bus.get,key='binding_'+group_key)
        if binding!=selected_bus:
            data=project.model_dump()
            if binding:data['bindings'][group_key]=binding
            else:data['bindings'].pop(group_key,None)
            st.session_state.real_project=validate_project(data,summary).model_dump();project=validate_project(data,summary)
        bus=next((b for b in project.reference.buses if b.key==binding),None)
        assumption=st.checkbox('仅为计算假设：把缺少帧标志的CSV视为标准经典数据帧',value=project.standard_classic_assumption)
        if assumption!=project.standard_classic_assumption:
            project.standard_classic_assumption=assumption;st.session_state.real_project=project.model_dump()
        budget=demand_budget(path,g['domain'],g['channel'],bus.bitrate if bus else None,
            bus.bitrate_basis if bus and bus.bitrate else 'assumed',assumption)
        a,b=st.columns(2)
        a.metric('录得位需求下界 bit/s',_number(budget['equivalent_bps'][0] if budget['equivalent_bps'] else None))
        b.metric('录得位需求上界 bit/s',_number(budget['equivalent_bps'][1] if budget['equivalent_bps'] else None))
        if budget['recorded_demand_percent']:
            st.write(f"按{budget['bitrate']:,}bit/s（{'用户假设' if budget['bitrate_basis']=='assumed' else '用户确认，有来源记录'}）折算："
                f"{budget['recorded_demand_percent'][0]:.4f}%–{budget['recorded_demand_percent'][1]:.4f}%")
        else:st.info('缺少已选速率或帧格式时，不输出利用率。可在机器人与链路参数中录入带来源的速率。')
        st.warning('这里是录得报文的结构需求预算，不是硬件实测总线利用率。采样CSV不能代表完整流量；不同CAN通道不能相加当成单路负载。')
        st.json(budget)
    with tabs[3]:
        st.subheader('原始报文与源行追溯')
        if span>0:
            selected_range=st.slider('报文查询范围 s',0.0,float(span),(0.0,min(30.0,float(span))),key='frame_range_'+group_key)
        else:selected_range=(0.0,0.0)
        offset=st.number_input('跳过记录数（分页）',min_value=0,max_value=max(0,g['records']-1),value=0,step=100,key='frame_offset_'+group_key)
        records=frame_page(path,g['domain'],g['channel'],g['first_ns']+round(selected_range[0]*1e9),g['first_ns']+round(selected_range[1]*1e9),int(offset),100)
        st.dataframe([dict(记录=r['fid'],时间_s=(r['t_ns']-g['first_ns'])/1e9,ID=f"0x{r['can_id']:X}",方向=r['direction'],DLC=r['dlc'],数据=r['data_hex'],源行=r['source_line'],来源=r['source_id'][:8],解码=r['decode_status']) for r in records],hide_index=True,width='stretch')
        if records:
            fid=st.selectbox('展开记录', [r['fid'] for r in records],key='inspect_frame_'+group_key)
            st.json(next(r for r in records if r['fid']==fid));st.json(source_record(path,fid))
    with tabs[4]:
        st.subheader('可修改的双轮足参考工程')
        st.caption('速率留空表示未知。来源选择confirmed时必须填写依据。改变参考参数不会改变原始测量数据。')
        with st.form('real_reference_form'):
            title=st.text_input('工程名称',project.reference.title)
            upper=st.text_input('上位计算机',project.reference.upper_computer)
            lower=st.text_input('通信板/下位机',project.reference.lower_computer)
            basis_labels={'unknown':'待确认','assumed':'假设','confirmed':'已确认'}
            bus_view=[{**b.model_dump(),'bitrate_basis':basis_labels[b.bitrate_basis]} for b in project.reference.buses]
            buses=st.data_editor(bus_view,hide_index=True,width='stretch',
                column_config={'key':None,'label':'总线名称','description':'用途','evidence':'参数依据',
                    'bitrate':st.column_config.NumberColumn('速率 bit/s（可留空）',min_value=1,step=1000),
                    'bitrate_basis':st.column_config.SelectboxColumn('速率来源',options=list(basis_labels.values()))},disabled=['key'],key='real_buses')
            devices=st.data_editor([d.model_dump() for d in project.reference.devices],hide_index=True,width='stretch',disabled=['key'],
                column_config={'key':None,'label':'设备','bus':st.column_config.SelectboxColumn('逻辑总线代号',options=[b.key for b in project.reference.buses]),
                    'motor_model':'电机/驱动型号','document_id':'资料中的ID','id_basis':'ID依据','notes':'备注'},key='real_devices')
            stale=st.number_input('状态过期阈值 ms',min_value=1,max_value=60000,value=project.stale_ms)
            if st.form_submit_button('保存参考参数'):
                try:
                    normalized=[]
                    for row in buses:
                        row=dict(row);v=row['bitrate'];row['bitrate']=None if v is None or (isinstance(v,float) and math.isnan(v)) else int(v)
                        row['bitrate_basis']={v:k for k,v in basis_labels.items()}[row['bitrate_basis']]
                        normalized.append(row)
                    ref=project.reference.model_dump();ref.update(title=title,upper_computer=upper,lower_computer=lower,buses=normalized,devices=list(devices))
                    data=project.model_dump();data.update(reference=RobotReference.model_validate(ref).model_dump(),stale_ms=int(stale))
                    st.session_state.real_project=validate_project(data,summary).model_dump();st.rerun()
                except Exception as exc:st.error(str(exc))
        st.info('此参考的Ethernet和SPI预算未启用。图中网口资源不能当作正在使用的控制链路；其他人形机器人方案仍可在原工作区编辑。')
        st.write('资料中的待确认项')
        for note in project.reference.notes:st.write('• '+note)
    with tabs[5]:
        st.subheader('工况标记、保存工程与报告')
        with st.form('real_annotation'):
            a,b=st.columns(2)
            start=a.number_input('工况开始 s',0.0,float(span),0.0,key='annotation_start')
            end=b.number_input('工况结束 s',0.0,float(span),min(float(span),60.0),key='annotation_end')
            label=st.text_input('工况名称与条件','直行 / 载荷与路况待记录')
            if st.form_submit_button('添加工况'):
                try:
                    data=project.model_dump();data['annotations'].append(dict(domain=g['domain'],start_s=start,end_s=end,label=label))
                    st.session_state.real_project=validate_project(data,summary).model_dump();st.rerun()
                except Exception as exc:st.error(str(exc))
        st.dataframe([a.model_dump() for a in project.annotations],hide_index=True,width='stretch')
        if project.annotations and st.button('清空工况标记'):
            project.annotations=[];st.session_state.real_project=project.model_dump();st.rerun()
        uploaded_project=st.file_uploader('恢复回放工程 JSON（先打开相同原始数据集）',type=['json'],max_upload_size=2,key='real_project_upload')
        if st.button('应用回放工程',disabled=uploaded_project is None):
            try:
                st.session_state.pending_real_project=validate_project(json.loads(uploaded_project.getvalue()),summary).model_dump();st.rerun()
            except Exception as exc:st.error(str(exc))
        if st.button('按当前状态生成工程与报告',type='primary'):
            project=validate_project(st.session_state.real_project,summary)
            budgets=[]
            for group in summary['groups']:
                binding=project.bindings.get(group['domain']+'|'+group['channel'])
                bus=next((b for b in project.reference.buses if b.key==binding),None)
                budgets.append(demand_budget(path,group['domain'],group['channel'],bus.bitrate if bus else None,
                    bus.bitrate_basis if bus and bus.bitrate else 'assumed',project.standard_classic_assumption))
            payload=export_report(summary,project.model_dump(),budgets)
            st.session_state.real_export=dict(project=json.dumps(project.model_dump(),ensure_ascii=False,indent=2),
                report=json.dumps(payload,ensure_ascii=False,indent=2),markdown=markdown_capture_report(summary,project.model_dump(),budgets),
                cursor=project.cursor_s)
        if 'real_export' in st.session_state:
            frozen=st.session_state.real_export
            st.caption(f"以下为点击生成时的快照，游标{frozen['cursor']:.3f}s。修改后请重新生成。")
            st.download_button('下载回放工程 JSON',frozen['project'],file_name='双轮足回放工程.json',mime='application/json')
            st.download_button('下载完整分析报告 JSON',frozen['report'],file_name='真实通信分析报告.json',mime='application/json')
            st.download_button('下载可阅读报告 Markdown',frozen['markdown'],file_name='真实通信分析报告.md',mime='text/markdown')
        st.caption(f'协议：{PROFILE}。保存来源hash、采样信息、时间域、参数与未知项；候选解码不是厂商协议认证。')
    with tabs[6]:
        render_validation(path,g,project,summary)
