"""Code-native schematic, not robot CAD or a kinematics model."""
import plotly.graph_objects as go
from robot_comm_lab.workbench import PARTS

ANCHORS={'neck':(0,3.2),'waist':(0,1.4),'left_arm':(-1.05,2.5),'right_arm':(1.05,2.5),
         'left_leg':(-.43,.1),'right_leg':(.43,.1),'left_hand':(-1.45,1.5),'right_hand':(1.45,1.5)}
COLORS=['#56c4ff','#9b8aff','#42d9ae','#ffc66d','#ff7c93','#69dbef','#cadc66','#cda0ef']

def robot_figure(ws, selected='left_leg'):
    fig=go.Figure()
    compact=.85 if ws.robot_style=='compact' else 1
    # Mechanical-looking schematic made from vectors; no third-party robot artwork.
    body=[(-.55,2.8),(.55,2.8),(.4,1.7),(-.4,1.7),(-.55,2.8)]
    if ws.robot_style!='lower_body':
        fig.add_trace(go.Scatter(x=[x for x,y in body],y=[y for x,y in body],fill='toself',fillcolor='#20354c',line=dict(color='#829db4',width=3),hoverinfo='skip',showlegend=False))
        fig.add_shape(type='rect',x0=-.32,x1=.32,y0=3.05,y1=3.65,line=dict(color='#829db4',width=3),fillcolor='#20354c')
        fig.add_shape(type='line',x0=-.2,x1=.2,y0=3.43,y1=3.43,line=dict(color='#56c4ff',width=5))
    segments=[([-.32,-.45,-.48],[1.55,.65,-.45]),([.32,.45,.48],[1.55,.65,-.45])]
    if ws.robot_style!='lower_body': segments += [([-.55,-1.05,-1.45],[2.7,2.15,1.5]),([.55,1.05,1.45],[2.7,2.15,1.5])]
    for x,y in segments:
        fig.add_trace(go.Scatter(x=x,y=y,mode='lines+markers',line=dict(width=19,color='#304b64'),marker=dict(size=18,color='#0f1b2b',line=dict(color='#9ab6cc',width=2)),hoverinfo='skip',showlegend=False))
    for x in [-.48,.48]: fig.add_shape(type='rect',x0=x-.23,x1=x+.23,y0=-.68,y1=-.45,line=dict(color='#829db4'),fillcolor='#304b64')
    for part,(x,y) in ANCHORS.items():
        joints=[j for j in ws.can.joints if ws.joint_parts[j.name]==part]
        if not joints: continue
        left=part.startswith('left') or part in ('neck','waist')
        target=-2.3 if left else 2.3
        label_y={'neck':3.7,'waist':1.1,'left_arm':2.8,'right_arm':2.8,'left_leg':0,'right_leg':0,'left_hand':1.7,'right_hand':1.7}[part]
        color=COLORS[list(PARTS).index(part)]
        fig.add_trace(go.Scatter(x=[x,target],y=[y,label_y],mode='lines',line=dict(color=color,width=1),hoverinfo='skip',showlegend=False))
        fig.add_trace(go.Scatter(x=[target],y=[label_y],mode='markers+text',text=[f'{PARTS[part]} · {len(joints)}轴'],
            textposition='top center',textfont=dict(color=color,size=13),marker=dict(size=20 if part==selected else 14,color=color),
            customdata=[part],hovertemplate=f'{PARTS[part]}：点击编辑参数<extra></extra>',showlegend=False))
    fig.update_layout(height=560,margin=dict(l=8,r=8,t=20,b=10),paper_bgcolor='#101e30',plot_bgcolor='#101e30',
        font=dict(color='#d6e7f5'),clickmode='event+select',dragmode=False,
        xaxis=dict(range=[-3,3],visible=False,fixedrange=True),yaxis=dict(range=[-.9,4.1],visible=False,fixedrange=True))
    return fig
