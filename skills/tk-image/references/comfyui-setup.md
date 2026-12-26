# ComfyUI 설정

`/tk-image setup`으로 ComfyUI를 처음 연결하거나 서버, 기본 모델을 바꿀 때 읽습니다. 서버 동작은 [호출 규약](comfyui-api.md), 모델은 [모델 구성](comfyui-models.md)을 따릅니다.

## 순서

1. **지금 상태를 봅니다.** `python3 "$TK_IMAGE_GEN_DIR/scripts/comfyui_image.py" models`로 등록된 서버, 서버마다 쓸 수 있는 모델과 빠진 파일을 확인합니다. 사용자가 바꾸려는 것이 하나면 그 단계만 진행합니다.
2. **쓸 장치를 정합니다.** 같은 컴퓨터, 다른 컴퓨터, 둘 다 가운데 사용자가 고릅니다. 이미 실행 중인 ComfyUI가 있으면 그대로 씁니다. 다른 컴퓨터를 고르면 프롬프트가 그 장치로 전송된다고 알립니다.
3. **모델을 고릅니다.** [제공 모델](comfyui-models.md#제공-모델)의 용도, 받을 용량과 라이선스를 보여 주고 여러 개를 고를 수 있게 합니다. `models` 출력의 `files`에 폴더, 크기, SHA-256과 받는 곳이 있습니다.
4. **설치합니다.** ComfyUI의 공식 배포판과 모델 파일을 [외부 도구 준비](../../tk-skill-vet/references/external-tools.md)에 따라 승인받아 설치합니다. 서버가 있는 컴퓨터에서 SHA-256을 대조합니다. 기존 ComfyUI의 버전, 노드와 모델은 그대로 둡니다.
5. **서버를 켭니다.** `--disable-auto-launch`를 붙여 브라우저 없이 시작합니다. 다른 컴퓨터에서 접속하려면 `--listen 127.0.0.1,<사설 주소>`로 필요한 주소만 엽니다. 방화벽은 같은 사설 네트워크의 접속만 허용합니다. 로그인할 때 자동으로 시작하는 설정은 사용자가 원할 때 추가합니다. Windows 작업 스케줄러에 등록할 때는 `LogonType S4U`로 창 없이 실행합니다. 콘솔 창에서 실행하면 창을 닫을 때 서버도 꺼집니다.
6. **쉬는 동안 메모리를 비웁니다.** 서버를 계속 켜 두면 [자동 해제 확장](#모델-자동-해제)을 넣을지 사용자에게 확인합니다.
7. **등록합니다.** 먼저 쓸 서버를 앞에 둡니다. 원격과 로컬을 함께 등록하면 원격에 접속할 수 없을 때 로컬에서 같은 모델로 만듭니다.
8. **시험합니다.** 서버마다 `--server <이름>`으로 한 장씩 만들어 그림, 걸린 시간과 메모리를 확인합니다. 두 대를 등록했으면 첫 번째 서버를 쓸 수 없을 때 두 번째 서버로 넘어가는지도 봅니다.

```bash
python3 "$TK_IMAGE_GEN_DIR/scripts/comfyui_image.py" add-server --name desktop --url http://<사설 주소>:8188 --first
python3 "$TK_IMAGE_GEN_DIR/scripts/comfyui_image.py" add-server --name local --url http://127.0.0.1:8188
python3 "$TK_IMAGE_GEN_DIR/scripts/comfyui_image.py" set-default --model moss-4step
```

설정은 `${XDG_CONFIG_HOME:-~/.config}/tigerkit/comfyui.json`에 저장됩니다. `remove-server --name <이름>`은 등록만 지우고, 서버와 모델 파일은 그대로 둡니다.

## 모델 자동 해제

ComfyUI는 생성이 끝나도 모델을 메모리에 남겨 두고, 오래 쉬어도 스스로 내리지 않습니다. [자동 해제 확장](../scripts/comfyui_idle_unload.py)은 10분 동안 생성이 없으면 모델과 캐시를 내립니다. 서버는 계속 켜져 있고, 다음 요청이 오면 모델을 다시 올리므로 그 첫 장은 더 오래 걸립니다. Mac에서는 내리는 동안 메모리 사용량이 잠깐 늘어납니다. 어떤 프로그램이 요청했든 적용되며 생성 중에는 내리지 않습니다.

1. 서버의 `custom_nodes` 폴더에 파일을 복사합니다. `--base-directory`를 쓰면 그 폴더 아래의 `custom_nodes`입니다.
2. 대기열이 비었을 때 서버를 다시 시작합니다. 서버 로그에 `[idle-unload] models unload after 10 min idle`이 나오면 적용된 것입니다.
3. 시간을 바꾸려면 서버를 시작하는 환경에 `COMFYUI_IDLE_UNLOAD_MINUTES`를 분 단위로 지정합니다. `0`이면 끕니다.

되돌릴 때는 복사한 파일을 지우고 서버를 다시 시작합니다. `tk-update`는 서버에 복사한 파일을 바꾸지 않으므로, 새 버전을 쓰려면 다시 복사합니다.
