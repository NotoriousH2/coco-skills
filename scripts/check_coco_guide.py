"""coco-guide 스킬이 과정 프로젝트의 실제 설정 항목, 명령과 파일에 맞는지 검사합니다.

사용법: python scripts/check_coco_guide.py <과정 프로젝트 폴더>
"""

import ast
from pathlib import Path
import re
import sys

import yaml

SKILL = Path(__file__).resolve().parent.parent / "coco_guide" / "SKILL.md"


def constant_sets(path, names):
    """모듈 최상위의 집합 상수를 읽습니다."""
    values = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in names:
            values[node.targets[0].id] = set(ast.literal_eval(node.value))
    return values


def has_setting(settings, name):
    """`model.name`처럼 점으로 이은 이름이 설정에 있는지 확인합니다. `<플랫폼>`은 모든 플랫폼을 뜻합니다.

    생략할 수 있는 항목(model.name, model.options, api_key와 api_key_env)은 어느 한 곳에만 있어도 됩니다.
    """
    parts = name.split(".")
    if parts[0] not in settings:
        return False
    if parts[0] == "model":
        return len(parts) == 1 or parts[1] in ("platform", "name", "options")
    value = settings[parts[0]]
    for part in parts[1:]:
        if not isinstance(value, dict):
            return False
        if part == "<플랫폼>":
            items = [item for item in value.values() if isinstance(item, dict)]
            rest = parts[parts.index(part) + 1:]
            return bool(items) and all(any(field in item for item in items) for field in rest)
        if part not in value:
            return False
        value = value[part]
    return True


def main(project):
    project = Path(project).resolve()
    text = SKILL.read_text(encoding="utf-8")
    front, body = text.split("---", 2)[1:]
    metadata = yaml.safe_load(front)
    errors = []
    if metadata.get("name") != "coco-guide" or not metadata.get("description"):
        errors.append("frontmatter의 name과 description을 확인하세요.")

    settings = yaml.safe_load((project / "agent_settings.yaml").read_text(encoding="utf-8"))
    section = body.split("## agent_settings.yaml 항목", 1)[1].split("\n## ", 1)[0]
    names = set(re.findall(r"^\| `([^`]+)`", section, re.M))
    names |= set(re.findall(r"^\| `[^`]+`, `([^`]+)`", section, re.M))
    # '(Deep 판)'으로 표시한 항목은 deep-agents 브랜치에만 있으므로 없어도 됩니다.
    optional = set(re.findall(r"^\| `([^`]+)` \| \(Deep 판\)", section, re.M))
    for name in sorted(names - optional):
        if not has_setting(settings, name):
            errors.append(f"agent_settings.yaml에 없는 항목: {name}")
    missing = set(settings) - {name.split(".")[0] for name in names}
    if missing:
        errors.append("스킬에 설명하지 않은 설정 항목: " + ", ".join(sorted(missing)))
    old = sorted(set(re.findall(r"`([A-Z][A-Z0-9]*_[A-Z0-9_]+)`", body)) - {"SLACK_BOT_TOKEN", "SLACK_APP_TOKEN"})
    if old:
        errors.append("이전 형식의 설정 이름: " + ", ".join(old))
    if "agent.json" in body:
        errors.append("이전 형식의 프로필 파일: agent.json")

    command_names = ("RELOAD_COMMANDS", "MODEL_COMMANDS", "STOP_COMMANDS")
    commands = constant_sets(project / "agent_lib/slack_commands.py", set(command_names))
    for name in command_names:
        if name not in commands:
            errors.append(f"slack_commands.py에 없는 명령 목록: {name}")
        for command in commands.get(name, set()) - {"model"}:
            if f"`{command}" not in body:
                errors.append(f"스킬에 없는 스레드 명령: {command}")
    handler = (project / "agent_lib/slack_commands.py").read_text(encoding="utf-8")
    for command in ("출력모드", "도움말"):
        if f'"{command}"' not in handler:
            errors.append(f"봇 코드에 없는 명령: {command}")

    schedule_path = project / "agent_lib/slack_schedule.py"
    if not schedule_path.is_file():
        errors.append("프로젝트에 없는 경로: agent_lib/slack_schedule.py")
    else:
        schedule = schedule_path.read_text(encoding="utf-8")
        for name in ("schedule_task", "list_scheduled_tasks", "cancel_scheduled_task"):
            if f"def {name}(" not in schedule:
                errors.append(f"slack_schedule.py에 없는 예약 도구: {name}")
            elif f"`{name}`" not in body:
                errors.append(f"스킬에 없는 예약 도구: {name}")
        jobs_path = re.search(r'JOBS_PATH = PROJECT_DIR / "([^"]+)"', schedule)
        if not jobs_path or f"`{jobs_path.group(1)}`" not in body:
            errors.append("스킬의 예약 파일 경로가 slack_schedule.py의 JOBS_PATH와 다릅니다.")
    features = (settings.get("slack") or {}).get("features") or []  # 없으면 위의 항목 검사가 알립니다.
    for name in [*features, "example"]:
        if not (project / f"agent_lib/slack_{name}.py").is_file():
            errors.append(f"프로젝트에 없는 Slack 기능: agent_lib/slack_{name}.py")
        elif f"`{name}`" not in body:
            errors.append(f"스킬에 없는 Slack 기능: {name}")
    trace_path = project / "agent_lib/slack_trace.py"
    if trace_path.is_file():
        for command in constant_sets(trace_path, {"TRACE_COMMANDS"}).get("TRACE_COMMANDS", set()):
            if f"`{command}`" not in body:
                errors.append(f"스킬에 없는 스레드 명령: {command}")
    if "scripts/check_slack_feature.py" not in body or not (project / "scripts/check_slack_feature.py").is_file():
        errors.append("Slack 기능 검사기 scripts/check_slack_feature.py의 안내나 파일이 없습니다.")
    manifest = yaml.safe_load((project / "slack_manifest.json").read_text(encoding="utf-8"))
    if not manifest["settings"].get("interactivity", {}).get("is_enabled"):
        errors.append("slack_manifest.json에서 Interactivity가 꺼져 있습니다.")

    for path in ("agent_settings.yaml", "system_prompt.md", "mcp_servers.json", "slack_setup.md", "slack_app.py",
                 "tools.py", "skills", "profiles", "agent_lib/slack_approval.py"):
        if not (project / path).exists():
            errors.append(f"프로젝트에 없는 경로: {path}")
    servers = yaml.safe_load((project / "mcp_servers.json").read_text(encoding="utf-8"))["mcpServers"]
    for module in ("skills", "context_middleware", "summarization", "memory", "retrieval"):
        if not (project / f"{module}.py").is_file():
            errors.append(f"프로젝트에 없는 확장 모듈: {module}")
    if "slack" not in servers:
        errors.append("mcp_servers.json에 slack 서버가 없습니다.")

    if errors:
        print("\n".join(errors))
        return 1
    print("coco-guide 검사를 통과했습니다.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
