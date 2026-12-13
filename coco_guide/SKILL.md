---
name: coco-guide
description: coco 봇 자신의 설정, 스레드 명령, 리로드 범위와 연결 문제를 묻는 질문에 답할 때 사용합니다. 모델, MCP 서버, 스킬, 확장, 시스템 프롬프트, 프로필의 현재 값 확인과 변경 방법, 실행 중 메시지와 중지, 명령 확인 버튼, 예약 작업, 발화자 표시, `기록` 명령, Slack 기능을 켜고 새로 만드는 방법 안내를 포함합니다.
metadata:
  type: prompt-bundle
  version: "1.0"
---

## 답변 원칙

- 설명과 확인만 합니다. 설정 파일, 시스템 프롬프트, 스킬과 코드 파일을 `write_file`이나 `run_command`로 수정하지 않습니다.
- 수정을 요청받으면 바꿀 파일, 항목, 값과 반영 방법(리로드 또는 재시작)을 안내합니다. 모델 변경은 `모델` 명령을 안내합니다.
- `.env`의 키와 토큰은 읽거나 출력하지 않습니다. 키와 토큰의 설정 여부는 터미널에서 `python slack_app.py --check`로 확인하도록 안내합니다.
- 현재 값은 추측하지 않고 아래 파일을 `read_file`로 읽어 답합니다. 모델명과 실행 환경은 시스템 프롬프트에도 있습니다.
- 자세한 절차가 필요하면 `slack_setup.md`의 해당 절을 읽고 요약합니다.
- 답변에는 파일 경로, 항목 이름과 반영 방법을 함께 적습니다.
- 예약을 만들거나 취소해 달라는 요청은 이 스킬의 안내 대상이 아닙니다. `schedule_task`, `list_scheduled_tasks`, `cancel_scheduled_task`, `follow_up` 도구로 바로 처리합니다.

## 파일 구성

경로는 작업 폴더 기준입니다.

| 파일 | 내용 |
| --- | --- |
| `.env` | API 키와 Slack 토큰. 읽지 않습니다 |
| `agent_settings.yaml` | 모델, 플랫폼별 연결 정보, 확장, MCP 선택, 기본 채널, 프로필 |
| `system_prompt.md` | 기본 시스템 프롬프트 |
| `mcp_servers.json` | 연결할 수 있는 MCP 서버 목록과 실행 설정 |
| `skills/<폴더>/SKILL.md` | 스킬 지침. 폴더를 추가하면 스킬이 늘어납니다 |
| `profiles/<이름>/` | 프로필 봇의 `agent_settings.yaml`, `.env`, `system_prompt.md`, `mcp_servers.json`과 스킬 |
| `slack_setup.md` | Slack 앱 설정, 실행, 명령과 문제 해결 안내 |
| `outputs/slack_mcp_server.log` | 봇이 실행한 Slack MCP 서버의 로그 |
| `outputs/slack_jobs.json` | 예약 작업과 후속 확인 목록. 직접 고치지 않고 대화로 등록하고 취소합니다 |
| `outputs/slack_inbox.db` | 받은 메시지의 인박스. 봇이 꺼져 처리하지 못한 메시지를 다시 시작할 때 이어서 처리합니다 |
| `agent_lib/slack_approval.py` | 명령 확인의 차단과 확인 패턴 |
| `agent_lib/slack_<이름>.py` | `slack.features`로 켜는 Slack 기능 파일 하나 |
| `agent_lib/slack_example.py` | 새 Slack 기능을 만들 때 복사하는 예시 |
| `scripts/check_slack_feature.py` | Slack 기능 파일의 형식과 동작 확인 |

## agent_settings.yaml 항목

키와 토큰은 `.env`에 두고, 이 파일에는 키의 이름만 적습니다.

