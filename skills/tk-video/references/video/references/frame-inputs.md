<a id="frame-inputs"></a>
# 관찰 캡처와 정지 카드

화면 캡처나 정지 이미지로 `evidence`·`explainer` manifest를 만들거나 고칠 때 [영상 조립](assembly.md)과 함께 읽습니다. 렌더한 MP4를 넣는 `animation`은 [연속 렌더링 영상](assembly.md#continuous-rendered-video)을 따릅니다.

실행 소유 디렉터리 안의 비어 있지 않은 PNG/JPEG frame을 사용합니다. 공통 캡처 입력은 인계가 해당 위치의 출력을 허용할 때 생성 검증 담당자의 실행 디렉터리에 그대로 둘 수 있습니다. 출처를 결합할 때는 승인된 frame 바이트를 하나의 영상 실행으로 복사하고 인계에 원래 경로/해시를 보존합니다. 상태를 변경하는 흐름을 다시 캡처하지 않습니다.

`explainer` MP4만 실행 폴더의 `.movie-cache/`에 자막·고지 없는 무손실 장면을 보존합니다. 원본 바이트, 출력 frame 수·FPS·치수와 ffmpeg 식별이 같으면 stream copy로 잇고 바뀐 장면만 인코딩합니다. `scene_cache.hits/encoded`로 재사용을 보고합니다. 자막만 바꿀 때는 길이에 따라 hold가 달라지지 않도록 수용한 hold를 manifest에 고정합니다. 최종 hard 자막·고지는 기본 영상에 한 번에 입힙니다. 손상되거나 바이트가 다른 캐시는 덮어쓰기 전에 실패하며 실행 소유 정리 기준을 따릅니다. 촘촘한 `evidence`는 단일 concat 경로를 유지합니다. GIF와 연속 영상에는 이 캐시를 쓰지 않습니다.

관찰 캡처는 기존 schema와 실제 경과 시간을 유지합니다.

```json
{"mode":"evidence","frames":[{"path":"/absolute/run/frame-0.png","timestamp_ms":0},{"path":"/absolute/run/frame-1.png","timestamp_ms":100}],"end_ms":1000,"captions":[{"start_ms":0,"end_ms":1000,"text":"Observed result"}]}
```

캡처 편집은 원본과 시각을 보존하고 편집 사실을 밝힙니다. 접합한 시간은 지연·성능 측정이나 독립 인수 근거로 쓰지 않습니다.

- `capture_motion.py`의 정규화 원본과 `capture.metadata.json`을 신뢰하고 같은 근거 폴더 쓰기가 승인된 경우에만 절대 경로로 `python3 <loaded-package>/scripts/cut_capture.py --repo <작업트리> --manifest <capture.manifest.json> --range-ms 200 900 --range-ms 1500 2100 --output <새.json>`을 실행합니다. 원시 데이터 인증은 하지 않습니다. 같은 설치 범위에 정상적인 `tk-ask-repo`가 없으면 편집을 중단하고 필요한 스킬과 설치 위치를 안내합니다. 후속 쓰기에도 [공통 잠금](../../../../tk-ask-repo/references/repository/references/worktree-state.md)을 적용합니다. 새 파일과 잠금을 확보합니다. 자막·음성·효과를 추가해도 `capture_edit`, `capture_edit_ranges`와 프레임별 시각·해시를 보존합니다. 두 편집 필드를 모두 지우면 일반 입력과 구별할 수 없습니다.
- 다른 형식은 원래 순서와 시각으로 계산합니다. 각 `[시작, 끝)`의 시작 시점까지 관찰한 마지막 화면을 한 번 넣고 이후 변경은 `누적 길이 + 원본 시각 - 시작`에 놓습니다. 출력 시각을 밀리초로 바꾼 뒤 같은 시각은 마지막 상태로 합치고 경계에서는 다음 구간이 우선합니다. 첫 시각은 0, 이후 엄격히 증가하며 마지막 프레임 뒤의 `end_ms`는 구간 길이의 합입니다. 첫 상태가 불명확하거나 원본 종료를 넘으면 중단합니다. 정지 화면에는 가짜 프레임을 넣지 않습니다. 같은 대응 근거를 남기고 새 manifest를 씁니다.

MP4는 실제 캡처 메타데이터의 선택적 양수 숫자 `source_fps`를 사용하며 최대 30fps로 제한합니다. 값이 없으면 마지막 hold를 제외한 인접 frame timestamp 간격의 중앙값으로 주기를 추정합니다. `fps_source: timestamps`와 event-driven/idle 캡처의 불확실성을 보고합니다. Frame이 3개 미만이면 주기를 확립할 수 없으므로 경고와 함께 10fps로 대체합니다. GIF와 `explainer` 기본값은 10fps입니다. 정지 이미지의 hold는 캡처 rate 측정값이 아닙니다. `--fps <number>`는 두 format 모두에서 최대 30의 양수 출력 rate를 명시적으로 선택하며 원본 timestamp, 장면 hold나 오디오 offset을 바꾸지 않습니다. 결과는 측정한 인코딩 `fps`, `selected_fps`, `fps_source`와 `encoded_duration_ms`를 manifest 길이와 구별합니다. 분수 rate는 분수로 유지합니다. 인코딩은 최종 끝점을 frame 간격으로 양자화합니다. 150ms와 한 frame 중 더 큰 값 이하의 허용 오차로 길이/디코딩 점검을 유지합니다. 비공개로 생성한 concat 목록은 마이크로초 이미지 time base를 사용하여 선택 rate filter가 실행되기 전에 25fps 이미지 기본값이 40ms 미만 캡처 간격을 버리지 못하게 합니다.

브라우저 MP4는 별도 선택이 없으면 30fps를 목표로 합니다. 목표와 실제 움직임 구간의 고유 프레임 빈도, 인코딩 FPS를 구분합니다. `source_fps`는 실측값만 씁니다. 출력 FPS를 올려도 누락된 상태나 원래 움직임의 부드러움을 복구할 수 없습니다.

정지 이미지 설명은 명시한 hold를 우선합니다. 없으면 3000ms, 자막 글자당 125ms, 측정 내레이션 길이에 800ms를 더한 값 중 최댓값을 씁니다. 실제 읽을 시간은 독자 관점에서 확인합니다.

```json
{"mode":"explainer","frames":[{"path":"/absolute/run/diagram.png","source_kind":"rendered","source_in_picture":true,"caption":"The request enters the queue","hold_ms":3000},{"path":"/absolute/run/actual-state.png","source_kind":"capture","caption":"Observed result","hold_ms":4000}]}
```

Render된 카드의 `source_in_picture: true`는 이미지에 이미 존재하며 검사된 출처 tag를 선언하고 자막 prefix를 생략합니다. 이 선언은 frame을 캡처로 표시하지 않습니다. 값이 없으면 `source_label`로 독자 언어의 비어 있지 않은 label을 제공합니다. 한국어 기본값은 `렌더링 장면`입니다. [자막 선택 기준](../../media-preferences.md#caption-choice)에 따라 별도 자막을 넣을 때는 출처 표시만으로 빈 내레이션 자막이 범위 검사를 통과할 수 없습니다. 별도 자막을 생략할 때는 manifest에 `caption_style: none`과 `caption_delivery: none`을 지정하고 모든 렌더링 카드 안에 출처를 표시합니다.

관찰된 장면별 내레이션은 `evidence` manifest에 `scenes: [{"start_ms": 0, "audio_path": "/absolute/run/scene.wav"}]`를 추가합니다. 시작점은 `end_ms` 안의 실제 장면 경계이며 엄격히 증가해야 합니다. 측정한 클립은 다음 장면/종료 전까지 들어맞아야 합니다. 초기 간격과 무음 장면을 보존합니다. 개별 evidence frame에 장면 오디오를 할당하지 않습니다. 내레이션 속도에 맞춘 재캡처는 캡처 담당자에게 속하며 승인된 비변경 시나리오로 제한됩니다.

`explainer`의 장면별 오디오는 해당 frame에 `audio_path`를 추가합니다. 도우미는 실제 길이를 측정하고 위 읽기/내레이션 규칙으로 기본 hold를 정하며 각 장면을 hold까지 채우고 클립을 순서대로 연결합니다. 오디오보다 짧은 명시적 hold는 거부합니다. 장면 오디오와 별도의 전체 track `--audio` 입력을 결합하지 않습니다. 글자 수로 길이를 추측하지 않습니다. 수용된 현재 장면 텍스트에만 오디오를 연결하고 자막이 켜져 있으면 이를 모두 다루도록 합니다. 내레이션 실패는 어떤 경우에도 관찰 대기 시간을 만들어 낼 권한을 주지 않습니다. `evidence`는 원본에 `timing: observed`, 위 도우미의 `capture_edit`가 있으면 원본 시각·해시와 구간을 대조하고 원본 간격으로 FPS를 추정한 뒤 `timing: edited`를 반환하고 `explainer`는 `timing: presentation`을 반환합니다. 어느 쪽도 타이밍 판정이 아닙니다.

일치하지 않거나 너무 긴 선택적 track은 경고와 함께 생략합니다. 선택했지만 누락된 내레이션의 한계는 유지합니다.
