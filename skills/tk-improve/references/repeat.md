# 회차 반복하기

이번 호출을 반복하기로 했거나, 호출문에 `goal_check.py` 조건이 있거나, 대화에 `/goal`로 건 목표가 있으면 읽습니다. 반복과 재개는 호스트가 맡고, 이 스킬은 반복 문장을 만들고 회차마다 조건을 확인합니다. 등록 주제의 한 줄 예약은 [예약과 주제 장부](scheduled-topics.md)를 따르고, 종료 조건을 `topic.md`에 둡니다.

<a id="repeat-method"></a>
## 반복 방식

지금 이 세션을 실행하는 호스트의 예약에 겁니다. 그 호스트에 예약이 없을 때만 `/goal`을 제안합니다. 같은 컴퓨터에 설치된 다른 호스트는 찾아보거나 제안하지 않습니다. 예약은 회차마다 새 세션에서 시작하므로 앞 회차의 대화가 다음 회차의 토큰을 늘리지 않습니다.

- **T3 Code 스레드**: `schedule_task` 도구를 씁니다.
- **Orca가 띄운 세션**: `orca automations`를 씁니다.
- **그 밖의 호스트**: 세션을 닫아도 남고 이 컴퓨터의 저장소에서 실행되는 예약이 있으면 씁니다. Claude Code의 `/loop`와 `CronCreate`처럼 세션과 함께 끝나는 예약은 없는 것으로 봅니다.

<a id="repeat-sentence"></a>
## 반복 문장

종료 일시, 주간 한도, 5시간 한도가 모두 있어야 합니다. 사용자가 정하지 않은 값은 주간 리셋 30분 전, 90%, 80%를 채워 질문의 선택지에 보여 줍니다. 예약이면 간격도 보여 주고, 기본값은 2시간입니다. 사용자가 한도를 풀라고 했으면 `--weekly 999 --session 999`를 씁니다. 사용자가 고른 뒤에만 겁니다.

주간 리셋 시각은 `goal_check.py --guard --provider <제공자>`의 출력에서 읽습니다. 사용량은 Claude Code의 `/usage`와 Codex의 `account/rateLimits/read`로 확인하며 모델을 호출하지 않습니다. 다른 호스트이거나 요금제에 5시간·주간 한도가 없으면 이 출력에 리셋 시각 대신 `한도 보호 없이 진행`이 붙습니다. 이때는 `GO`여도 회차마다 하는 확인이 `STOP`이 되므로, 반복을 걸지 않고 그 사실을 알립니다.

예약 문장은 한 회차만 시킵니다.

```text
tk-improve <볼 것> <대상>, <어디까지>. 한 회차만 한다. 시작 전에 goal_check.py --provider <claude나 codex 등 지금 호스트의 제공자> --until <YYYY-MM-DDTHH:MM> --weekly <숫자> --session <숫자>를 실행하고 출력 한 줄을 답변에 적는다. STOP이면 회차를 시작하지 않는다.
```

`/goal` 문장은 완료 조건까지 적습니다.

```text
/goal tk-improve <볼 것> <대상>, <어디까지>를 회차마다 반복. 회차를 시작하기 전에 goal_check.py --provider <제공자> --until <YYYY-MM-DDTHH:MM> --weekly <숫자> --session <숫자>를 실행하고 출력 한 줄을 답변에 적는다. 그 줄이 STOP이거나, 이번 범위에서 할 일이 없어 STOP을 적었으면 완료.
```

push까지 맡았으면 `tk-improve` 바로 뒤에 `--push <원격>/<브랜치>`를 넣고, 결정까지 맡았으면 `알아서`를 넣습니다. 새 세션은 앞 대화를 모르므로, 지켜야 할 방향, 거절한 것과 승인 범위는 문장에 적거나 문장에 적은 파일에 둡니다.

<a id="schedule-start"></a>
## 예약 걸기

같은 대상의 예약이 이미 있으면 꺼져 있어도 새로 만들지 않고 그 예약을 고쳐 켭니다. T3 Code는 `scheduledTaskId`, `enabled: true`와 바뀐 `prompt`·`schedule`을, Orca는 `orca automations edit <id> --enabled`에 바뀐 `--prompt`·`--precheck`·`--trigger`를 함께 넘깁니다. 등록한 뒤에는 이번 턴에서 회차를 시작하지 않고 아래 명령으로 첫 회차를 시작시킵니다. 예약 이름, 간격과 다음 실행 시각을 알리고 턴을 마칩니다.

