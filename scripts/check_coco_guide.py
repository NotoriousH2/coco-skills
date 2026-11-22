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
    for name in sorted(names):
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

    commands = constant_sets(project / "agent_lib/slack_commands.py", {"RELOAD_COMMANDS", "MODEL_COMMANDS"})
    for name in ("RELOAD_COMMANDS", "MODEL_COMMANDS"):
        for command in commands.get(name, set()) - {"model"}:
            if f"`{command}" not in body:
                errors.append(f"스킬에 없는 스레드 명령: {command}")
    handler = (project / "agent_lib/slack_commands.py").read_text(encoding="utf-8")
    for command in ("출력모드", "도움말"):
        if f'"{command}"' not in handler:
            errors.append(f"봇 코드에 없는 명령: {command}")

    for path in ("agent_settings.yaml", "system_prompt.md", "mcp_servers.json", "slack_setup.md", "slack_app.py",
                 "tools.py", "skills", "profiles"):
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