| 항목 | 의미 |
| --- | --- |
| `model.platform` | 대화 모델 플랫폼: `openrouter`, `llamacpp`, `vllm` |
| `model.name` | 대화 모델. 생략하면 `connections`에 지정한 플랫폼의 기본 모델을 사용합니다 |
| `model.options` | 모델 호출 옵션(예: `max_tokens`, `reasoning`) |
| `connections.<플랫폼>.base_url`, `connections.<플랫폼>.model` | 플랫폼별 서버 주소와 기본 모델 |
| `connections.<플랫폼>.api_key`, `connections.<플랫폼>.api_key_env` | 인증 값, 또는 `.env`에 입력한 키의 이름 |
| `vision_model` | 이미지 분석 도구의 OpenRouter 모델 |
| `extensions` | 연결할 확장 모듈: `skills`, `context_middleware`, `summarization`, `memory`, `mem0_memory`, `retrieval` |
| `mcp_servers` | 연결할 MCP 서버 이름. `mcp_servers.json`에 등록된 이름을 목록으로 적고, 빈 목록은 연결을 생략합니다 |
| `profile` | 사용할 프로필 폴더(예: `profiles/researcher`). 빈 값이면 루트 에이전트를 실행합니다 |
| `engine` | (Deep 판) 에이전트 구성: `basic`(create_agent) 또는 `deep`(create_deep_agent) |
| `backend` | (Deep 판) Deep Agent의 파일 백엔드: `filesystem`(파일 도구) 또는 `local_shell`(파일 도구와 `execute` 명령 실행) |
| `slack.default_channel_id` | Slack MCP 도구의 기본 채널. 비어 있으면 Slack 도구가 DRY-RUN 응답을 반환합니다 |
| `slack.features` | 켤 Slack 기능: `trace`(`기록` 명령), `approval`(명령 확인), `schedule`(예약 작업), `example`(예시). 항목이 없으면 `trace`, `approval`, `schedule`을 켭니다 |

프로필 폴더의 `agent_settings.yaml`과 `.env`에 적은 항목은 루트의 같은 항목을 덮어쓰고, 적지 않은 항목은 루트 값을 사용합니다. `connections`는 플랫폼 단위로 합칩니다. `extensions`, `mcp_servers`, `engine`, `backend`는 물려받지 않고 프로필 폴더의 값만 사용합니다. 프로필에 `slack`을 적으면 `slack` 묶음 전체를 프로필 값으로 바꾸므로 `default_channel_id`와 `features`를 함께 적습니다.

## 스레드 명령

| 명령 | 동작 |
| --- | --- |
| `중지`, `멈춰`, `stop` | 이 스레드에서 실행 중인 요청을 바로 멈춥니다. 멈춘 뒤에도 같은 스레드에서 대화를 이어 갈 수 있습니다 |
| `리로드`, `새로고침`, `reload` | 진행 중인 요청이 끝난 뒤 설정, 도구, 확장, 스킬과 프롬프트를 다시 읽습니다 |
| `모델` | 현재 모델을 표시합니다 |
| `모델 <모델명>`, `모델 <플랫폼> [모델명]` | 서버의 모델 목록을 확인한 뒤 실행 중인 설정 파일(루트 또는 프로필)의 `model` 항목에 저장하고 리로드합니다 |
| `출력모드 1/2/3` | 이 스레드의 표시 방식을 `final`, `compact`, `verbose`로 바꿉니다 |
| `기록`, `trace` | 이 스레드의 직전 실행에서 모델 호출과 도구 실행의 순서, 시간, 토큰 수와 도구 인자를 표시합니다. `trace` 기능이 켜져 있을 때 사용합니다 |
| `도움말` | 명령 목록을 표시합니다. 켜진 Slack 기능이 추가한 명령도 함께 표시합니다 |

봇을 실행한 터미널에서는 `R`과 Enter로 리로드하고 `Ctrl+C`로 종료합니다.

## 봇 기능

