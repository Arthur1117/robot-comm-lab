"""Build the V2 operator supplement using the bundled document runtime."""
from pathlib import Path
from xml.sax.saxutils import escape
import json
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from pypdf import PdfReader

root=Path(__file__).resolve().parent
output=root/'output/pdf/RobotCommStudio_1.2_V2_仿真校验操作书.pdf'
output.parent.mkdir(parents=True,exist_ok=True)
pdfmetrics.registerFont(TTFont('V2Chinese',r'C:\Windows\Fonts\simhei.ttf'))
body=ParagraphStyle('Body',fontName='V2Chinese',fontSize=10.5,leading=17,spaceAfter=9,wordWrap='CJK',textColor=colors.HexColor('#1b2d3d'))
title=ParagraphStyle('Title',parent=body,fontSize=23,leading=31,spaceAfter=18)
heading=ParagraphStyle('Heading',parent=body,fontSize=15,leading=23,spaceAfter=12,spaceBefore=9)
small=ParagraphStyle('Small',parent=body,fontSize=9,leading=14,spaceAfter=8)
story=[]
def p(text,style=body):story.append(Paragraph(escape(text),style))
def h(text):p(text,heading)
def step(n,text):p(str(n)+'. '+text)
def table(data,widths):
    t=Table([[Paragraph(escape(str(c)),small) for c in row] for row in data],colWidths=widths,repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e5eff3')),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#b9c9d3')),
        ('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
        ('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
    story.append(t);story.append(Spacer(1,10))

p('RobotComm Studio 1.2.0',title)
h('实录约束仿真 · 操作书')
p('2026年11月10日 / V2阶段 / 本项目内运行',small)
p('本版可利用现有公司记录建立、检验通信流量模型，比较正常CAN帧服务与假设队列。机器人画面继续回放实录反馈；当前没有电机或整机动力学模型。')
h('启动并完成第一次检验')
step(1,'旧版运行时，先在旧启动窗口按Ctrl+C停止。双击本项目“启动软件.cmd”或start.cmd，打开 http://127.0.0.1:8501 。侧栏版本应为1.2.0。')
step(2,'在“真实数据 · 双轮足”打开公司状态记录（143,358条）或原始CAN记录（13,061条），选择时间域和采集通道，点击“仿真校验”。')
step(3,'设置校验窗口开始和结束秒数。窗口相对于当前通道起点，左闭右开。试算速率默认为1 Mbit/s假设，不是日志已确认速率；未知可填0。')
step(4,'ASC有帧标志时直接计算。CSV缺少帧标志，只有明确试算时才勾选“缺少帧标志时假设标准经典CAN”；否则位数和百分比留空。CSV始终只代表采样记录。')
step(5,'点击“建立并检验观测流模型”。默认当前通道前60%时间建模，紧接的后段最多10秒检验。此划分针对整个通道，与上方校验窗口分开。')
step(6,'查看周期模型与经验间隔模型的帧数、每ID帧数绝对误差和、分箱MAE和曲线。展开“各ID误差与拟合依据”查看中位数/P95/P99误差及数据指纹。')
step(7,'点击“多窗口与多种子复测”，检查改善和退化；然后下载仿真校验证据JSON。修改设置后需重新建立，结果注明快照窗口及种子。')
p('单窗口最多200,000条；每种生成流最多50,000事件；检验与队列场景最多30秒。超限时缩短范围，不会静默截断后报告完成。',small)

story.append(PageBreak())
h('计算依据与本轮实际结果')
p('正常经典CAN服务位数 = 未填充位数 + 实际动态填充位数。标准帧未填充为47+8N bit，扩展为67+8N bit，均含一次3 bit IFS。N为0至8字节。CRC15和填充按实际ID、格式与数据计算。')
p('结构上界继续保留：标准55+10N、扩展80+10N bit。服务时间 = 位数 / 速率。记录需求百分比 = 100 × 服务位数总和 /（窗口秒数 × 速率）。它按记录时间归属窗口，不直接等同硬件线缆占用率。')
p('参考linux-can/can-utils的正常经典帧算法。Python逐位实现与C#位图/查表参考移植交叉核对13,651组（590组合成向量、13,061条ASC），差异0。原C程序没有在本机编译执行。原文件、内容hash及BSD-3-Clause许可均保存在项目内。')
real=json.loads((root/'reports/V2-real-data.json').read_text(encoding='utf-8'))
rows=[['本地对象 / 通道','记录数','帧数误差改善/持平/退化']]
for g in real['groups']:
    label='公司采样CSV' if g['domain'].startswith('gateway:') else ('高频ASC' if g['records'] in (7335,2665) else '0x200 ASC')
    r=g['repeated_checks'];rows.append([label+' / '+g['channel'],f'{g["records"]:,}',f'{r["improved"]} / {r["tied"]} / {r["degraded"]}'])
table(rows,[180,80,230])
p('固定50%/60%/70%划分和1/17/20261110三个种子，共45组。这里“改善”只指每ID帧数绝对误差和低于周期中位数基线。窗口可能重叠，不是45次独立试验，不代表未来工况精度保证。')
h('怎样理解模型与误差')
p('周期基线使用建模段的间隔中位数；经验模型从建模段间隔独立重采样。报文内容也只取自建模段，检验数据不参与拟合。界面同时显示各ID间隔误差，不能只看总帧数。')
p('接收记录不能分离真实释放、驱动排队、MCU处理及设备响应时间。经验模型也不保留跨ID相关性和连续工况转换。CSV每ID最高10Hz，不能据此还原采样前的完整流量。当前没有独立实物精度结果。',small)

story.append(PageBreak())
h('队列场景与独立参照')
step(1,'先完成观测流建模，再选择“仿真到达流”。设置聚合等待队列容量、CAN仲裁优先或FIFO，以及每帧附加服务时间。速率仍属于试算假设。')
step(2,'点击“运行队列场景对照”。同一生成流量分别按结构上界和实际内容计算。查看完成、队满丢弃、末端未完成及最大等待。修改设置后重新运行。')
p('队列为一个虚拟聚合队列，非抢占发送，容量不含在途帧；同刻一批到达先按队列容量入队，再仲裁。附加服务时间是假设服务器占用，不是已测MCU延迟。末端积压不会被清空。响应时间不是实测单向延迟。',small)
h('拿到独立仪器记录后')
step(1,'下载独立参照模板JSON。实测值和不确定度初始为null、条件为false。没有真实数据时保持空白，不把模板当作验证结果。')
step(2,'使用独立CAN分析仪或逻辑分析仪，确认同一时钟映射、同一窗口、完整无过滤采集和真实速率。记录仪器、版本、接线、原始文件及测量方法。')
step(3,'本版唯一口径是“按窗口归属的正常帧服务需求，包含一次IFS”。仪器不含IFS的利用率、含错误/重传的总占用率不能直接填入。时间戳归属及窗口边界也必须一致。')
table([['模板关键项','怎样填写'],['dataset_id / domain / channel / start_s / end_s','保留对应数据集和通道，窗口相对该通道起点；结束不含。'],
    ['measured_percent / uncertainty_pp','填写百分数和百分点不确定度。例如12.0%±0.2个百分点填12.0、0.2；不确定度应含对齐及边界误差。'],
    ['instrument / evidence','仪器型号、软件版本、参考原文件、速率和测量定义的依据。'],
    ['source_kind / 各verified条件','独立仪器才选independent_instrument；只有有证据时才确认条件。采样记录不判定全总线精度。']], [185,305])
step(4,'保存并导入JSON，点击“计算独立参照误差”。条件不足则不判定；条件完整时比较有符号百分点差与填写的不确定度，并下载结果。软件不自动认证声明，也不自动修改模型系数。')

story.append(PageBreak())
h('本阶段交付与下一轮数据清单')
table([['目标','下一轮具体需要'],['验证完整总线需求','全量无过滤原始CAN及独立同窗口测量；真实速率、帧格式、IFS/错误处理口径、时钟对齐和不确定度。'],
    ['验证端到端时延','同一事务序号；指令释放、入队、发送、下位机接收/执行及反馈时刻；同钟或已测时钟映射。'],
    ['校准真实队列','各节点/邮箱与策略、容量；入队/发送时间、队长、溢出计数；不能只凭CAN ID猜节点。'],
    ['验证电机速度或转矩','实际电机/驱动协议及参数；真实指令与反馈；独立转速计或转矩传感器；同步工况、载荷和温度。'],
    ['建立机器人动力学','质量/惯量/尺寸、轮径、减速比、转矩常数、摩擦和载荷；独立运动测量及对应控制输入。']], [135,355])
p('发现差异时，先核对测量量、时间与数据完整性，再定位协议、调度或参数原因。只修改有证据对应的模型，保留旧版和修改记录，最后在未参与拟合的数据上复测。不能直接把保守结构上界乘一个系数来强行贴合实测。')
h('文件与复现')
p('所有内容仍在当前工作文件夹的robot-comm-lab内。原始副本与索引保留在data；源码包排除原始数据和环境，保留源码、合成向量、许可和统计证据。')
table([['文件','用途'],['docs/V2_实录约束仿真与验证.md','完整方法、操作、测量口径与边界'],['reports/V2.md / V2-real-data.json','交付汇总及逐通道建模/检验明细'],['reports/V2-tests.xml / V2-frame-oracle.json','136项测试与逐帧参考算法核对证据'],['validate_v2_captures.py','复现本地公司索引上的检验；不发报文'],['verify_classical_oracle.py','重跑参考移植算法；可指定本地ASC索引'],['output/release中的1.2.0源码包','带文件hash清单的阶段备份']], [225,265])
p('结论范围：通信流量仿真与留出检验已可使用。独立硬件参照为0，实物测试NOT_RUN；电机/整机精度和真实链路时延仍待后续测量验证。',small)

def footer(canvas,doc):
    canvas.setStrokeColor(colors.HexColor('#c6d4dc'));canvas.line(46,39,549,39)
    canvas.setFont('V2Chinese',8);canvas.setFillColor(colors.HexColor('#526879'))
    canvas.drawString(46,26,'RobotComm Studio 1.2.0 | V2 实录约束仿真 | 2026-11-10')
    canvas.drawRightString(549,26,str(doc.page))

SimpleDocTemplate(str(output),pagesize=A4,rightMargin=48,leftMargin=48,topMargin=42,bottomMargin=52,
    title='RobotComm Studio 1.2 V2 仿真校验操作书',author='RobotComm Studio').build(story,onFirstPage=footer,onLaterPages=footer)
reader=PdfReader(output)
assert len(reader.pages)==4,len(reader.pages)
assert all(len(page.extract_text())>250 for page in reader.pages)
print(str(output),len(reader.pages))
