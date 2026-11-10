"""Command line entry; JSON output is shared with the UI."""

import argparse
import json
from pathlib import Path

from pydantic import ValidationError

from .config import ConfigInputError, ProjectConfig, error_report, load_config, validation_report
from .planning import markdown_report, plan


def main():
    parser = argparse.ArgumentParser(description="机器人通信实验室：离线配置与经典 CAN 容量规划")
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="验证 YAML 配置，不打开硬件")
    validate.add_argument("config", type=Path)
    commands.add_parser("schema", help="向标准输出生成 JSON Schema")
    planner = commands.add_parser("plan", help="经典 CAN 容量与现有分组报告，不打开硬件")
    planner.add_argument("config", type=Path)
    planner.add_argument("--format", choices=("json", "markdown"), default="json")
    workspace = commands.add_parser('workspace-report', help='完整工程的CAN/Ethernet/SPI报告')
    workspace.add_argument('config',type=Path)
    simulation = commands.add_parser('simulate', help='仅经典CAN的离线SimPy仿真')
    simulation.add_argument('config',type=Path)
    simulation.add_argument('--duration-ms',type=int,default=200)
    simulation.add_argument('--seed',type=int,default=1)
    sdk=commands.add_parser('sdk-demo',help='一次MOCK_ONLY虚拟事务')
    sdk.add_argument('--variant',choices=('mock_le','mock_be'),default='mock_le')
    replay=commands.add_parser('replay',help='只读MOCK日志解码')
    replay.add_argument('config',type=Path)
    replay.add_argument('--variant',choices=('mock_le','mock_be'),default='mock_le')
    capture=commands.add_parser('capture-import',help='真实ASC/MD3568 CSV只读导入与分析')
    capture.add_argument('files',type=Path,nargs='+')
    capture.add_argument('--output-dir',type=Path,default=Path('data/sessions'))
    report=commands.add_parser('capture-report',help='从本地索引输出真实采集分析')
    report.add_argument('database',type=Path)
    args = parser.parse_args()
    if args.command == "schema":
        print(json.dumps(ProjectConfig.model_json_schema(), ensure_ascii=False, indent=2))
        return 0
    try:
        if args.command=='capture-import':
            from .capture import build_capture
            from .capture_analysis import summarize
            db=build_capture(args.files,args.output_dir)
            result={'database':str(db),'analysis':summarize(db),'physical_tx_count':0,'status':'FILE_ONLY'}
        elif args.command=='capture-report':
            from .capture_analysis import summarize
            result=summarize(args.database)
        elif args.command=='workspace-report':
            from .workbench import Workspace, workspace_report
            raw=args.config.read_bytes()
            if len(raw)>1_000_000: raise ConfigInputError('工程上限1MB')
            result=workspace_report(Workspace.model_validate(json.loads(raw)))
        elif args.command=='simulate':
            from .simulation import simulate, SimOptions
            result=simulate(load_config(args.config),SimOptions(duration_ms=args.duration_ms,seed=args.seed))
        elif args.command=='sdk-demo':
            from .mock_sdk import virtual_demo
            result=virtual_demo(args.variant)
        elif args.command=='replay':
            from .replay import parse_log
            result={'status':'READ_ONLY','frames':parse_log(args.config.read_text(encoding='utf-8-sig'),args.variant),'physical_tx_count':0}
        else:
            config = load_config(args.config)
            result = plan(config) if args.command == "plan" else validation_report(config)
        code = 3 if result.get('status') in ('INCOMPLETE_MODEL','UNSUPPORTED','RESOURCE_LIMIT') else 0
    except (OSError, UnicodeError, ValueError) as exc:
        result, code = error_report(exc), 2
    if args.command == "plan" and args.format == "markdown" and code != 2:
        print(markdown_report(result))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