| 기능 | 동작 |
| --- | --- |
| 실행 중 메시지 | 봇이 답하는 동안 같은 스레드에 보낸 메시지에 👀를 달고, 다음 모델 호출에 `[작업 중에 받은 추가 메시지]`로 추가합니다. 답을 마친 뒤에 도착한 메시지는 이어서 처리합니다. 메시지는 먼저 인박스에 기록하므로 실행 도중 봇이 꺼져도 다시 시작할 때 이어서 처리합니다 |
| 발화자 표시 | 메시지 앞에 `[표시 이름 <@사용자 ID>]`를 붙여 전달합니다. 사람들이 대화하던 스레드 중간에서 처음 멘션되면 앞선 메시지를 최대 30개 읽습니다 |
| 명령 확인 | 셸 명령을 `agent_lib/slack_approval.py`의 패턴으로 나눕니다. `rm -rf /`, `mkfs`, `shutdown` 같은 명령은 묻지 않고 거부하고, `rm`, `mv`, `sudo`, `pip install`, `git push` 같은 명령은 [허용] [거부] 버튼을 표시합니다 |
| 기록 | 모델 호출과 도구 실행을 감싸는 미들웨어가 스레드마다 마지막 실행만 메모리에 남깁니다. 봇을 다시 시작하면 지워집니다 |
| 예약 작업 | `2026-12-01 09:00`(한 번), `매일 09:00`, `매주 월 09:00` 형식으로 예약합니다. 예약 시각에 새 대화로 실행하고 결과를 예약을 요청한 스레드에 올리며, 그 스레드의 대화 기록에도 추가합니다 |
| 후속 확인 | 지금 끝나지 않은 일은 에이전트가 `follow_up`으로 1분~7일 뒤에 같은 스레드의 대화를 이어서 확인합니다. 알릴 변화가 있을 때만 결과를 올리고, 한 스레드에 하나만 둡니다 |

- 확인 버튼은 명령을 요청한 사람만 누를 수 있고 응답 시간 제한이 없습니다. 실행은 확인 요청에서 멈춰 대화 기록에 저장되므로, 봇을 다시 시작한 뒤에 눌러도 이어서 실행합니다. 버튼을 누르기 전에 새 메시지를 보내면 확인 요청은 취소됩니다. 예약 작업과 후속 확인에서는 묻지 않고 거부합니다. Deep 판의 `execute`와 서브에이전트(`task`)가 실행하는 명령도 같은 기준으로 확인합니다.
- 예약 시각은 봇을 실행하는 PC의 현지 시각이며, 봇이 실행 중일 때 1분마다 확인합니다. 보고할 내용이 없으면 게시하지 않습니다. 예약 작업 안에서는 새 예약과 후속 확인을 만들지 않습니다.
- 패턴 목록은 흔한 실수를 막는 장치이며 보안 경계가 아닙니다.
- 실행 중 메시지와 발화자 표시는 항상 동작합니다. 기록, 명령 확인과 예약 작업은 `slack.features`로 켜고 끕니다. `approval`을 빼면 셸 명령을 확인 없이 실행하며 봇 시작 시 터미널에 경고가 표시됩니다.

## Slack 기능 만들기

새 기능을 만들고 싶다는 질문에는 `slack_setup.md`의 5-6절을 읽고 다음 순서를 안내합니다. 파일을 대신 만들지 않습니다.

1. `agent_lib/slack_example.py`를 `agent_lib/slack_<새 이름>.py`로 복사합니다.
2. `register(bot)`가 반환하는 사전에서 `tools`, `middleware`, `commands`, `buttons`, `background` 중 필요한 항목만 남깁니다.
3. `python scripts/check_slack_feature.py <새 이름>`으로 확인합니다.
4. `slack.features`에 이름을 추가하고 봇을 재시작합니다.

노트북에서도 쓰는 도구와 미들웨어는 `extensions`의 확장 모듈로 만들고, Slack 명령, 버튼, 봇이 켜져 있는 동안 도는 작업이 필요할 때 Slack 기능으로 만듭니다.

