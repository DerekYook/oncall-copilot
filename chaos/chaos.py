"""장애 주입 CLI (뼈대).

사용:
    uv run chaos/chaos.py list
    uv run chaos/chaos.py inject oom-recommendation
    uv run chaos/chaos.py revert oom-recommendation
"""

import argparse
import shlex
import subprocess
import sys
from pathlib import Path

import yaml

SCENARIOS_FILE = Path(__file__).parent.parent / "scenarios" / "scenarios.yaml"
DEMO_CONTEXT = "kind-oncall-demo"


def load() -> dict:
    return yaml.safe_load(SCENARIOS_FILE.read_text(encoding="utf-8"))


def find(data: dict, scenario_id: str) -> dict:
    for s in data["scenarios"]:
        if s["id"] == scenario_id:
            return s
    sys.exit(f"unknown scenario: {scenario_id}")


def run(commands: list[str], namespace: str) -> None:
    for cmd in commands:
        argv = shlex.split(cmd.replace("{ns}", namespace))
        print("$", " ".join(argv))
        # TODO 1: 명령 실행하고, 실패하면 멈추기
        #   힌트: subprocess.run(argv), returncode
        #   생각해 볼 것: 왜 shell=True 를 쓰지 않을까?
        _ = subprocess


def check_context() -> None:
    # TODO 2: 현재 kubectl context 가 DEMO_CONTEXT 가 아니면 종료하기
    #   회사 클러스터에 장애를 넣는 사고를 막는 장치. 블로그에 "왜 넣었는지" 쓰기 좋은 부분.
    #   힌트: kubectl config current-context
    pass


def record(action: str, scenario_id: str) -> None:
    # TODO 3: 언제 무엇을 주입/복구했는지 파일에 남기기 (예: .chaos/history.jsonl)
    #   나중에 "AI가 원인을 몇 분 만에 찾았나"를 잴 때 정답 시각이 됩니다.
    pass


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["list", "inject", "revert"])
    parser.add_argument("scenario", nargs="?")
    args = parser.parse_args()

    data = load()
    if args.action == "list":
        for s in data["scenarios"]:
            print(f"{s['id']:<24} {s['title']}")
        return

    if not args.scenario:
        sys.exit("scenario id required")
    scenario = find(data, args.scenario)
    check_context()
    run(scenario[args.action], data["namespace"])
    record(args.action, scenario["id"])


if __name__ == "__main__":
    main()