- **T3 Code**: `list_scheduled_tasks`로 기존 예약을 확인하고 `schedule_task`에 `prompt`, `schedule: {type: "interval", everyMs: <밀리초>}`, `bindToCurrentThread: true`, `freshSession: true`를 넘깁니다. 이 도구는 호출한 스레드에만 예약을 묶으므로 다른 스레드의 반복은 그 스레드에서 겁니다. 첫 회차는 `run_scheduled_task_now`로 시작합니다.
- **Orca**: `orca automations list --json`으로 기존 예약을 확인하고 아래처럼 만듭니다. `--precheck`는 `WAIT`(종료 코드 3)인 회차만 모델을 부르지 않고 건너뛰게 합니다. `STOP`은 에이전트가 받아 예약을 끕니다. 플래그가 거절되면 `orca automations create --help`를 따릅니다. 첫 회차는 `goal_check.py`가 `GO`일 때 `orca automations run <id>`로 시작합니다. 이 명령은 `--precheck`를 건너뜁니다.

  ```sh
  orca automations create --name '<이름>' --trigger '0 */2 * * *' --prompt '<예약 문장>' \
    --provider <지금 에이전트> --workspace active --precheck-timeout 120 --json \
    --precheck 'python3 /absolute/installed-skills/tk-improve/scripts/goal_check.py --provider <제공자> --until <YYYY-MM-DDTHH:MM> --weekly <숫자> --session <숫자>; test $? -ne 3'
  ```

<a id="schedule-round"></a>
## 예약 회차마다

설치된 `scripts/goal_check.py`를 호출문의 값으로 실행하고 출력 한 줄을 그대로 답변에 적습니다. 사용량을 읽지 못하면 스크립트가 스스로 다시 읽으므로 최대 100초까지 기다립니다.

- `GO`: 한 회차를 진행하고 턴을 마칩니다.
- `WAIT`: 출력된 `sleep`은 실행하지 않고 턴을 마칩니다. 다음 예약이 다시 확인합니다.
- `STOP`: 회차를 시작하지 않습니다. 이유가 `사용량을 읽지 못함`이면 예약을 그대로 두어 다음 실행이 다시 확인하게 합니다. 그 밖의 이유이면 예약을 끄고, 그 줄과 장부의 `🚦 정할 것` 건수와 링크를 보고합니다.

