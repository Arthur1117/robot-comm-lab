# 第三方依赖说明（M0）

锁定版本、下载来源和校验和见 uv.lock；实际安装环境及每个依赖的许可证元数据见 reports/dependencies.json。

直接运行依赖：Pydantic（MIT）、PyYAML（MIT）。可选 UI：Streamlit（Apache-2.0）。开发验证：pytest（MIT）、jsonschema（MIT）；构建：hatchling（MIT）。对应依赖包的 dist-info/LICENSE 或 licenses 目录保留在项目虚拟环境中。

本阶段交付为本地开发工程，不是已完成许可审计的二进制发行包。部分上游仅提供 SPDX 表达式或 classifier，自动生成清单保留原始字段。正式打包分发前需逐项整理传递依赖的 LICENSE/NOTICE；不能将整个工程与所有依赖统一宣称为 MIT。

v1.0 已集成 python-can（LGPL-3.0）、cantools（MIT）、SimPy（MIT）和Plotly（MIT）。python-can仅调用明确的VirtualBus，没有打包厂家驱动或DLL。PDF构建使用ReportLab、pypdf，开发环境另有PyMuPDF相关依赖；具体许可表达式与许可证文件位置以reports/dependencies.json及每个包的LICENSE/NOTICE为准。源码包不内嵌虚拟环境或第三方源码；正式分发二进制前仍需完成逐项许可整理。

M1 未新增第三方运行依赖。Linux 内核长度文件（GPL-2.0）的字段说明用于数学结构交叉参考，未将其源代码或宏集成进本项目。
