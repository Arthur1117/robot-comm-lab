"""Interactive schematic driven only by observed pitch; no robot dynamics."""
import math
import plotly.graph_objects as go

PARTS={'body':'机身姿态','chassis':'底盘','height':'高度','wheel_left':'左轮','wheel_right':'右轮',
       'battery':'电池','joint_left':'左关节档案','joint_right':'右关节档案','network':'通信拓扑'}
PART_SIGNALS={
    'body':['pitch_rad','pitch_rate_rad_s'], 'chassis':['linear_vel_m_s','angular_vel_rad_s'],
    'height':['height_m'], 'wheel_left':['left_wheel_rpm'], 'wheel_right':['right_wheel_rpm'],
    'battery':['battery_voltage_v','battery_current_a','battery_soc_pct'],
    'joint_left':['height_m'],'joint_right':['height_m'],'network':[]}

def wheelleg_figure(states,selected='body'):
    fig=go.Figure()
    pose=states.get(0x203,{})
    pitch=pose.get('decoded',{}).get('pitch_rad') if pose.get('state')=='OBSERVED' else None
    theta=pitch or 0
    body=[(-.62,1.55),(.62,1.55),(.62,2.4),(-.62,2.4),(-.62,1.55)]
    points=[(x*math.cos(theta)-(y-2)*math.sin(theta),2+x*math.sin(theta)+(y-2)*math.cos(theta)) for x,y in body]
    fig.add_trace(go.Scatter(x=[p[0] for p in points],y=[p[1] for p in points],mode='lines',fill='toself',
        line=dict(color='#5edbc5',width=3),fillcolor='#183d49',hoverinfo='skip',showlegend=False))
    for sign in (-1,1):
        fig.add_trace(go.Scatter(x=[sign*.4,sign*.85,sign*.95],y=[1.55,1.05,.45],mode='lines',
            line=dict(color='#7e9db1',width=11),hoverinfo='skip',showlegend=False))
        angle=[i*2*math.pi/60 for i in range(61)]
        fig.add_trace(go.Scatter(x=[sign*.95+.31*math.cos(a) for a in angle],y=[.43+.31*math.sin(a) for a in angle],
            mode='lines',fill='toself',fillcolor='#233646',line=dict(color='#aec4d2',width=5),hoverinfo='skip',showlegend=False))
    fig.add_shape(type='line',x0=-1.7,x1=1.7,y0=.08,y1=.08,line=dict(color='#3b5264',width=2))
    positions={'body':(0,2.4,-1.75,2.75),'chassis':(.55,1.65,1.75,2.3),'height':(.8,1.25,1.75,1.65),
        'wheel_left':(-.95,.43,-1.75,.5),'wheel_right':(.95,.43,1.75,.5),'battery':(0,2,-1.75,2.1),
        'joint_left':(-.7,1.1,-1.75,1.35),'joint_right':(.7,1.1,1.75,1.0),'network':(0,2.1,1.75,2.85)}
    for key,(x,y,lx,ly) in positions.items():
        color='#65e1c1' if key==selected else '#8ca9c0'
        fig.add_trace(go.Scatter(x=[x,lx],y=[y,ly],mode='lines',line=dict(color=color,width=1),hoverinfo='skip',showlegend=False))
        fig.add_trace(go.Scatter(x=[lx],y=[ly],mode='markers+text',text=[PARTS[key]],textposition='top center',
            marker=dict(size=17 if key==selected else 12,color=color),textfont=dict(color=color,size=12),customdata=[key],
            hovertemplate=PARTS[key]+'：点击查看<extra></extra>',showlegend=False))
    fig.add_annotation(x=0,y=-.18,text='俯仰来自记录；腿部与尺寸为通信示意',showarrow=False,font=dict(size=11,color='#9bb3c4'))
    fig.update_layout(height=510,paper_bgcolor='#101f2c',plot_bgcolor='#101f2c',margin=dict(l=5,r=5,t=25,b=5),
        clickmode='event+select',dragmode=False,xaxis=dict(range=[-2.4,2.4],visible=False,fixedrange=True),
        yaxis=dict(range=[-.35,3.2],visible=False,fixedrange=True,scaleanchor='x',scaleratio=1),
        font=dict(color='#c7dbe9'))
    return fig
