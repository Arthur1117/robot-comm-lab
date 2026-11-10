"""Build the R1 operating guide; run using the bundled document Python."""
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from pypdf import PdfReader

root=Path(__file__).resolve().parent
output=root/'output/pdf/RobotCommStudio_1.1_R1_操作指南.pdf'
output.parent.mkdir(parents=True,exist_ok=True)
pdfmetrics.registerFont(TTFont('R1Chinese',r'C:\Windows\Fonts\simhei.ttf'))
body=ParagraphStyle('Body',fontName='R1Chinese',fontSize=11,leading=19,spaceAfter=10,wordWrap='CJK',textColor=colors.HexColor('#172433'))
title=ParagraphStyle('Title',parent=body,fontSize=23,leading=32,spaceAfter=16,textColor=colors.black)
heading=ParagraphStyle('Heading',parent=body,fontSize=16,leading=24,spaceBefore=14,spaceAfter=12,textColor=colors.black)
small=ParagraphStyle('Small',parent=body,fontSize=9,leading=15,textColor=colors.HexColor('#465668'))
story=[]
def p(text,style=body):story.append(Paragraph(escape(text),style))
def h(text):p(text,heading)
def step(n,text):p(str(n)+'. '+text)
def table(data,widths):
    rows=[[Paragraph(escape(str(x)),small) for x in row] for row in data]
    t=Table(rows,colWidths=widths,hAlign='LEFT',repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eff4')),('GRID',(0,0),(-1,-1),.5,colors.HexColor('#bdcbd7')),
        ('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),
        ('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8)]))
    story.append(t);story.append(Spacer(1,12))

p('RobotComm Studio 1.1.0',title)
p('双轮足真实数据操作指南',heading)
p('2026年11月10日  R1阶段  Windows本地工作台',small)
p('本版可直接使用现有公司状态CSV及原始CAN ASC，完成只读回放、解码一致性、周期分析和结构需求预算。它不会连接电机或重发日志。')
h('启动和打开记录')
step(1,'旧版如在运行，先在旧启动窗口按Ctrl+C停止，再关闭窗口。双击本项目start.cmd或启动软件.cmd。')
step(2,'浏览器访问 http://127.0.0.1:8501，进入“真实数据 · 双轮足”。展开“打开采集记录”。')
step(3,'点击“打开公司状态记录”。本机已保存两份CSV副本及索引。看到下列数字即可继续。')
table([['对象','预期结果'],['公司状态记录','143,358条；2份源文件；1个时间域；字段比较差异0'],['原始CAN记录','三份ASC共13,061帧；三个文件时间域独立'],['物理设备','未接入；实物发送0']], [125,365])
p('所有文件仍在当前工作文件夹。原始副本和索引放在项目data目录，未另建桌面目录。原有规划、仿真和MOCK功能从侧栏进入。',small)

story.append(PageBreak())
h('回放与部位选择')
step(1,'在“机器人回放”点击播放、暂停或回到开始。可调整回放速度和曲线窗口。')
step(2,'暂停后拖动“记录时间 s”。使用键盘方向键也可微调；右侧数值和曲线按该时刻更新。')
step(3,'点击机身、底盘、左轮、右轮、高度、电池的引线标记，或使用“查看部位”下拉框。')
step(4,'展开“查看0x...当前记录与来源”，查看解码值、数据年龄、原文件和源行。设备型号备注在“机器人与链路参数”中修改。')
table([['部位','数据来源','本版展示'],['机身','0x203','俯仰角、俯仰角速度'],['底盘','0x204','线速度、角速度和状态'],['高度与轮子','0x206','高度、左右轮速及有效位'],['电池','0x207','电压、电流、SOC及有效位']], [115,90,285])
h('不要误读动画和曲线')
p('机身俯仰来自记录，尺寸和腿角仅为通信示意。没有完整关节角、转矩、三轴姿态或动力学数据。无效、过期及尚无记录显示横线，不填0。曲线抽稀只用于显示，统计保留全部记录；过期空档不连线。')

story.append(PageBreak())
h('周期、质量和原始证据')
step(1,'进入“周期与质量”，查看当前时间域和通道各ID的记录频率、间隔中位数、P99和最大间隔。')
step(2,'检查无效标记及日历时钟偏移突变。本批CSV每ID最高采样10Hz，不能把记录频率直接当作设备发送频率。')
step(3,'进入“原始报文”，选择时间范围、分页并展开记录。同名CSV通过源文件hash和源行区分。')
p('网关序号0至143357连续，只能证明这段导出衔接完整，不能证明采样前CAN无丢帧。日历时间存在跳变，两个日历时间相减不是单向通信延迟。不同文件、日期或时钟域不自动对齐。')
h('修改参数与通信计算')
step(1,'在“机器人与链路参数”修改设备备注、上下位机、ID依据、总线速率和参数依据，并保存。未知速率保持空白、来源选“待确认”。')
step(2,'做方案试算时选择“假设”。只有有实际依据时才选“已确认”，并填写来源。')
step(3,'在“通信计算对照”绑定采集通道与逻辑总线。不要凭名字猜测图中CAN1、ASC通道1及Linux can1的关系。')
step(4,'CSV缺少完整帧标志。明确试算时才启用“标准经典数据帧”假设；该结果仍是采样记录需求。缺格式或速率时百分比留空。')
p('结构需求含一次3bit IFS，不是硬件实测利用率。三条独立CAN不合并成单路负载。公司参考未启用Ethernet或SPI预算；原人形方案继续保留。',small)

story.append(PageBreak())
h('工况、保存和恢复')
step(1,'在“工况与导出”填写相对时间起止，记录直行、往返、转弯、上下坡、载荷和路况。没有现场标签时，不凭俯仰角填写道路坡度。')
step(2,'调整好时刻、部位、参数和工况，点击“按当前状态生成工程与报告”。')
step(3,'下载回放工程JSON、完整分析JSON及可阅读Markdown报告。这些是点击生成时的快照；修改后先重新生成，再下载。')
step(4,'下次先打开相同原始数据集，再上传回放工程JSON，点击“应用回放工程”，恢复部位、游标、参数及工况。')
p('浏览器刷新可能重置页面会话，关闭前请保存工程。原始数据副本和索引仍留在项目data目录。搬迁整套工作目录时保留data；源码备份包不包含公司原始数据。')
h('导入后续数据')
p('多选同次采集的ASC或MD3568 CSV分片，再点击导入。R1支持经典数据帧ASC与本批MD3568格式CSV，单文件250MiB、一次500MiB、100万条上限。未支持的ASC事件会在质量页提示，不保证全部厂商变体都兼容。')
p('相同网关序号且内容相同的重复记录合并，并保留多处来源；内容冲突拒绝导入。错误输入不发布半成品索引。未知ID保留原字节，未经审核不作为真实发送协议。')

story.append(PageBreak())
h('界面示例与阶段验收')
shot=root/'reports/R1-ui-replay.png'
story.append(Image(str(shot),width=490,height=490*916/1304))
p('实际工作台截图：部位导航、数据年龄及真实曲线。图形是数据导航与回放示意。',small)
p('本阶段111项自动回归通过；现有五份采集文件全量核对通过。两CSV共143,358条，三ASC共13,061帧，已核对首帧、分片、无效位与时钟跳变。')
p('开源复用：python-can读取ASC；cantools解析候选DBC；Streamlit和Plotly实现界面。参考SavvyCAN的记录分析流程，没有复制其Qt应用。准确版本和许可记录见项目docs与reports。')
p('仍待后续：真实接口卡只听接入、电机协议审核、受控台架发送、完整链路及独立物理精度验证。当前测试不代表这些硬件项目已通过。',small)

def footer(canvas,doc):
    canvas.setFont('R1Chinese',8);canvas.setFillColor(colors.HexColor('#526273'))
    canvas.drawString(43,27,'RobotComm Studio 1.1.0  R1操作指南  2026-11-10')
    canvas.drawRightString(A4[0]-43,27,str(doc.page))

SimpleDocTemplate(str(output),pagesize=A4,leftMargin=43,rightMargin=43,topMargin=38,bottomMargin=43,
    title='RobotComm Studio 1.1 R1操作指南',author='RobotComm Studio').build(story,onFirstPage=footer,onLaterPages=footer)
reader=PdfReader(output)
assert len(reader.pages)==5,len(reader.pages)
assert all(len(p.extract_text() or '')>250 for p in reader.pages)
print(str(output),len(reader.pages),output.stat().st_size)