[할 일이 없거나](#nothing-left) 사용자가 멈추라고 해도 예약을 끕니다. T3 Code에서는 프롬프트 머리말에 적힌 `scheduled-task:…`를 `scheduledTaskId`로 넘겨 `schedule_task`를 `enabled: false`로 호출하고, Orca에서는 `orca automations list --json`에서 프롬프트와 작업 폴더가 이번 것과 같은 예약을 찾아 `orca automations edit <id> --disabled`를 실행합니다. 하나로 정해지지 않으면 끄지 않고 후보를 보고합니다.

다음 회차는 새 세션이라 이 대화와 백그라운드 작업을 이어받지 못합니다. 등록하지 않은 반복은 [후보 장부](discover.md#candidate-ledger)로 회차를 잇습니다.

- 시작할 때 장부의 `- 저장소:` 줄 아래에 `- 진행 중 회차: <시작 시각>, <스레드나 세션 ID>, <하는 일과 작업 폴더>`를 적고, 회차를 마치면 지웁니다.
- 시작할 때 이 줄이 이미 있으면 그 회차의 작업이 아직 도는지 확인합니다. T3 Code에서는 `t3_thread_read`의 `pendingBackgroundTasks`에, Orca에서는 `orca automations runs --id <id> --json`의 앞 실행 상태에 나옵니다. 미리보기 서버처럼 계속 켜 두는 것은 세지 않습니다. 돌고 있으면 새 회차를 시작하지 않고 턴을 마칩니다. 끝났거나 끊겼으면 남은 변경을 확인하고 그 회차부터 마무리합니다. `/goal`처럼 예약이 아닌 세션의 회차는 Orca 실행 목록에 나오지 않으므로 확인할 수 없는 것으로 다룹니다. 확인할 수 없거나 그 줄의 작업 폴더가 지금과 다르면 상태를 그대로 두고 그 줄을 보고한 뒤 마칩니다.
- 사용자가 대화에서 한 요청, 정한 것과 바꾼 조건은 받은 턴에 장부에 적고, 회차를 시작할 때 읽어 따릅니다. 종료 조건, `--push`, `알아서`, 볼 것이나 범위가 바뀌었으면 그 턴에 예약 문장도 고칩니다. Orca는 `--precheck`의 값도 함께 고칩니다.
- 하위 에이전트와 명령은 되도록 턴 안에서 끝까지 기다립니다. 백그라운드로만 도는 작업은 호스트의 대기 표시(T3 Code의 `t3_background_wait`)를 남기고, 끝난 뒤 회차를 마무리합니다.

<a id="goal-round"></a>
## `/goal`로 걸기와 회차마다

호스트에 현재 스레드로 메시지를 보내는 도구가 있으면 그 도구로 문장을 보내고, 회차를 시작하지 않고 턴을 마칩니다. 보낸 목표는 지금 턴이 끝나야 시작합니다. 없으면 문장을 코드 블록으로 보여 주고 사용자가 붙여 넣게 합니다. Claude Code의 Skill 도구는 `/goal`을 실행하지 못합니다.

회차마다 예약과 같은 확인을 하고 출력 한 줄을 답변에 적습니다. 목표를 판정하는 모델은 대화에 나온 내용만 봅니다.

- `GO`: 한 회차를 진행하고, 끝나면 기다리지 않고 다시 확인합니다.
- `WAIT`: 출력된 `sleep` 명령을 백그라운드로 실행하고, 끝나면 다시 확인합니다.
- `STOP`: 회차를 시작하지 않습니다. 그 줄, 이번 목표에서 한 일과 장부의 `🚦 정할 것` 건수와 링크를 보고합니다.

목표 문장에 세 조건 중 하나라도 없으면 있는 값만으로 `goal_check.py`를 실행해 `STOP` 줄을 적고, 빠진 값을 채운 새 문장을 보여 준 뒤 마칩니다. 목표 문장에 STOP이 완료 조건으로 없으면 호스트가 계속 다시 깨우므로 `/goal clear`로 먼저 지우라고 알립니다.

<a id="goal-to-schedule"></a>
## `/goal`을 예약으로 바꾸기

[예약을 쓸 수 있는 호스트](#repeat-method)에서 도는 `/goal`은 사용자가 바꾸라고 했을 때 다음 순서로 옮깁니다. 진행 중인 회차와 그 백그라운드 작업은 멈추지 않습니다. 다음 회차를 기다리는 `sleep`만 끄고, 그 뒤로는 이 세션에서 새 회차를 시작하지 않습니다.

1. 목표 문장, 그 뒤에 사용자가 바꾼 조건과 승인, 남은 일을 장부에 적습니다. 진행 중인 회차가 있으면 [예약 회차마다](#schedule-round)의 `- 진행 중 회차:` 줄로 적고, 그 회차를 마칠 때 지웁니다. 남은 백그라운드 작업에는 호스트의 대기 표시를 남깁니다. 목표 문장보다 나중에 사용자가 정한 내용이 우선합니다.
2. 위 내용을 반영한 예약 문장으로 [예약을 겁니다](#schedule-start). 돌고 있는 회차나 백그라운드 작업이 있으면 예약을 꺼 둔 채로 만들고(T3 Code는 `enabled: false`, Orca는 `--disabled`), 그 작업을 모두 마치는 턴에 켭니다. 새 세션이 열릴 때 그 작업이 끊기지 않게 하려는 것입니다. 켜야 할 예약의 이름과 ID를 `- 진행 중 회차:` 줄에 함께 적습니다.
3. `STOP · 예약으로 바꿈`을 답변에 적고 `/goal clear`를 보냅니다. T3 Code에서는 `t3_thread_send`에 `T3CODE_THREAD_ID`의 스레드와 `mode: queue`를 씁니다. 보낼 도구가 없으면 사용자에게 입력을 부탁합니다.

<a id="nothing-left"></a>
## 할 일이 없을 때

이번 범위에서 할 일이 없으면 `STOP · 더 할 일이 없음`과 이유를 적고 마칩니다. `장부까지만`은 더 볼 자료가 없을 때, 반영까지 맡았으면 더 볼 자료와 시험할 `대기` 후보가 모두 없을 때입니다. 회차 중에 한도에 닿을 수 있으므로 다음 회차에서 끝낼 만큼만 새 작업을 맡깁니다.

<a id="pending-decisions"></a>
## 반복 중의 `결정 필요`

회차를 마칠 때마다 [장부](discover.md#candidate-ledger)의 `🚦 정할 것`을 갱신하고, `정할 것 N건(새로 M건), 장부를 확인해 주세요`와 장부 링크 한 줄을 보고에 적습니다. 질문 도구는 답을 받을 때까지 반복을 멈추므로 쓰지 않고, 답을 기다리지 않고 다음 회차로 넘어갑니다. 답은 대화나 장부의 그 줄로 받습니다.