## 변경 사항의 반영

| 바꾼 것 | 반영 방법 |
| --- | --- |
| 대화 모델 | `모델` 명령. `model.options`는 설정 파일을 고친 뒤 `리로드` |
| `vision_model` | 다음 이미지 분석부터 적용 |
| `system_prompt.md`, 스킬 추가와 수정, `extensions`, `tools.py`, 확장 모듈 코드 | `리로드` |
| `mcp_servers`, `mcp_servers.json`, `profile`, `.env`의 키와 토큰, `slack_app.py`, `slack.features`, `agent_lib/slack_<이름>.py`(명령 확인 패턴 포함) | 봇 재시작: `Ctrl+C` 후 `python slack_app.py` |
| `slack.default_channel_id` | Slack MCP 서버 재시작. 봇이 서버를 실행했다면 봇 재시작 |

대화 기록, 저장된 사용자 메모리, 예약 작업과 후속 확인, 처리하지 못한 메시지와 확인 요청은 리로드와 재시작 뒤에도 유지됩니다.

## 확인 절차

- 모델: 시스템 프롬프트의 모델명과 `agent_settings.yaml`의 `model`, 해당 플랫폼의 `connections` 항목을 확인합니다. 프로필 봇은 프로필 폴더의 설정 파일도 함께 읽습니다.
- MCP 서버: `mcp_servers`와 `mcp_servers.json`을 읽습니다. 실제 연결 여부는 봇 시작 요약의 `연결 실패 MCP` 줄이나 `python slack_app.py --check`로 확인합니다.
- 스킬: `list_files`로 `skills` 폴더를 조회합니다.
- 확장과 프로필: `extensions`와 `profile`을 읽습니다. 프로필을 지정하면 프로필 폴더의 `extensions`와 `mcp_servers`를 사용합니다.
- 예약 작업과 후속 확인: `list_scheduled_tasks`로 이 채널의 예약을 조회합니다.
- Slack 기능: `slack.features`를 읽습니다. 항목이 없으면 기본값(`trace`, `approval`, `schedule`)입니다. 실제로 연결된 기능은 봇 시작 시 터미널의 `Slack 기능 연결:` 줄로 확인합니다.

## 연결 문제

먼저 `python slack_app.py --check`를 안내합니다. 실패 항목마다 고칠 방법을 출력합니다.

| 증상 | 확인할 것 |
| --- | --- |
| 멘션에 응답하지 않음 | 봇의 채널 초대, 두 토큰의 종류 |
| Slack 도구가 `DRY-RUN` 응답 | `slack.default_channel_id`와 봇 토큰, Slack MCP 서버 재시작 |
| MCP 서버 연결 실패 | 서버 이름, Node.js 설치(`npx` 서버), `outputs/slack_mcp_server.log` |
| 모델 오류 | 로컬 서버 실행 여부, `connections.<플랫폼>`의 `base_url`과 `model` |
| 확인 버튼을 눌러도 반응 없음 | Slack 앱의 Interactivity & Shortcuts에서 Interactivity 켜기. 이전 매니페스트로 만든 앱은 꺼져 있습니다 |
| 실행 중 메시지에 👀가 달리지 않음 | `reactions:write` 권한과 앱 재설치 |
| 발화자가 이름 대신 ID로 표시됨 | `users:read` 권한과 앱 재설치 |
| 봇이 시작하지 않고 `agent_lib/slack_<이름>.py가 없습니다` 오류 | `slack.features`의 이름 철자 |
| `기록`이 명령으로 처리되지 않고 답변됨 | `slack.features`에 `trace`가 있는지와 봇 재시작 |
| 예약 작업이 실행되지 않음 | 예약 시각에 봇이 실행 중이었는지, 봇을 실행하는 PC의 시각, `list_scheduled_tasks`의 다음 실행 시각 |

그 밖의 증상은 `slack_setup.md`의 연결 확인 절을 읽고 안내합니다.
