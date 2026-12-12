# Motionmaxxing으로 2D·3D 영상 만들기

[제작 준비](../external-production.md)를 마친 뒤 현재 호스트가 사용자 전역에서 로드한 `motionmaxxing/SKILL.md`를 읽습니다. 음향은 [TigerKit의 음원 점검과 선택](../external-production.md)을 우선합니다. 공식 스킬의 제공자 탐색과 `voice.py` 생성 단계는 앞서 확인한 결과와 음원으로 대체합니다. 기존 파일을 재사용하거나 [tk-tts](../../../tk-tts/SKILL.md), [tk-sfx](../../../tk-sfx/SKILL.md), [tk-music](../../../tk-music/SKILL.md)에서 만든 WAV를 `mix.py`에 전달합니다. ElevenLabs 키가 없어도 선택한 내레이션과 음향을 유지합니다.

아래 명령은 제작 작업공간에서 실행합니다. `SKILL`은 해당 설치본의 절대 경로입니다. 새 프로젝트에만 템플릿을 복사합니다.

```bash
mkdir film
cp "$SKILL/templates/film.html" film/index.html
cp -R "$SKILL/runtime" film/runtime
```

## 도입과 전개

공식 `references/director.md`와 `references/transitions.md`를 적용합니다. 시청자가 가진 의문, 대상, 보고 나서 설명할 수 있어야 할 내용과 감정 변화를 정합니다. 서로 다른 구상을 짧게 검토하고 선택한 하나의 이유와 장면별 역할을 `film/STORYBOARD.md`에 남깁니다.

- 첫 3~6초에는 결과가 궁금해지는 구체적인 사건을 보여 줍니다. 영상 길이와 내용에 맞게 조절합니다.
- 장면마다 새로 알게 될 사실 하나와 그 사실을 보여 주는 변화를 정합니다. 앞 장면의 대상·시선·움직임이 다음 장면으로 어떻게 이어지는지 기록합니다.
- 핵심 장면에서 원인과 결과를 보여 주고 도입의 질문에 답합니다. 설명에 필요한 한계와 조건을 남깁니다. 홍보 문구나 행동 요청은 목적에 맞을 때만 넣습니다.

## 장면과 소리

2D는 `runtime/README.md`의 시간 제어와 HTML·SVG·Canvas를 사용합니다. 3D는 `examples/3d-hero/`와 `runtime/hero3d/`의 `M.hero3d` 및 번들 Three.js를 사용합니다. 실제 입체 모델과 카메라를 구성하고 깊이, 가림, 조명과 재질을 확인합니다. 두 방식 모두 같은 시각으로 이동하면 같은 화면이 나오도록 구성합니다.

원고와 구도를 정할 때 [가로·세로 자막 배치와 분할 기준](../video/references/assembly.md#caption-splitting)에 따라 자막 공간을 비웁니다. 영상에 직접 자막을 그리는 경우에도 같은 기준을 적용하고 조립 단계에서는 중복 자막을 끕니다.

새 내레이션은 [tk-tts](../../../tk-tts/SKILL.md)에서 합성합니다. 문장별 WAV와 합성 기록을 보존하고 실측 길이와 쉼을 기준으로 화면·자막·효과음 시점을 정합니다. [낭독 원고와 자막](../video/references/narration.md)은 별도로 대조합니다. 제공된 소리는 그대로 사용합니다. 음성이 없으면 합성과 음성 입력을 생략합니다.

아래는 40초 영상에 두 음성 파일을 배치하는 예입니다. 실제 길이와 각 파일의 시작 시각으로 바꾸고 `--vo`를 문장 수만큼 지정합니다. 배경음악은 `--music`으로 추가하고 말소리를 가리면 `--duck`으로 조절합니다.

효과음은 `--sfx film/audio/click.wav@2.1:-8`처럼 시작 초와 게인(dB)을 지정합니다. 여러 효과음은 `[{"t":2.1,"sfx":"audio/click.wav","gain":-8}]`과 같이 `film/events.json`에 기록하고 `--events film/events.json`을 사용합니다. 렌더의 장면 이벤트에서 소리를 넣을 시점을 고른 뒤 실제 파일을 연결합니다. 믹서는 `sfx` 경로가 없는 항목을 건너뛰므로 최종 믹스에서 소리와 동작을 대조합니다.

```bash
python3 "$SKILL/scripts/mix.py" --duration 40 --out film/mix.wav \
  --vo film/audio/01.wav@0.20 --vo film/audio/02.wav@4.40
```

## 렌더와 검수

가장 어려운 동작과 장면 전환부터 확인합니다. 실제 프로젝트의 크기·길이·프레임률과 검수할 구간으로 바꿉니다. 무음 영상은 `--audio`와 `--expect-audio`를 생략합니다.

```bash
node "$SKILL/scripts/render.mjs" film/index.html --still 0.2,2.4,4.4 film/stills
node "$SKILL/scripts/render.mjs" film/index.html film/draft.mp4 --scale 0.5 --audio film/mix.wav
node "$SKILL/scripts/lint.mjs" film/index.html
python3 "$SKILL/scripts/look.py" film/draft.mp4 --out film/look --expect 40 --expect-audio
node "$SKILL/scripts/render.mjs" film/index.html film/render.mp4 --fps 30 --audio film/mix.wav
python3 "$SKILL/scripts/look.py" film/render.mp4 --out film/look-final --expect 40 --expect-audio
```

초안의 장면 모음과 전환 전후 연속 프레임을 보고 잘림·겹침·빈 화면·급격한 변화와 음성 시차를 수정한 뒤 최종 렌더를 실행합니다. 검사 결과와 남은 한계는 `film/NOTE.md`에 기록합니다. 중단되면 완성 여부를 디코딩으로 확인하고 소스와 믹스, 직전 통과본을 보존한 채 별도 파일로 재시도합니다.

[연속 영상 조립](../video/references/assembly.md#continuous-rendered-video)의 `mode: animation`에 실제 렌더를 `video_path`로 넘깁니다. 내레이션이 있으면 `narration_requested: true`, 합성 기록은 `tts_receipts`, 대조할 전체 믹스는 `narration_reference_path`로 지정합니다. 목소리만 담았으면 `audio_role: narration`, 음악이나 효과음을 섞었으면 `audio_role: mixed`를 사용합니다.

믹서가 끝까지 채운 무음도 오디오 길이에 포함됩니다. 내레이션이 있으면 영상 0초부터 마지막 발화가 끝날 때까지의 낭독 전용 WAV를 `speech_reference_path`로 지정합니다. [문장 배치 도구](../video/scripts/place_narration.py)에 믹스와 같은 시작 시각을 주고, 실측한 마지막 발화 뒤의 여백만 잘라 냅니다. 마지막 자막도 그 시점에 한 프레임 이내로 맞춥니다.

`build_movie.py --check-only`로 조립 입력을 먼저 검사합니다. 내장 음성과 자막의 중복을 피하고 합성음 고지를 확인합니다. [피드백 플레이어](studio.md)에는 조립과 검증이 끝난 MP4를 연결합니다.
