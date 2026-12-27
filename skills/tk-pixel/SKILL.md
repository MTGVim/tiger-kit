---
name: tk-pixel
description: "게임용 도트 그림과 픽셀 전투 효과를 만들고 원화의 격자와 색을 다듬습니다. 프로젝트별 팔레트와 제작 기준을 다음 작업에 재사용합니다."
argument-hint: "<에셋 또는 효과 제작 요청>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-pixel <에셋 또는 효과 제작 요청>
```

예시

```text
/tk-pixel 기존 몬스터와 같은 도트 크기로 슬라임 세 종을 만들어 줘
/tk-pixel 얼음 검격을 투명 스프라이트 시트로 뽑아 줘
```

## 도구 준비

먼저 [외부 도구 준비](../tk-skill-vet/references/external-tools.md)를 적용합니다. 아래 명령의 `P`는 설치된 이 스킬의 [도우미](scripts/pixel.py) 절대 경로입니다. 도트 보정에는 Python 3와 Pillow, 효과에는 Node.js 18 이상이 필요합니다. 두 도구 모두 Git을 씁니다.

1. 요청에 필요한 도구만 `python3 "$P" status pixel-art-studio` 또는 `python3 "$P" status pixelfx`로 확인합니다. 설치된 경로를 사용합니다.
2. 없으면 [장부](backends.json)의 출처와 커밋을 [정적 검토](../tk-skill-vet/references/workflow.md)하고 필요한 설치와 다운로드 승인을 확인합니다. 승인 후 `python3 "$P" install <도구명>`으로 처음 쓸 때만 받습니다. 이후 `tk-update`는 상류 최신 커밋을 검사해 통과하면 전환하고, 실패하면 기존 버전을 유지합니다. 두 도구는 전역 스킬로 등록하지 않습니다.
3. 프로젝트 최상위에서 `python3 "$P" profile`로 기존 설정을 확인합니다. 처음 제작할 때 대표 에셋의 실제 픽셀 격자와 색상, 화면 표시 크기와 게임의 재생 속도를 확인합니다. 원본이 없으면 첫 완성본을 기준으로 삼습니다. 아래처럼 확인한 값만 저장합니다. 전체 색 수와 스프라이트마다 허용할 색 수를 구분합니다.

```bash
python3 "$P" profile --set '{"sprite":{"maxColors":24,"scale":4},"effects":{"fps":30}}'
```

저장 위치는 `~/.tigerkit/tk-pixel/<저장소 이름과 식별자>/profile.json`입니다. 같은 Git 저장소의 연결된 작업 트리는 설정을 공유합니다. Git 밖에서는 현재 프로젝트 경로를 기준으로 삼습니다. 공통 팔레트, 기준 이미지와 효과 설정은 같은 폴더의 `palettes/`, `references/`, `effects/`에 두고 상대 경로를 기록합니다. 사용자 피드백으로 바뀐 값만 `--set`으로 병합합니다. 한 번만 쓸 요청은 저장하지 않습니다.

## 제작과 확인

- 새 원화나 이미지 편집은 [tk-image](../tk-image/SKILL.md)에 맡깁니다. 기존 도트 원본은 복사본으로 보정합니다. 그림에서 인식한 격자를 먼저 확인하고, 필요하면 `--scale`을 정합니다. 파일마다 다른 색을 뽑는 `--max-colors`만으로 공통 팔레트가 보장되지는 않습니다. 공통 색상이 필요하면 pixelstudio의 `Sprite.clean(palette=...)`에 저장한 색 목록을 전달합니다.
- 효과는 PixelFX에서 비슷한 동작을 골라 해당 모듈의 `meta.options`를 확인합니다. 색과 크기 등 지원하는 값은 `--opts`에 JSON으로 넘깁니다. 궤적이나 타격 시점을 바꿀 때는 프로젝트에 별도 사본을 만들고 출처와 라이선스를 보존합니다. 새 모션과 시연 영상은 [제작과 검증 계획](../tk-video/SKILL.md#production-approval)을 적용합니다.
- 아래는 각 도구의 설치 경로를 `ART`, `FX`로 받은 예입니다. 출력은 새 작업 폴더에 둡니다. Python에 Pillow가 없고 uv 캐시에 있으면 `python3` 대신 `uv run --offline --no-project --with pillow python`을 씁니다.

```bash
python3 -B "$ART/scripts/pixelpipe.py" input.png --out cleaned --max-colors 24
node "$FX/tools/render.mjs" melee/sword-slash --sheet --no-actor --out "$PWD/rendered" --opts '{"radius":42}'
```

실제 표시 크기와 확대본에서 실루엣, 외곽선과 투명도를 대조합니다. 시트는 PNG와 JSON의 프레임 수, 경계, 기준점과 재생 시간을 확인하고 게임 배경 위에서 타격 전후를 봅니다. 승인된 커밋에는 원화 출처, 사용한 도구와 실제 커밋, 색상·크기·시드·속도 등 재현에 필요한 값과 수정 내용을 남깁니다. 홈 경로나 비밀 값은 제외합니다.

[종결 카드](../tk-writing/references/delivery.md#closure-card)에 결과물과 미리보기 링크, 적용한 설정과 확인하지 못한 범위를 적습니다.
