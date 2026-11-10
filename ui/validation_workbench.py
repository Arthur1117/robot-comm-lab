"""Validation UI: local files and deterministic offline calculations only."""
import hashlib
import json
import streamlit as st
import plotly.graph_objects as go

from robot_comm_lab.validation import content_budget, train_validate, simulate_bus, public_validation_report, repeat_validation
from robot_comm_lab.reference_validation import reference_template, compare_reference


def _json(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)


@st.cache_data(show_spinner=False, max_entries=32)
def _budget(path, stamp, domain, channel, start, end, bitrate, assumption):
    return content_budget(path, domain, channel, start, end, bitrate, assumption)


def render_validation(path, group, project, summary):
    st.subheader('实录约束仿真与独立参照')
    st.write('先用前段记录建立通信流量模型，再用留出记录检查误差。物理设备精度需要另行导入独立测量。')
    st.info('本页仿真对象是通信报文、帧服务与假设队列。机器人运动回放来自记录；本页没有电机或整机动力学模型。')
    key = hashlib.sha256((summary['meta']['dataset_id']+group['domain']+group['channel']).encode()).hexdigest()[:16]
    prefix = 'v2_'+key
    span = (group['last_ns']-group['first_ns']+1)/1e9
    if span <= 0:
        st.info('该通道没有可用时间跨度');return
    a,b,c = st.columns(3)
    start = a.number_input('校验窗口开始 s',0.,float(span),0.,format='%.6f',key=prefix+'start')
    end = b.number_input('校验窗口结束 s（不含）',0.,float(span),min(float(span),10.),format='%.6f',key=prefix+'end')
    bitrate = c.number_input('试算速率 bit/s（假设；0表示未知）',0,10_000_000,1_000_000,step=1000,key=prefix+'bitrate')
    assumption = st.checkbox('仅为试算：缺少帧标志时假设标准经典CAN',value=project.standard_classic_assumption,key=prefix+'assumption')
    budget = None
    try:
        budget = _budget(str(path),path.stat().st_mtime_ns,group['domain'],group['channel'],start,end,bitrate or None,assumption)
        totals = budget['totals'];a,b,c=st.columns(3)
        complete=budget['status']=='NORMAL_FRAME_DIGITAL_MODEL'
        a.metric('结构下界 bit',f"{totals.get('structural_lower_bits',0):,}" if complete else '—')
        b.metric('按内容计算 bit',f"{totals.get('service_bits',0):,}" if complete else '—')
        c.metric('结构上界 bit',f"{totals.get('structural_upper_bits',0):,}" if complete else '—')
        percent=budget['recorded_service_percent']
        st.caption(f"{budget['window']['records']:,}条；未建模{budget['unmodeled_records']:,}条；格式假设{budget['assumed_format_records']:,}条。"
            + (f'按假设速率折算录得需求 {percent:.4f}%。' if percent is not None else '缺少格式或速率，不输出百分比。'))
        st.caption('正常经典数据帧按ID、数据、CRC15及动态填充计算，含一次IFS；不含错误/重传。这里按记录时间归属窗口，不是实测线缆占用率。')
        if budget['window']['coverage']=='SAMPLED_RECORDS_ONLY':
            st.warning('当前为采样CSV：只能模拟、检验采样后的记录流，不能代表完整CAN负载。')
        with st.expander('窗口、公式范围与计算明细'):st.json(budget)
    except ValueError as exc:st.warning(str(exc))

    st.divider()
    st.markdown('**1. 前段建模与后段留出检验**')
    a,b,c=st.columns(3)
    fraction=a.slider('前段建模比例',.2,.8,.6,.05,key=prefix+'fraction')
    duration=b.number_input('留出检验时长上限 s',.001,30.,10.,format='%.3f',key=prefix+'duration')
    seed=c.number_input('随机种子',0,0xFFFFFFFF,20261110,key=prefix+'seed')
    st.caption('从本通道起点取前段建模；紧接的后段检验，最多30秒。上方窗口用于帧预算/独立参照，不参与本项划分。')
    if st.button('建立并检验观测流模型',key='run_'+prefix,type='primary'):
        try:
            with st.spinner('只用建模段估计参数，随后检验留出记录…'):
                result=train_validate(path,group['domain'],group['channel'],fraction,duration,int(seed))
            st.session_state[prefix+'traffic']=result
            st.session_state.pop(prefix+'queue',None)
        except ValueError as exc:st.error(str(exc))
    traffic=st.session_state.get(prefix+'traffic')
    if traffic:
        tw=traffic['train_window'];vw=traffic['test_window']
        st.caption(f"已生成快照：建模[0, {tw['end_s']:.6f})s，{tw['records']:,}条；检验[{vw['start_s']:.6f}, {vw['end_s']:.6f})s，{vw['records']:,}条；种子{traffic['seed']}。修改设置后请重新建立。")
        names={'periodic_median':'周期中位数模型','empirical_intervals':'经验间隔模型'}
        st.dataframe([dict(模型=names[k],生成帧数=v['metrics']['records'],每ID帧数绝对误差和=v['count_absolute_error'],
            分箱帧数MAE=v['histogram_mae_frames']) for k,v in traffic['models'].items()],hide_index=True,width='stretch')
        st.caption('误差越小越接近本次留出记录；经验模型可能改善，也可能退化。单次结果不等于误差上界或硬件精度。')
        fig=go.Figure();x=[vw['start_s']+(i+.5)*vw['duration_s']/20 for i in range(20)]
        fig.add_trace(go.Scatter(x=x,y=traffic['observed']['histogram'],name='留出实录',mode='lines+markers'))
        for k,v in traffic['models'].items():fig.add_trace(go.Scatter(x=x,y=v['metrics']['histogram'],name=names[k],mode='lines'))
        fig.update_layout(height=330,margin=dict(l=15,r=15,t=35,b=45),legend=dict(orientation='h',y=1.15),
            xaxis_title='本会话相对时间 s',yaxis_title='等宽时间箱帧数')
        st.plotly_chart(fig,width='stretch',key=prefix+'hist')
        with st.expander('各ID误差与拟合依据'):
            for k,v in traffic['models'].items():
                st.write(names[k]);st.dataframe(v['comparison'],hide_index=True,width='stretch')
            st.json(dict(fitted_parameters=traffic['fitted_parameters'],training_hash=traffic['training_hash'],
                excluded_training_ids=traffic['excluded_training_ids'],unseen_test_ids=traffic['unseen_test_ids'],limitations=traffic['limitations']))
        if st.button('多窗口与多种子复测',key=prefix+'repeat'):
            try:
                with st.spinner('按预先固定的3个时间划分和3个种子复测…'):
                    st.session_state[prefix+'repeat_result']=repeat_validation(path,group['domain'],group['channel'],duration)
            except ValueError as exc:st.error(str(exc))
        repeats=st.session_state.get(prefix+'repeat_result')
        if repeats:
            st.write(f"帧数误差：改善{repeats['improved']}组，持平{repeats['tied']}组，退化{repeats['degraded']}组。")
            st.caption(repeats['scope'])
            st.dataframe(repeats['checks'],hide_index=True,width='stretch')

        st.markdown('**2. 在同一生成流量下试算队列**')
        a,b,c=st.columns(3)
        model=a.selectbox('仿真到达流',list(names),format_func=names.get,key=prefix+'model')
        capacity=b.number_input('聚合等待队列容量（不含在途帧）',1,100000,64,key=prefix+'capacity')
        policy=c.selectbox('聚合队列策略',['priority','fifo'],format_func=lambda x:'CAN仲裁优先' if x=='priority' else '先进先出',key=prefix+'policy')
        extra=st.number_input('每帧附加服务时间 μs（假设服务器占用）',0.,100000.,0.,key=prefix+'extra')
        st.caption('接收记录只约束观测流；虚拟聚合队列不代表实际控制器邮箱。不能把仿真响应当成实测单向延迟。')
        if st.button('运行队列场景对照',key=prefix+'runqueue',disabled=not bitrate):
            try:
                scenarios={length:simulate_bus(traffic['models'][model]['arrivals'],vw['duration_s'],int(bitrate),
                    int(capacity),policy,extra,assumption,length) for length in ('structural_upper','content')}
                st.session_state[prefix+'queue']=dict(model=model,scenarios=scenarios)
            except ValueError as exc:st.error(str(exc))
        queue=st.session_state.get(prefix+'queue')
        if queue:
            st.caption('以下是上次运行快照；修改速率或队列参数后请重新运行。')
            st.dataframe([dict(帧长模式='结构上界' if k=='structural_upper' else '实际内容',
                到达=v['metrics']['arrivals'],完成=v['metrics']['completed'],队满丢弃=v['metrics']['queue_full'],
                末端未完成=v['metrics']['pending'],虚拟帧服务占比_pct=v['metrics']['wire_service_percent'],
                最大等待_ms=(v['metrics']['queue_wait_ms'] or {}).get('max')) for k,v in queue['scenarios'].items()],hide_index=True,width='stretch')
            with st.expander('队列条件与指标（假设场景）'):
                st.json({k:{a:b for a,b in v.items() if a!='trace'} for k,v in queue['scenarios'].items()})
        export=dict(version='validation-evidence-v2',frame_budget=budget,traffic=public_validation_report(traffic),
            queue=st.session_state.get(prefix+'queue'),repeated_checks=st.session_state.get(prefix+'repeat_result'),physical_hardware_tests='NOT_RUN')
        st.download_button('下载仿真校验证据 JSON',_json(export),file_name='实录约束仿真校验证据.json',mime='application/json',key=prefix+'download')

    st.divider()
    st.markdown('**3. 独立仪器参照与误差判定**')
    st.write('当前资料没有独立测得的同窗口总线需求参照，因此尚不能给出硬件精度结论。可下载模板，测量后填写并导入。')
    st.caption('模板测量量是“窗口归属的正常帧服务需求，含IFS”。仪器若输出不含IFS的占用率、含错误的总占用率，或时间窗口定义不同，不能直接填入。')
    if end>start:
        template=reference_template(summary['meta']['dataset_id'],group['domain'],group['channel'],start,end,int(bitrate) or 1_000_000)
        st.download_button('下载独立参照模板 JSON',_json(template),file_name='独立仪器参照_待填写.json',mime='application/json',key=prefix+'template')
    upload=st.file_uploader('导入已填写的独立参照 JSON',type=['json'],max_upload_size=1,key=prefix+'reference')
    if st.button('计算独立参照误差',disabled=upload is None,key=prefix+'compare'):
        try:
            result=compare_reference(path,json.loads(upload.getvalue()))
            st.session_state[prefix+'comparison']=result
        except (ValueError,TypeError) as exc:st.error(str(exc))
    comparison=st.session_state.get(prefix+'comparison')
    if comparison:
        if comparison['verdict']=='NOT_ELIGIBLE':st.warning('测量条件不足，暂不判定硬件一致性。')
        elif comparison['verdict']=='AGREES_WITH_DECLARED_REFERENCE':st.success('本窗口与用户声明的独立参照在填写的不确定度内一致。')
        else:st.error('本窗口与独立参照有超出填写不确定度的差异，应检查条件或模型。')
        st.json(comparison)
        st.download_button('下载独立参照对照结果 JSON',_json(comparison),file_name='独立参照误差对照.json',mime='application/json',key=prefix+'refdownload')
