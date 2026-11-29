# coco 봇 전용 스킬

과정 실습 배포본에는 넣지 않는 coco Slack 봇용 스킬입니다.

| 폴더 | 스킬 | 내용 |
| --- | --- | --- |
| `coco_guide` | `coco-guide` | 봇 자신의 설정, 스레드 명령, 리로드 범위, 실행 중 메시지와 중지, 명령 확인, 예약 작업과 연결 문제 안내. 설정을 확인하고 설명만 하며 파일은 수정하지 않습니다 |

## 설치

과정 프로젝트의 `skills/` 아래에 폴더를 복사하고, `agent_settings.yaml`의 `extensions`에 `skills`가 있는지 확인한 뒤 Slack 스레드에서 `리로드`를 입력합니다.

```bash
cp -r coco_guide <과정 프로젝트>/skills/
```

Deep 판에서 `engine: deep`이면 `skills` 확장 없이 `skills/` 폴더를 기본으로 읽습니다. 프로필을 지정한 봇(`profile`)은 프로필 폴더의 스킬을 사용하므로 이 스킬이 연결되지 않습니다.

## 검사

과정 프로젝트의 설정 항목, 스레드 명령, 예약 도구, 버튼 설정과 파일이 스킬 내용과 맞는지 확인합니다. 과정 저장소의 master와 deep-agents를 바꾼 뒤 각각 실행합니다. `(Deep 판)`으로 표시한 설정 항목은 해당 브랜치에만 있어도 됩니다.

```bash
python scripts/check_coco_guide.py <과정 프로젝트>
```
