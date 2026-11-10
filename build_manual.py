"""Build a Chinese PDF operating manual; render separately for visual verification."""
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'output/pdf/机器人通信工作台_操作手册.pdf'
OUT.parent.mkdir(parents=True,exist_ok=True)
pdfmetrics.registerFont(TTFont('CN',r'C:/Windows/Fonts/simhei.ttf'))
INK=colors.HexColor('#142b43'); BLUE=colors.HexColor('#1575a8'); GRAY=colors.HexColor('#51657a')
styles={
 'title':ParagraphStyle('title',fontName='CN',fontSize=31,leading=42,textColor=INK,spaceAfter=16),
 'h1':ParagraphStyle('h1',fontName='CN',fontSize=20,leading=29,textColor=INK,spaceAfter=16),
 'h2':ParagraphStyle('h2',fontName='CN',fontSize=12.5,leading=19,textColor=BLUE,spaceBefore=10,spaceAfter=6),
 'body':ParagraphStyle('body',fontName='CN',fontSize=10.4,leading=17,spaceAfter=8,wordWrap='CJK',textColor=INK),
 'small':ParagraphStyle('small',fontName='CN',fontSize=8.5,leading=13,spaceAfter=6,wordWrap='CJK',textColor=GRAY),
 'cell':ParagraphStyle('cell',fontName='CN',fontSize=9,leading=13,wordWrap='CJK',textColor=INK),
 'code':ParagraphStyle('code',fontName='CN',fontSize=9,leading=14,spaceAfter=9,wordWrap='CJK',backColor=colors.HexColor('#edf3f9'),borderPadding=8),
}
story=[]
def p(text,style='body'):
    story.append(Paragraph(escape(text).replace('\n','<br/>'),styles[style]))
def h(text): p(text,'h2')
def page(title):
    if story: story.append(PageBreak())
    p(title,'h1')
