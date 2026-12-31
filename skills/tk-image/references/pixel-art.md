# 픽셀아트

도트 캐릭터, 몬스터처럼 투명 바탕의 픽셀아트를 ComfyUI로 만들 때 읽습니다. 서버와 실행 규칙은 [ComfyUI 호출 규약](comfyui-api.md)을 따릅니다. 사용자가 다른 도구나 모델을 정했으면 그 선택을 따릅니다.

## 준비

`models` 출력에서 `moss-pixel`을 쓸 수 있는지 확인합니다. 빠진 파일이 있으면 파일마다 폴더, 크기, 받는 곳과 라이선스를 알리고 승인받은 뒤 [설정 순서](comfyui-setup.md#순서)에 따라 받습니다. 승인 전에는 받지 않습니다. 파일 목록과 실행 값은 [모델 구성](comfyui-models.md#moss-pixel)에 있습니다. 사용자가 받지 않기로 했고 `moss-4step`이 설치되어 있으면, 같은 프롬프트로 `moss-4step`을 쓸지 확인합니다.

뒤처리에는 Python의 `numpy`와 `pillow`가 필요합니다. `uv`가 있으면 아래 명령이 임시 환경에서 두 패키지를 씁니다. 처음에는 패키지를 내려받으므로 `uv run --offline`으로 먼저 확인하고, 없으면 승인을 받습니다.

## 프롬프트

`{대상}`과 `{배경색}`만 바꿉니다. 사용자가 화풍이나 방향을 따로 정했으면 해당 구절만 고칩니다.

인물과 사람 모양 몬스터:

```text
Pixel art game sprite, 16-bit retro RPG style, large chunky square pixels, thin even one-pixel dark brown outline that runs unbroken around the whole figure, soft muted natural colors with low saturation, gentle low-contrast two-tone shading, large clean areas of flat color. A single super-deformed chibi character, two heads tall. The huge round head with a big cute face and large sparkling eyes takes up half of the total height, above a tiny body with stubby short arms and legs: {대상}. full body, whole body and weapon visible, standing, three-quarter view facing right, looking to the right, both eyes visible. Centered with empty margin on every side, plain solid flat vivid {배경색} background, one uniform color, no shadow. No text, no frame.
```

그 밖의 몬스터:

```text
Pixel art game sprite, 16-bit retro RPG style, large chunky square pixels, thin even one-pixel dark brown outline that runs unbroken around the whole figure, soft muted natural colors with low saturation, gentle low-contrast two-tone shading, large clean areas of flat color. A single cute chibi monster with a rounded body and large friendly eyes, its body is the only thing in the picture: {대상}. the whole body visible in one compact piece, three-quarter view facing right, looking to the right, both eyes visible. Centered with empty margin on every side, plain solid flat vivid {배경색} background, one uniform color, no shadow. No text, no frame.
```

배경색은 뒤처리에서 지울 색입니다. 같은 계열의 색은 몸 안쪽까지 지워지므로 대상에 없는 색을 고릅니다.

1. 대상에 초록이 없으면 `green`을 씁니다.
2. 초록이 있고 분홍, 보라, 빨강이 없으면 `magenta`를 씁니다.
3. 둘 다 있고 파랑이 없으면 `blue`를 씁니다. `blue`는 아직 시험하지 않았으므로 지워진 곳이 없는지 더 살핍니다.
4. 세 계열이 모두 있으면 대상의 색 하나를 바꿀지 사용자에게 확인합니다.

`{대상}`은 영어로 쓰고 머리카락, 옷, 손에 든 것의 색을 모두 적습니다. 모자가 없어야 하면 `uncovered hair and no hat`처럼 머리 모양과 함께 적습니다. 무기는 `as long as his body`, `covers half of his body`처럼 몸과 견준 크기를 적어야 작아지지 않습니다. 사람 모양이 아닌 몬스터에는 무기를 뜻하는 말을 빼야 시키지 않은 칼이 생기지 않습니다.

물건 아이콘:

```text
Pixel art game item icon, 16-bit retro RPG style, large chunky square pixels, thin even one-pixel dark brown outline that runs unbroken around the whole object, soft muted natural colors with low saturation, gentle low-contrast two-tone shading, large clean areas of flat color. A single object, the only thing in the picture: {대상}. The whole object visible, large, no hands, no character. Centered with empty margin on every side, plain solid flat vivid {배경색} background, one uniform color, no shadow. No text, no frame.
```

### 같은 인물의 다른 옷과 자세

머리, 눈, 피부와 표정을 적는 문장과 시드를 고정하고 옷과 손에 든 것만 바꿉니다. 인간 남자의 옷 36벌이 이 방법으로 같은 얼굴로 나왔습니다. 이 구성의 텍스트 인코더로는 기준 그림을 함께 넣는 MOSS 편집 노드가 실행되지 않습니다.

- 앉거나 자는 모습은 손에 든 것을 빼고 `full body`부터 `both eyes visible`까지를 자세 설명으로 바꿉니다. 자는 모습에서는 눈의 색을 빼고 `large sparkling eyes`를 `closed eyes`로 바꾼 뒤, `No text, no frame.` 앞에 `Both eyes are closed, sleeping. Long dark trousers and boots fully cover the hips and the legs.`를 넣습니다.
- 배경이 있는 얼굴 그림은 뒤처리하지 않고 원본을 씁니다. 뒤처리는 배경을 지웁니다.

## 생성과 뒤처리

1024×1024로 만들고 뒤처리합니다. 출력 폴더는 미리 만들고, 같은 이름의 결과가 있으면 새 폴더를 씁니다.

```bash
python3 "$TK_IMAGE_GEN_DIR/scripts/comfyui_image.py" generate --model moss-pixel --jobs "$JOBS_JSON" --unload
uv run "$TK_IMAGE_GEN_DIR/scripts/pixel_sprite.py" "$RAW_DIR"/*.png --output-dir "$SPRITE_DIR"
```

[뒤처리 도구](../scripts/pixel_sprite.py)는 그림마다 바탕만 뺀 `*-cut.png`와, 도트 한 칸을 한 화소로 줄이고 32색으로 맞춘 `*-dot.png`를 만듭니다. 원본은 그대로 둡니다. 색 수는 `--colors`로 바꿉니다.

- `touches_edge`가 `true`이면 몸이 화면 밖으로 잘렸을 수 있습니다. 원본을 보고 다시 만듭니다.
- `grid_found`가 `false`이면 도트 간격을 찾지 못해 가로 128칸으로 줄인 결과입니다. 외곽선이 끊겼는지 봅니다.
- 모든 `*-dot.png`를 어두운 바탕과 밝은 바탕에 놓고 남은 배경색, 지워진 몸, 시키지 않은 물건과 방향을 확인합니다.

화면에 키울 때는 정수 배율과 최근접 방식(`image-rendering: pixelated`)을 씁니다. 전달할 때는 PNG나 무손실 WebP를 씁니다. 손실 압축은 도트 경계를 흐립니다.

## 알려진 약점

- 도트 크기가 그림마다 다릅니다. 같은 1024×1024 그림에서도 인물의 키가 약 85~160도트로 나왔습니다. 굵게 시키는 프롬프트, 다른 시드와 832×832 크기로는 고쳐지지 않았습니다. 여러 그림을 나란히 쓸 때는 실제 크기로 놓고 비교합니다.
- 작은 지시가 빠질 때가 있습니다. 해골의 붉은 눈빛이 약해졌고, 목에 건 가면은 시드 셋에서 모두 빠졌습니다.
- 물건 넷, 얼굴 둘, 앉거나 자는 모습 셋은 한 장씩만 시험했습니다. 배경, 타일과 움직이는 프레임은 시험하지 않았습니다.
