"""Measure 100-stream core workload; UI rendering and startup are separate."""

import json
import platform
from pathlib import Path
from time import perf_counter_ns

from robot_comm_lab import __version__
from robot_comm_lab.config import ProjectConfig
from robot_comm_lab.planning import plan
from robot_comm_lab.scenarios import TeachingScenario, teaching_config

config = teaching_config(TeachingScenario(joints=50, bus_count=4, period_us=5000))
data = config.model_dump()
elapsed_ms = []
for _ in range(10):
    start = perf_counter_ns()
    result = plan(ProjectConfig.model_validate(data))
    elapsed_ms.append((perf_counter_ns() - start) / 1_000_000)
assert len(result["streams"]) == 100
evidence = {"software_version": __version__, "python": platform.python_version(),
            "os": platform.platform(), "processor": platform.processor(),
            "stream_count": 100, "samples_ms": elapsed_ms, "max_ms": max(elapsed_ms),
            "min_ms": min(elapsed_ms), "target_ms": 1000,
            "core_target_met_in_these_samples": max(elapsed_ms) <= 1000,
            "scope": "100-stream input validation + plan (including result metadata and hash); 10 sequential samples",
            "excluded": ["interpreter/dependency startup", "YAML parsing", "Streamlit rendering", "browser rendering"],
            "config_hash": result["config_hash"]}
Path("reports/M1-benchmark.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(evidence, ensure_ascii=False, indent=2))