def table(rows,widths=None):
    converted=[[Paragraph(escape(str(c)),styles['cell']) for c in row] for row in rows]
    obj=Table(converted,colWidths=widths or [120,370],repeatRows=1,hAlign='LEFT')
    obj.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dcecf7')),
        ('GRID',(0,0),(-1,-1),.35,colors.HexColor('#cbd9e6')),('VALIGN',(0,0),(-1,-1),'TOP'),
        ('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),
        ('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]))
    story.append(obj); story.append(Spacer(1,9))
def screenshot(name,caption):
    path=ROOT/'reports'/name
    if not path.exists(): raise FileNotFoundError(path)
    img=Image(str(path)); img.drawWidth=490; img.drawHeight=490*img.imageHeight/img.imageWidth
    story.append(img); p(caption,'small')
def footer(canvas,doc):
    width,height=A4
    canvas.setStrokeColor(colors.HexColor('#dce5ee')); canvas.line(48,height-42,width-48,height-42)
    canvas.setFont('CN',8); canvas.setFillColor(GRAY)
    canvas.drawString(48,height-32,'ROBOTCOMM STUDIO  /  离线通信规划与测试工作台')
    canvas.drawString(48,29,'v1.0.0  |  2026-11-02  |  参数假设、分析、仿真与实测必须分开')
    canvas.drawRightString(width-48,29,str(doc.page))

p('机器人通信工作台\n操作手册','title')
p('RobotComm Studio 1.0.0','h2')
p('适用：参数尚未冻结的自制人形机器人；Windows 本地离线开发。\n软件代码、配置、报告与操作书均可复现。')
screenshot('V1-ui-capacity.png','实际浏览器截图：26轴六路参考，200 Hz，经典CAN每轴命令/反馈各一帧。')
h('先知道这一点')
p('这套软件可以根据你后续填写的电机通信参数、关节数量、分路与上下位机链路进行计算。它计算通信容量、有限窗口的帧级排队和虚拟协议功能；不是整机动力学、步态或真实电机控制软件。')
p('当前版本没有物理发送后端。CAN-FD精确模型、完整RTA和硬件性能仍未完成。所有参考模型都可修改，不代表你的机器人已经定型。','small')

page('01  十分钟开始使用')
table([['步骤','操作与预期结果'],
 ['1 启动','双击项目 start.cmd，或桌面“机器人通信工作台”文件夹中的“启动软件.cmd”。保留启动窗口。'],
 ['2 打开','浏览器访问 http://127.0.0.1:8501 。页面标题为 RobotComm Studio。'],
 ['3 选模型','左栏选择“26轴六路参考”并点“载入参考模型”。显示26 / 6和CAN最忙组32.40%。'],
 ['4 选部位','点击图上的右臂彩色标记；右侧“当前部位”应变为右臂，显示5个槽位。也可用下拉选择。'],
 ['5 改参数','向下找到“单轴通信快速编辑”，把某轴命令周期从5000改为1000 μs，点“应用单轴通信参数”。'],
 ['6 看影响','本例选默认左腿第一轴修改时，最忙组由32.40%变为43.20%。未点击应用时不改变核心配置。'],
 ['7 保存','进入“工程与报告”，导出完整工程JSON和联合报告JSON。下载位置由浏览器决定。']], [87,403])
h('停止与再次启动')
p('正常停止：在启动命令窗口按 Ctrl+C。再次双击启动脚本即可重新启动。关闭浏览器标签不会自动停止后台服务；页面刷新可能新建会话，请先导出工程。')
h('三个位置')
p('项目根目录：D:/Office in desktop/通信软件构造/robot-comm-lab\n桌面入口：机器人通信工作台/\n操作书副本：项目 output/pdf/ 与桌面文件夹。','code')

page('02  机器人图与部位选择')
screenshot('V1-ui-robot.png','点击右臂引线末端的彩色标记后，右侧定位到右臂参数。图形为代码生成的参考示意。')
p('图中头/颈、腰、左右臂、左右腿分别以引线连接参数标记。标记后面的轴数来自当前工作区的 joint_parts 映射，不是画在图片里的固定数字。')
p('模型图不参与通信公式，也没有碰撞、惯量、连杆或关节运动学。下肢模板仅展示下肢；新增左右手驱动并设定部位后，会出现对应手部标记。')
h('两种选择方式')
p('方式A：点击彩色圆点，页面自动切换对应部位。方式B：使用“当前部位”下拉框。若浏览器图形选择不灵敏，直接使用下拉框即可，底层参数完全相同。')
p('切换部位只改变当前编辑对象，不修改参数；修改表格或表单后必须点击对应“应用”或“保存”按钮。','small')

page('03  可编辑参数与单位')
table([['字段','含义 / 约束'],
 ['name / part','唯一驱动槽位名；part为left_leg/right_leg/left_arm/right_arm/waist/neck/left_hand/right_hand。'],
 ['bus / node_id','总线名必须存在；同总线驱动node_id不重复。node_id不等于CAN ID，映射由协议决定。'],
 ['motor_label','电机型号备注。仅记录文字，不自动下载驱动、推测电机性能或生成供应商报文。'],
 ['命令/反馈周期 μs','分别填写正整数；1000μs=1kHz，5000μs=200Hz。两者可以不同。'],
 ['命令/反馈载荷 B','当前直观编辑器为经典CAN 0..8字节。实际报文必须包含协议开销。'],
 ['每方向帧数','1..4，命令和反馈各自每周期的帧数。非对称复杂流量请用高级CAN YAML。'],
 ['extended','是否29位ID。快速表格中更改，或在高级配置逐流设置。'],
 ['关节限值/标定','位置rad、速度rad/s、力矩Nm；min<max、最大速度/力矩>0，方向±1，零偏有限。只记录，不证明标定正确。']], [118,372])
h('增加、删除或改分组')
p('“全身驱动表”支持增删行。新增行填完所有字段后应用；最多100个驱动槽位。新增总线先在容量页的总线表建立，再把驱动分配过去。删除仍被引用的总线会报错。')
p('表格/单轴编辑器会重建该工作区的MOCK规划流与ID，并将周期抖动/相位等恢复为编辑器默认值。若已在高级YAML录入真实或复杂逐流配置，请保持在高级方式编辑，避免用简化表覆盖。','small')

page('04  模板、保存与本机器人适用性')
table([['模板','内容'],['26轴六路参考','左右腿各6、左右臂各5、腰2、颈2；六条独立CAN。以太网连接上下位机；三个SPI预算组。'],
 ['26轴四路比较','同样26驱动槽位，轮流分配为7/7/6/6。用于容量对照，不冒充已审核的布线方案。'],
 ['12轴下肢参考','双腿各6，两条CAN，适合小规模排队和参数实验。']], [125,365])
h('为什么适合硬件未定的机器人')
p('计算输入是通信参数，不要求提前选定电机品牌。型号、数量、分路、帧数、周期、链路速率和包头均可后改。真实电机协议确定后，把每周期真正需要的报文和载荷录入，再对照实测逐步校准。')
h('既有资料核查')
p('只读查阅了2026-10-27的26轴A/B/C/D方案汇报，以及2026-10-28的NVIDIA+定制RK3588方案。较新草案为上位机→Ethernet→RK3588→SPI/CAN，身体至少六路，讨论八路扩展手。原始路径和SHA-256保存在reports/robot_reference_sources.json。')
p('这些是历史设计资料，不是已冻结硬件。模板没有强制采用某种主机、控制器、供应商协议或频率。若驱动与机械关节耦合，本软件不自动把驱动槽位当作独立关节。')
h('保存习惯')
p('应用修改后立即导出完整工程JSON；载入模板会替换当前会话。保存前后可对照workspace_hash。导出配置不会保存到项目文件夹，除非你在浏览器另存时选择该目录。')

page('05  CAN容量结果怎么读')
screenshot('V1-ui-capacity.png','表格保留每条独立总线，不能用平均负载掩盖最忙组。')
table([['结果','正确解释'],['结构下界 / 保守上界','正常数据帧的理论范围，不是精确逐帧重建。IFS只计一次。'],
 ['WITHIN_PLANNING_TARGET','上界在规划目标内，默认50%；不是控制deadline或硬件验收通过。'],
 ['UPPER_BUDGET_EXHAUSTED','上界≥100%；仅凭上界超限不能一概证明真实配置必定失败。'],
 ['LOWER_DEMAND_EXCEEDS_CAPACITY','结构下界长期需求已>100%，必要容量条件失败。'],
 ['INCOMPLETE_MODEL','FD或时间来源未核实；总负载/余量/最忙组为null，不能把未知流量当成0。']], [151,339])

page('06  经典CAN公式与独立算例')
p('仅正常经典数据帧，字节数d=0..8，位速率r以bit/s输入。上界不含错误帧、重传、error-passive额外等待、USB、设备处理和未配置流量。')
p('标准帧：Llower = 47 + 8d\nLupper = 47 + 8d + floor((33 + 8d)/4)\n扩展帧：Llower = 67 + 8d\nLupper = 67 + 8d + floor((53 + 8d)/4)\nC = L/r；Ubus = sum(Ci/Ti)；Margin = 1 - Uupper','code')
table([['格式/载荷','下界 bit','上界 bit','1Mbit/s上界'],['标准/0B','47','55','55μs'],['标准/8B','111','135','135μs'],['扩展/0B','67','80','80μs'],['扩展/8B','131','160','160μs']], [155,90,90,155])
h('26轴教学例')
p('每轴命令与反馈各1个8B标准帧、各1kHz：26×2×1000×135μs=7.02，即单总线702%。四组7/7/6/6时，最忙7轴组=189%；改为200Hz后为37.8%。六路分为6/6/5/5/2/2时，200Hz最大32.4%。')
h('时间和负载精度')
p('核心使用精确有理数，报告保留分子/分母。展示整数ns时，上界向上、下界向下取整；求负载时使用未取整分数。UI百分比舍入仅用于阅读。payload bits/bitrate不是正确的线上帧时间。')

page('07  上下位机以太网规划')
p('进入“容量与链路”→“上下位机Ethernet”。可以修改上下位机文字名称、速率、每轴命令/状态字节数、每包应用头、包周期、VLAN、跳数和用户时延预算。普通UDP/IPv4与EtherCAT不同，不能混用。')
table([['参数','作用'],['bitrate','全双工链路每方向速率；命令和状态分别除以同一方向速率。'],['每轴命令/状态B','序列化记录长度，分别填写；相机/触觉等其他业务未自动包含。'],['应用头B','每个分包都重复计入。支持应用层分包，MTU固定1500，不做IP分片。'],['周期μs','以太网应用包发布周期，可与CAN发送周期不同。'],['跳数','相同速率的存储转发路径跳数，按每跳帧服务求预算。'],['排队预算','没有可信值时留未知，端到端用户预算为null，不能制造最坏保证。']], [119,371])
p('IPv4无选项头20B，UDP头8B；以太网MAC头14B、FCS4B；未标记最小MAC帧64B。线上服务再计前导/SFD8B与IFG12字节时间；VLAN头增加4B，短包可按设备选择64/68B最小MAC帧，默认68B保守补齐。','small')
p('默认26轴，命令12B/轴、状态16B/轴、应用头32B、200Hz、1Gbit/s：命令UDP载荷344B，线上410B，约0.656Mbit/s=0.0656%；状态载荷448B，线上514B，约0.8224Mbit/s=0.08224%。两个方向不能相加成单方向负载。')
p('处理、凑包、排队预算均来自用户假设。这里的服务与处理预算不能直接加到CAN时间后宣称整机端到端时延已证明。','small')

page('08  板内SPI与保守调度筛查')
h('SPI预算')
p('进入“容量与链路”→“板内SPI”。以JSON编辑组名、共享的总线列表、SPI bit/s和每CAN帧综合事务字节数。每条CAN只能属于一个SPI组，不得重复计入。')
p('USPI = sum(CAN frame rate in group) × bytes_per_CAN_frame × 8 / SPI_bitrate','code')
p('默认六路参考将bus1+bus3、bus2+bus4、bus5+bus6分成三个预算组；默认80B/帧和10Mbit/s是待测输入，不是已测驱动开销。发送对象、接收对象、TEF、寄存器读取、IRQ等是否包含，必须由真实驱动计数校准。')
h('保守忙期筛查')
p('进入“保守调度筛查”，点“运行保守筛查”。仅支持经典标准周期帧、理想优先级队列、未知/无邮箱约束；FIFO、已声明有限邮箱、sporadic和扩展帧均返回UNSUPPORTED。最多200条流。')
p('H包含优先级不低于当前流的全部流，B为低优先级最大单帧阻塞：\nL0 = B + sum(Ck)\nLn+1 = B + sum(ceil((Ln + Jk + 1ns)/Tk) × Ck)\n收敛且Ji+L≤Di才可给PASS_BOUND。','code')
p('这是任务书§7.3的悲观整体忙期充分条件，不是完整Davis修正RTA。INCONCLUSIVE只代表该条件未证明，不等于找到不可调度反例。PASS_BOUND也仅在明确假设成立时适用。')

page('09  运行时序仿真')
screenshot('V1-ui-simulation.png','实际页面：200ms窗口的六路参考仿真，释放2080帧，观察结果与解析界分开。')
p('进入“时序仿真”。起步用200ms、seed=1、失败概率0、重试0、额外服务0，点击“运行离线仿真”。完成后查看释放/完成/丢弃/晚到/积压和各节点队列水位。')
p('每条总线使用非抢占服务器，每个发送节点有独立有限队列。同刻释放先统一收集再仲裁，标准/扩展按实际仲裁字段顺序竞争；发送中的低优先级帧不会被后来高优先级帧打断。')
p('OBSERVED_ONLY表示有限窗口观察。未看到晚到不能写成WCRT证明。窗口末端在途与积压会保留，不会被自动“排空后”隐藏。')

page('10  仿真参数、事件与故障实验')
table([['参数','解释'],['duration_ms','1..10000ms；释放事件预算默认50000，上限100000。太多返回RESOURCE_LIMIT，不静默裁剪。'],['seed','相同配置/seed可复现事件；改变seed观察不同有界抖动和合成失败。'],['合成失败概率','每次完整帧尝试结束后独立抽样；不是ISO CAN位级错误模型。'],['重试上限','0..3；每次重试重新占用整帧服务+额外服务预算。'],['额外服务μs','每次尝试额外占用时间，用户假设。不是测得USB或设备处理。'],['队列策略/容量','容量页的发送节点表可改priority/fifo和有限队列容量。mailboxes未在SimPy中建模。']], [127,363])
h('事件列')
p('release_ns：实际入队释放；start_ns：开始服务；completion_ns：服务完成（本模型含IFS）；deadline_ns：实际释放+配置deadline；response_ns：完成-实际释放；queue_wait_ns：开始-释放。全部内部时间为整数ns。')
h('建议的三个实验')
p('①提高发送频率后观察QUEUE_FULL和QUEUED_AT_HORIZON。②同一节点放高低ID流，对比FIFO与priority。③失败概率设0.1、重试1，使用同一seed重复运行，对照事件完全一致。')
p('下载事件CSV和仿真JSON后，JSON保留输入、选项及workspace_hash。UI修改工程参数会清除旧仿真，避免把旧结果误认为新输入的结论。','small')

page('11  虚拟电机与两个MOCK协议')
screenshot('V1-ui-virtual.png','实际虚拟事务：返回ACTIVE与设定值回显；物理发送仍为0。')
p('进入“虚拟电机与日志”，选择mock_le（小端）或mock_be（大端），填写位置/速度/力矩，执行一次。示例限值为±1rad、±0.5rad/s、±1Nm，仅用于这个虚拟演示，独立于机器人工作区的限值记录。')
p('底层使用cantools读取DBC，python-can VirtualBus建立随机独立频道。反馈只回显量化后的设定值，不模拟电机惯量、摩擦、扭矩响应或机器人运动。VirtualBus不验证真实线速或ID仲裁。')
p('量化：0.001 SI单位，最近舍入、恰好半单位取偶数，超int16范围拒绝。独立向量seq=1,p=1,v=-0.5,e=2：LE为01 00 E8 03 0C FE D0 07；BE为00 01 03 E8 FE 0C 07 D0。该向量用于codec，超出演示动作层的力矩限值。','small')

page('12  所有权、超时与只读日志')
h('虚拟门禁')
p('一次虚拟事务创建连接→取得所有权→验证互锁→提交带有效期命令→等待反馈→关闭。默认命令TTL20ms，owner租约500ms，反馈陈旧门限50ms。错误token、过期命令、超限、序号不连续和失权均拒绝；通过门禁不表示真实安全认证。')
p('勾选“丢弃反馈（验证超时）”后再执行，预期error=TIMEOUT、state=FAULT。恢复不是自动重使能；下一次按钮操作创建一个全新的虚拟对象。页面没有长期收发线程。')
h('日志导出')
p('一次成功事务有两条原始事件：command和feedback。下载JSONL或CSV。字段包括源、方向、ID、8字节载荷、主机单调时间、时钟域和打点位置。虚拟设备没有设备时间戳，字段为null并附原因。')
h('只读回放')
p('在同一页上传本软件生成的MOCK JSONL，选择与录制相同的协议。页面显示解码表，使用滑块逐帧查看。不按原时间主动发送，也不持有物理发送句柄。当前仅支持本软件的MOCK标准经典8B日志，不支持ASC/BLF或任意真实厂商日志。')
p('index必须严格递增，主机单调时间不能回退，方向必须匹配ID，长度/字段类型必须合法，文件≤1MB。失败会给出原因，不把非法数据忽略成正常帧。')
h('不要误读')
p('ACTIVE是虚拟状态机状态，不是机器人已上电或电机动作完成。CAN ACK、驱动入队成功、设备执行是不同概念；这个演示不声称任何实物执行确认。')

page('13  工程导入、导出与命令行')
p('“工程与报告”提供完整工程JSON、联合计算报告JSON和经典CAN Markdown。完整工程保存机器人部位、型号备注、CAN配置、上下位机名称、Ethernet、SPI和说明。用“导入完整工程JSON”选择文件，再点“验证并载入工程”。')
p('联合报告保留完整输入及工作区SHA-256，子报告还有CAN配置hash。先修改、再应用、再导出；浏览器下载文件不是后台自动保存。工程文件当前≤1MB。')
h('高级CAN YAML')
p('用于自定义逐流ID、标准/扩展、周期/最小到达间隔、抖动、相位、deadline、队列和FD配置。严格拒绝未知字段、NaN、错误引用和重复ID。应用高级配置会清空SPI分组，需按新总线重新填写。')
h('命令行示例：先在项目目录打开PowerShell')
p('.\\.venv\\Scripts\\python.exe -X utf8 -m robot_comm_lab.cli workspace-report configs/examples/humanoid_26_6can.workspace.json\n\n.\\.venv\\Scripts\\python.exe -X utf8 -m robot_comm_lab.cli plan configs/examples/classical_demo.yaml\n\n.\\.venv\\Scripts\\python.exe -X utf8 -m robot_comm_lab.cli simulate configs/examples/classical_demo.yaml --duration-ms 200 --seed 1\n\n.\\.venv\\Scripts\\python.exe -X utf8 -m robot_comm_lab.cli sdk-demo --variant mock_be','code')
p('返回0表示命令完成，不表示容量或deadline通过；2表示输入错误；3表示模型不完整、不支持或资源预算不足。核心与UI共用同一实现。','small')

page('14  常见问题与复现实验')
table([['现象','处理'],['页面打不开','确认启动窗口仍运行，地址为127.0.0.1:8501；端口被已运行实例占用时先用该实例。不要同时启动多个服务。'],['中文路径启动失败','使用setup.ps1的普通安装方式，不用editable uv sync。保留项目内Python3.11和UTF-8启动参数。'],['改表后指标没变','确认点击对应应用按钮；尚未应用的编辑不进入计算。检查周期μs与频率Hz有没有混淆。'],['删除总线失败','先把驱动、节点、业务流和SPI组引用迁移，再删除；错误路径指出引用位置。'],['模型不完整','检查FD标记或timing_source。FD尚未核实，不能通过改变标签伪装成经典帧。'],['仿真RESOURCE_LIMIT','缩短窗口、降低频率、减少突发/流数；不要把截断结果当完整仿真。'],['日志解码不对','选择与生成时相同的mock_le/mock_be；当前不接受真实厂商日志。'],['保存了限值但演示未变','机器人参数记录与独立MOCK SDK演示分离，后者固定演示限值，不能混称真实动作层。']], [119,371])
h('源码更改或迁移新机器')
p('在项目目录运行 powershell -ExecutionPolicy Bypass -File .\\setup.ps1 。需已安装uv并能联网；依赖使用uv.lock。虚拟环境、缓存和Python位于项目目录。生成PDF需要额外docs依赖，平时使用预生成操作书不需要。')

page('15  测试证据与交付边界')
p('本轮开发时自动回归102项通过；包含旧M0/M1回归与新增模板、以太网手算、SimPy仲裁/非抢占/FIFO/队列/故障、MOCK独立字节向量、TTL/租约/序列/陈旧反馈、日志校验和工作台导航。最终结果以reports/V1-tests.xml为准。')
p('真实浏览器已验证：点击机器人右臂定位到5轴参数；查看六路容量；200ms仿真释放2080帧；运行虚拟事务返回ACTIVE；导出完整工程。页面截图随交付保存。')
table([['能力','当前状态'],['配置与经典CAN容量','已实现并通过独立手算验收。'],['Ethernet与SPI','可编辑的用户假设预算；不是实测或通用网络最坏时延证明。'],['SimPy','有界帧级观察模型；邮箱、USB、真实CAN错误状态未建模。'],['MOCK SDK与只读日志','已实现两个虚构字节布局、一次有界虚拟事务、JSONL/CSV及逐帧解码。'],['ISO FD与完整RTA','未完成。FD返回未核实；仅有受限保守忙期充分条件。'],['实物/供应商/动力学','未实现物理后端、真实协议、电机动作、Ubuntu验收或整机动力学。']], [124,366])
p('这是可运行的离线首版，不是整本任务书M0-M8全部完成。后续依照任务书补独立证据、供应商协议与实际硬件接口；不以美观界面替代公式和实测。')

page('16  来源、文件索引与下一步')
table([['文件','用途'],['README.md / setup.ps1 / start.cmd','安装、启动与当前能力范围。'],['docs/calculations.md','经典CAN公式与手算。'],['docs/机器人适用性与参考核查.md','历史设计、模型适用性、外部资料与未核实项。'],['schemas/*.json','配置与工程模式；跨字段语义仍需核心校验。'],['protocols/mock_joint_v1、v2','MOCK DBC、独立向量和协议说明。'],['reports/V1-tests.xml','最终自动测试证据。'],['reports/manifest.json','版本与文件SHA-256。'],['configs/examples/*.workspace.json','三个可编辑参考工程。']], [172,318])
h('公开资料')
p('SimPy: simpy.readthedocs.io/en/stable/api_reference/simpy.core.html\nVirtualBus: python-can.readthedocs.io/en/stable/interfaces/virtual.html\ncantools: cantools.readthedocs.io/en/latest/\nUDP: datatracker.ietf.org/doc/html/rfc768\nIPv4: datatracker.ietf.org/doc/html/rfc791\nEtherCAT边界: ethercat.org/technology/\n经典帧结构交叉核对: Linux v6.12 include/linux/can/length.h','small')
h('把示例逐步变成你的机器人')
p('保留现有参数化工程，逐步替换真实报文字节数、周期、驱动分路和测得链路开销；保留来源与版本。供应商协议有独立示例后再接纯codec，硬件接口实现与实际台架另行验收。型号尚未确定时，可先比较候选参数范围，不需要停止软件使用。')
p('操作建议：先完成一个部位的参数变更和工程导出，再做一次相同seed的重复仿真，最后验证MOCK超时。理解这三条路径后再扩展全身。')

doc=SimpleDocTemplate(str(OUT),pagesize=A4,leftMargin=52,rightMargin=52,topMargin=60,bottomMargin=49,
    title='机器人通信工作台 操作手册 v1.0.0',author='RobotComm Studio project')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(OUT)
