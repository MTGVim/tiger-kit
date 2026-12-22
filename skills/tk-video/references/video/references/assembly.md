<a id="video-assembly"></a>
# 영상 조립

[공통 입력과 명령](#inputs-and-timing)을 읽고 manifest에 따라 [관찰 캡처·정지 카드](#frame-inputs) 또는 [연속 렌더링 영상](#continuous-rendered-video) 한 절을 읽습니다. 이후 [자막·효과](#optional-captions-callouts-and-zoom)와 [품질과 복구](#quality-and-recovery), 해당하는 [자막 분할·배치](#caption-splitting)와 전달·고지·재조립 기준도 적용합니다.

<a id="inputs-and-timing"></a>
## 입력과 타이밍

조립 전에 같은 manifest·출력 옵션으로 `build_movie.py --check-only --compact`를 실행합니다. 출력 미디어 없이 필터 지원·입력/타이밍·실제 글리프·자막/강조 영역 겹침을 확인합니다. 정상 조립도 같은 검사를 인코딩 전에 수행합니다. 텍스트 양에 따라 실제 font 측정 시간이 달라지므로 몇 초 이내 완료를 보장하지 않습니다.

외부 합성을 포함해 합성 음성은 [TTS 고지 게이트](#tts-disclosure-gate)의 receipt·문구·위치·표시 기준을 따릅니다. 확대·crop·자막 처리 뒤에 고지를 입히고 첫·중간·끝 decoded frame에서 가독성을 확인합니다.

이 패키지의 `scripts/build_movie.py`는 설치된 ffmpeg·ffprobe를 사용하며 TTS 엔진을 import하지 않습니다. 도구는 자동 설치하지 않으며 패키지 위치와 무관하게 같은 입출력 보호 기준을 적용합니다.

절대 경로의 일반 nonsymlink JSON manifest를 사용합니다. Frame, 장면 WAV와 출력은 manifest 디렉터리 안에 둡니다. 출력은 새 경로여야 합니다. `python3 <loaded-package>/scripts/build_movie.py --manifest <json> --output <owned.mp4-or.gif>`를 실행합니다. 선택적 `--audio <wav>`는 별도로 준비한 track을 받습니다. `--ffmpeg <path>`는 `TIGERKIT_FFMPEG`와 자동 탐색보다 우선합니다. 먼저 PATH를 확인하고 자막이 없으며 override를 선택하지 않았다면 `brew --prefix ffmpeg-full`로 설치된 Homebrew `ffmpeg-full` keg를 확인합니다. 패키지를 설치하거나 PATH를 바꾸지 않습니다. Receipt는 `ffmpeg_path`와 `ffprobe_path`를 보고합니다. 출력 및 screenshot manifest와 독립적으로 원본 소스를 보존합니다. 조립은 포그라운드에서 실행하거나, 백그라운드에서 실행했다면 시작할 때 기록한 PID 또는 호스트의 완료 알림으로 기다립니다. `pgrep -f <스크립트 이름>`처럼 대기 명령 자신과 일치할 수 있는 이름 검색을 완료 조건으로 사용하지 않으며, 대기에는 시간 상한을 둡니다. 시간 상한에 도달하면 완료로 판정하지 않습니다.

`captions[].text`와 장면 `caption`은 화면에 표시할 원문이며 조립기는 낭독형을 숫자·단위로 역변환하지 않습니다.
TTS용 발음 교정본을 여기에 복사하지 말고 [자막과 발화 분리](narration.md#caption-and-speech-text)의
원문 대조를 먼저 수행합니다. 생성한 sidecar와 최종 화면에도 같은 숫자 값·단위 표기가 남아야 합니다.

<a id="frame-inputs"></a>
## 관찰 캡처와 정지 카드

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

`explainer`의 장면별 오디오는 해당 frame에 `audio_path`를 추가합니다. 도우미는 실제 길이를 측정하고 위 읽기/내레이션 규칙으로 기본 hold를 정하며 각 장면을 hold까지 채우고 클립을 순서대로 연결합니다. 오디오보다 짧은 명시적 hold는 거부합니다. `narration_requested: true`는 선택한 내레이션이 없거나 무음일 때 실패 미디어 결과를 유지합니다. 내레이션을 선택하지 않았거나 자막 전용 fallback을 수용한 경우에만 false를 사용합니다. 장면 오디오와 별도의 전체 track `--audio` 입력을 결합하지 않습니다. 글자 수로 길이를 추측하지 않습니다. 수용된 현재 장면 텍스트에만 오디오를 연결하고 자막이 켜져 있으면 이를 모두 다루도록 합니다. 내레이션 실패는 어떤 경우에도 관찰 대기 시간을 만들어 낼 권한을 주지 않습니다. `evidence`는 원본에 `timing: observed`, 위 도우미의 `capture_edit`가 있으면 원본 시각·해시와 구간을 대조하고 원본 간격으로 FPS를 추정한 뒤 `timing: edited`를 반환하고 `explainer`는 `timing: presentation`을 반환합니다. 어느 쪽도 타이밍 판정이 아닙니다.

일치하지 않거나 너무 긴 선택적 track은 경고와 함께 생략합니다. 선택했지만 누락된 내레이션의 한계는 유지합니다.

<a id="continuous-rendered-video"></a>
## 연속 렌더링 영상

평균 FPS가 공칭 FPS와 미세하게 다르면 비디오 packet PTS를 표시 순서로 정렬하여 검사합니다. 공칭 간격과 다른 간격이 전체의 0.1% 이하이고 각 편차가 공칭 간격의 2% 미만일 때만 공칭 FPS로 인정하며 receipt `warnings`에 실측 비율과 개수를 남깁니다. 유효한 time base·PTS가 없거나 평균 FPS 자체가 공칭값에서 2% 이상 벗어나면 모호한 입력으로 거부합니다. 허용 범위를 벗어나 명시적 CFR 변환이 필요하더라도 먼저 `avg_frame_rate == r_frame_rate`인지 확인하고 이미 같으면 이 오차 우회만을 위한 추가 재인코딩을 하지 않습니다. 조립 전에 자동 CFR 재인코딩을 추가하지 않습니다.

렌더된 영상은 PNG frame을 추출하는 대신 이 실행 안의 일반 MP4를 사용합니다. 이 경로는 완전한 고정 frame rate render 하나를 소비합니다. 여러 beat는 그 안에서 구성합니다. Frame/영상 혼합 manifest와 직접 작성한 `end_ms`는 거부합니다. 가변적이거나 모호한 rate에는 추측이 아니라 명시적으로 선택한 변환이 필요합니다. 이는 render된 animation이며 관찰된 애플리케이션 타이밍이 아닙니다.

```json
{"mode":"animation","video_path":"/absolute/run/render.mp4","caption_delivery":"soft","captions":[{"start_ms":0,"end_ms":2000,"text":"Version 2 and DOM"}]}
```

기본 MP4 FPS는 분수 rate와 30 초과 rate를 포함하여 stream에서 가져옵니다. 길이/해상도를 보존합니다. H.264/yuv420p는 홀수 치수를 짝수 픽셀로 채우고 이를 보고합니다. 명시적 `--fps` 변환과 GIF의 10fps/오디오 생략도 보고합니다. 영상은 선택한 CRF로 재인코딩합니다. 바이트 동일/무손실 출력이 아닙니다. Receipt는 `source_video`, 실제 출력 기하/rate/길이와 render 타이밍을 구별합니다.

내장 오디오는 기본적으로 stream copy로 채널을 유지합니다. `audio_role: "narration"`이면 AAC 모노 48kbps로 다시 인코딩합니다.
`audio_role`을 생략했을 때는 `narration_requested: true`를 전제로, 원음이 모노이거나 읽고 검증한 `tts_receipts`가 하나 이상 있는 경우에 같은 압축을 적용합니다. 이 조건에서는 모노 TTS가 스테레오로 렌더되어도 내레이션으로 판단합니다.
채널 수만으로 스테레오를 음성으로 추측하지 않습니다. 음악·효과음이 섞인 오디오는 `audio_role: "mixed"`로 명시하며, 이 값은 내레이션 요청과 TTS receipt보다 우선하여 원음을 보존합니다.
receipt의 `source_audio_preserved`, `audio_compacted`와 실제 codec·채널·길이를 대조합니다. 측정한 시각에 넣는 `scenes`의 장면 음성은 내장 음원이나 전체 트랙(`--audio`)과 함께 쓰면 MP4·GIF 모두 실패합니다.
- MP4에서는 내장 음원과 `--audio`도 함께 쓸 수 없습니다. 사용할 수 없는 외부 음원, 무음 내레이션과 자막 범위 부족은 실패입니다.
- 내장 음원, `--audio`와 기준 WAV는 영상보다 한 프레임(최대 100ms)까지 길어도 됩니다. 조립기는 영상 끝에 맞춰 자르고 두 길이와 차이를 `warnings`에 남깁니다. 스트림 복사하는 내장 음원은 패킷을 나눌 수 없어 영상 끝에 걸친 마지막 패킷까지 남습니다. 허용 범위를 넘으면 두 길이와 차이를 표시하고 실패합니다. 관찰 캡처와 정지 카드의 `--audio`는 기존처럼 음원을 빼고 같은 길이 정보를 경고에 남기며, 내레이션을 요청했다면 실패합니다.
- GIF는 위 장면 음성 충돌 검사를 통과하면 음원을 경고와 함께 생략합니다. `--audio`는 파일 검사 전에 생략하며 `narration_requested: true`이면 GIF 조립이 실패합니다.

[공통 입력과 명령](#inputs-and-timing)과 [자막·효과](#optional-captions-callouts-and-zoom)를 함께 적용합니다. 모션도 합성·자막·고지 조립을 거친 MP4만 전달합니다. 고지는 영상 전체에, 자막은 측정한 발화 구간에 맞춥니다.

Animation hard 자막은 기본 `overlay-rounded`로 원본 canvas와 종횡비를 유지합니다. 충돌하면 자막을 줄이거나 나누고 diagram의 안전 영역을 조정합니다. Letterbox를 넣거나 임의로 band로 바꾸지 않습니다. 사용자가 `band`를 따로 요청해야 전체 원본 아래 최대 3줄과 여백을 담는 검정 band를 추가합니다. 너비·FPS·타이밍은 유지하고 늘어난 높이를 보고합니다. 가장 긴 cue와 전환을 포함해 모든 cue를 직접 검사합니다. 기하 receipt만으로 겹침이 없다고 볼 수 없습니다. 넘치면 원고를 줄이거나 나누고 `--caption-size`를 조정합니다. 단어 경계에서 줄을 바꾸며 SRT/WebVTT는 줄바꿈을 유지하되 cue를 분리할 빈 줄만 제거합니다. Soft/off는 원래 치수를 유지합니다. 선택한 style과 기본 delivery를 지킵니다.

<a id="optional-captions-callouts-and-zoom"></a>
## 선택적 자막, 콜아웃과 확대

직접 작성한 설명 MP4에 [별도 자막이 필요하면](../../media-preferences.md#caption-choice) 기본 `caption_delivery: hard`를 명시합니다. 저수준 animation의 대체값은 `soft`입니다. 명시적 `none | soft | hard`와 기존 frame 기본값을 지킵니다. `caption_style: none`이나 delivery `none`은 별도 자막과 band·트랙·sidecar를 끄고 내레이션 검사는 유지합니다. 활성 delivery와 style `none`을 함께 쓰지 않습니다. Animation 자막은 측정 길이 내에서 순서대로 겹침 없이 배치하고 TTS 발음형 대신 원문으로 씁니다.

Soft MP4는 픽셀에 입히지 않는 `mov_text` 트랙과 SRT/WebVTT를 제공하며 libass가 필요 없습니다. 선택한 sidecar를 함께 전달합니다. 강제 표시하지 않아도 muxer나 player가 기본으로 켤 수 있으므로 측정한 `subtitle_default`를 보고합니다. 브라우저는 보통 same-origin WebVTT `<track>`이 필요합니다. 대상 player에서 cue 로딩과 실제 on/off를 검증합니다. File-origin에서 막히면 소유권이 확인된 로컬 HTTP origin을 사용하고, 불가능하면 해당 player 미지원으로 보고해 별도 파일을 보존합니다. 범용 player UI는 추가하지 않습니다. 명시한 hard style은 유지하고 필터가 없으면 [품질과 복구](#quality-and-recovery)에 따라 차단합니다. 서로 다른 sidecar·영상·contact sheet를 덮어쓰지 않습니다.

제작 전에 [미디어 선택](../../media-preferences.md)으로 선택한 표현만 적용합니다. 명시적·저장된 style을 우선하고 요청받았을 때만 기본값을 저장합니다. 관찰 캡처·카드는 `band`와 무변환 frame, 연속 렌더의 hard 자막은 `overlay-rounded`가 대체값입니다. 평가자 한 사람의 선호는 해당 제작자의 선택에만 참고하며 보편적 기본값이나 학습 개선 근거로 삼지 않습니다.

```json
{
  "caption_style": "overlay-rounded",
  "callouts": [{"start_ms": 1000, "end_ms": 4000, "x": 620, "y": 340, "text": "Revenue, margin and orders", "size": 24}],
  "highlights": [{"start_ms": 1000, "end_ms": 4000, "rects": [{"x": 120, "y": 320, "w": 420, "h": 120}], "zoom": true, "margin": 32, "max_scale": 2}]
}
```

모든 좌표는 짝수 padding, zoom이나 자막 band 적용 전의 동일 크기 원본 캡처 frame 안의 픽셀입니다. 기록기의 viewport `cue_targets`는 실제 screenshot 배율, crop 원점과 frame 치수로 변환합니다. 이 매핑과 캡처 전용 출처를 보존합니다. 관찰한 beat 시간을 재사용하고 scroll/레이아웃 변경 후 좌표를 갱신합니다. 기하 구조가 바뀌면 구간을 나눕니다. 오래된 사각형은 움직이는 대상을 보호할 수 없습니다. `rects`는 이미 캡처한 강조 영역을 설명합니다. 조립은 UI 상태를 만들어 내거나 사라짐 badge를 그리지 않습니다. 필요한 이미지 내 출처 tag를 보호 사각형에 포함하거나 자막에 출처 label을 유지합니다.

- `caption_style`: `none`(별도 자막과 band, SRT 생략), `band`(기본값), `overlay`(모서리가 각진 50% 검정 ASS 상자) 또는 `overlay-rounded`(50% 검정 ASS vector 상자와 흰 텍스트)입니다. Overlay는 기존 짝수 padding을 제외하고 원본 높이를 보존합니다. 기본 크기와 위치는 [화면 비율에 따른 자막 배치](#caption-splitting)를 따릅니다. 사용자가 지정한 `--caption-size`를 우선합니다. Style은 SRT sidecar를 변경하지 않습니다. `none`일 때도 선택한 내레이션에는 `narration_requested: true`를 유지합니다. 자막 범위만 건너뛰며 누락/무음 오디오는 여전히 실패합니다. Receipt는 `subtitles: none`, `subtitles_reason: user-disabled`, `captions_path: null`을 반환하며 sidecar는 없습니다. 기본 hold에서 자막 전용 읽기 시간은 제외하지만 측정 오디오와 여유 공간 및 명시적 hold는 계속 적용됩니다. 작성한 자막 텍스트는 원본에 남을 수 있으나 render되지 않습니다. Callout은 별도로 선택된 상태를 유지하고 여전히 libass가 필요합니다. 자막 끄기는 선택한 callout이나 그 점검을 비활성화하지 않습니다.
- `callouts`: 원본 frame의 왼쪽 위 `x/y`, 일반 `text`, 관찰 구간과 선택적 명목 `size`(기본값은 원본 높이의 2.5%, 최소 12px)입니다. 얇은 테두리, 왼쪽 강조선, 어두운 텍스트와 옅은 그림자가 있는 흰 카드를 render합니다. 실제 libass 글리프 경계로 줄바꿈과 padding을 결정하며 추가 이미지 library는 필요하지 않습니다. 너무 큰 카드, 누락 글리프, 겹치는 카드나 활성 대상을 가리는 카드는 실패하며 작성 수정이 필요합니다.
- `highlights`: 순서가 있고 겹치지 않는 구간입니다. 각 `rects`는 줌 대상인 동시에 기본적으로 외곽선 강조 대상입니다. `outline`(기본 true), `outline_color`(RRGGBB, 기본 `FFCC00`), `outline_width`(기본 4px), `outline_radius`(기본 8px), `outline_padding`(기본 4px)으로 지정합니다. 박스는 확대 전에 원본 좌표계에서 그리며 각 highlight의 ASS 구간 시작/끝에 맞춰 종료됩니다. 색은 대상 화면의 기존 강조색과 혼동되지 않게 고릅니다. `outline: false`면 박스 없이 확대만 합니다. 동시 group은 하나의 `rects` 목록에 결합합니다. `zoom` 기본값은 true이며 false는 확대하지 않고 대상을 자막으로부터 보호합니다. 모든 사각형과 구간에 겹치는 모든 callout의 합집합에 `margin`(기본값 32px, 정수 crop을 위해 내부적으로 최소 2px)을 더하고 출력 종횡비에 맞춘 뒤 원본 범위로 제한합니다. 배율은 영역 맞춤과 `max_scale`(기본값 2, 허용 1-10)로 제한됩니다. 고정 크기 `zoompan`은 입력 frame 번호/출력 fps를 사용하며 양 끝에 500ms smoothstep을 적용합니다. 1초 미만 구간은 각 전환에 길이의 절반을 사용합니다. 원본 타이밍을 늘이지 않습니다. 정수 crop에도 약간의 움직임 떨림이 생길 수 있습니다. 원점을 범위 제한하고 올림 처리한 RGB crop은 최종 4:2:0 인코딩 전에 원본 가장자리에 맞닿은 테두리를 보존합니다.

Filter 순서는 fps/짝수 padding, callout, 고정 canvas zoom, 선택적 band, 자막 순입니다. 카드는 UI와 함께 확대되지만 자막 크기는 유지됩니다. 가변 크기 `scale` 뒤의 `crop`은 filter를 재초기화하고 시간/frame counter를 재설정할 수 있습니다. Animation zoom에 사용하지 않습니다.

각 overlay 자막은 실제 ASS centisecond 경계(요청 시간과 함께 보고됨)를 사용하여 전체 구간과 zoom 전환에 걸쳐 보호 대상/카드 기하 구조를 점검합니다. 아래 상자가 겹치면 위 위치를 사용하고 `caption moved to top to keep highlights visible: <time>`을 기록합니다. 두 위치 모두 충돌하면 실패 처리하고 `band`를 사용하거나 명확한 안전 영역으로 다시 캡처합니다. 반환된 `presentation` 기하 정보를 읽고 디코딩 frame을 검사합니다. 기하 점검은 cue 사실, 글리프 가독성이나 미관을 입증하지 못합니다. 각 callout의 중간 frame과 각 zoom의 전환/중간 frame을 확인합니다. **각 highlight마다 중간 시점의 디코딩된 프레임 시트를 확인해 외곽선이 정확한 대상 전체를 감싸는지 검사합니다.** 구간 시작/끝 직전·직후에도 인접 highlight의 박스가 새어 나오지 않는지 확인하고, 실패하면 결과를 완료로 취급하지 않습니다. 실제 상자 padding을 비교합니다(자막 좌우 차이는 글자 크기의 최대 30%, 카드 상하 차이는 최대 20%). 다른 style을 위해 원본 캡처 frame을 보존합니다. libass가 없으면 필수 텍스트 효과와 그에 의존하는 zoom을 차단합니다. 의존성 설치나 완료 주장 권한을 부여하지 않습니다.

<a id="quality-and-recovery"></a>
## 품질과 복구

MP4는 `libx264`, `yuv420p`와 명시적 CRF 18을 사용합니다. 전체 색 범위(`yuvj420p`)로 나오는 ExplainRoo 렌더도 제한 범위로 변환합니다. Receipt의 `color_range`와 `color_space`는 출력에 기록된 값이며, 입력에 색 정보가 없으면 `null`일 수 있습니다. `--crf <integer>`는 MP4에만 0-51을 선택합니다. 낮은 값은 더 많은 세부를 보존하지만 크기가 커질 수 있습니다. GIF는 명시적 `--crf`를 거부합니다. 동일 크기 원본 frame에는 짝수 치수 padding과 기본 evidence 자막 band만 적용하여 치수를 유지합니다(선택한 overlay style은 band를 생략합니다). 작성이나 캡처 중 해상도 변경을 피합니다. Receipt는 `encoder`, 요청한 `crf`, 인코딩된 `width`/`height`와 `pixel_format`을 보고합니다. CRF는 encoder 설정이며 측정한 시각 품질 점수나 무손실 주장이 아닙니다. 4:2:0 색 변환은 CRF 0에서도 가느다란 유색 텍스트를 흐리게 할 수 있습니다. 실제 편집본을 검사합니다.

도우미는 실제 codec, 길이와 전체 디코딩을 확인하고 미디어 품질을 기존 애플리케이션 필드 `verification_status: not-assessed`와 별도로 보고합니다. 사실 내용을 판단하거나 사람이 내레이션을 들었음을 입증할 수는 없습니다. Contact sheet와 실제 frame을 검사합니다. 반복 frame 경고는 `evidence`에 관한 것입니다. `explainer`에서 정지 이미지를 유지하는 것은 의도적입니다.

Hard 자막은 실제 `subtitles` 필터를 사전 점검하고 `filename` 옵션을 사용합니다. 필수 필터가 없으면 사전 검사와 조립 모두 파일 생성 전에 exit 2, `media_status: blocked`, `prerequisite: ffmpeg-subtitles-filter`, `output_created: false`로 끝납니다. 별도 자막 대안이 허용되면 `caption_delivery: soft`로 다시 검사·조립합니다. MP4는 자막 트랙과 SRT·WebVTT, GIF는 별도 자막 파일만 제공합니다. 필수 합성 고지·텍스트 효과·외곽선에 필터가 필요하면 계속 차단합니다. Hard 자막 완료로 보고하지 않습니다. 누락된 필터는 [영상 도구 준비](../../external-production.md)에 따라 복구하고 재검사합니다. 직접 복구할 수 없는 사용자 조작만 `tk-wizard`에 인계합니다. Frame 합성 자막을 구현하지 않습니다. ffmpeg-full 같은 플랫폼별 패키지를 제안하기 전에 기존 패키지/PATH 충돌을 검사합니다.

UI 녹화(`evidence`)의 기본 hard 자막은 검정 하단 band(`pad`)를 추가하여 전체 UI를 보존합니다. 기본 명목 글자 크기는 최종 출력 높이의 5%입니다. `--caption-size <px>`로 재정의합니다(양수이며 최대 원본 높이의 절반). Band는 글자 높이 2개를 담으며 최소 48px입니다. 도우미는 크기와 가운데 정렬 세로 여백을 libass의 288-unit SRT 좌표계로 변환합니다. Receipt는 명목 `caption_size_px`와 `caption_band_px`를 노출합니다. 실제 글리프 경계는 설치 font에 따라 달라집니다. 한국어 자막의 글꼴 후보와 배포 조건은 [한글 글꼴 참고](korean-fonts.md)를 확인합니다. Soft 자막 style은 player가 계속 담당합니다. 디코딩 frame에서 글리프 지원, 줄바꿈과 band 넘침을 검사하고 필요하면 자막을 줄이거나 나눕니다. Render된 explainer 카드는 작성한 레이아웃을 유지합니다.

인코딩 실패는 exit 1과 범위가 제한되고 민감 정보가 제거된 진단을 반환하며 입력과 이전 출력을 보존합니다. 준비된 출력은 exit 0을 반환합니다. 무관한 파일을 덮어쓰거나 용량이 큰 GIF를 잃지 않습니다. 5MiB는 목표이며 눈에 보이는 경고를 제공합니다. 검사를 마친 GIF를 PR에 올릴 때는 [tk-pr-open의 첨부 절차](../../../../tk-pr-open/references/attachments.md)를 따릅니다.

<a id="caption-splitting"></a>
## 긴 자막의 의미 단위 분할

내레이션 자막은 첫 발화부터 한 번에 한 구절을 한 줄로 보여 줍니다. 한국어 원고를 쓸 때 가로는 한 줄에 14~18자, 세로는 10~13자를 기준으로 삼습니다. 짧은 구절은 그대로 둡니다. 한 번에 읽어야 뜻이 통할 때만 두 줄을 씁니다. 장면 제목과 강조 문구는 내레이션 자막과 별도로 배치합니다.

긴 문장은 글자를 줄이기 전에 절이 끝나거나 화자가 쉬는 곳에서 나눕니다. 수와 단위, 꾸미는 말과 명사, 고유명사는 함께 둡니다. 표시 원문과 발화 순서를 유지하고, 합성한 음성에서 실제 구절의 시작과 끝을 확인해 `captions[]`에 기록합니다. 문장을 한 번에 합성했다면 아래 [구절 시각 계산](#caption-times)을 사용합니다. 같은 시간에 두 줄로 표시할 때는 원문에 줄바꿈을 넣습니다. 조립기는 작성한 구간의 시작과 끝을 유지합니다.

<a id="caption-times"></a>
### 구절 시각 계산

같은 화자로 구절도 따로 합성합니다. [배치 도우미](../scripts/place_narration.py)에 쓰는 `timeline.json`의 각 클립에 구절을 추가하고 실행합니다. 영상 프로젝트를 만들 때 쓴 `scenes` 형식의 파일도 그대로 읽습니다.

```json
{"duration_s":8,"clips":[{"path":"s1.wav","start_s":0.5,"phrases":[{"text":"먼저 수량을 세고,","path":"s1-1.wav"},{"text":"장부에 적습니다.","path":"s1-2.wav"}]}]}
```

```sh
python3 <loaded-package>/scripts/caption_times.py --timeline timeline.json
```

도우미는 문장 앞뒤의 무음을 뺀 발화 길이를 구절별 합성 길이의 비율로 나누고, 가까운 쉼이 있으면 그 쉼에 맞춥니다. 출력의 `captions`는 조립 manifest에 넣습니다. `clips`에는 실제 발화의 시작과 끝, 끝 무음 길이가 있습니다. `estimated_ends`에 나온 구절은 맞는 쉼이 없어 끝 시각을 비율로만 정한 것이므로 먼저 들어 봅니다. 한국어 문장 9개를 두 화자로 합성해 음향 정렬 결과와 비교했을 때 경계 40개의 차이는 평균 약 36ms, 최대 156ms였습니다. 사람이 들어 확인한 값은 아닙니다.

### 화면 비율에 따른 자막 배치

영상 위에 입히는 자막(`overlay`, `overlay-rounded`)에는 다음 기본값을 씁니다.

- 가로 1920×1080에서는 52px 글자를 씁니다. 상자 아래에 화면 높이의 6%를 남기고 좌우에 각각 5% 이상을 비웁니다. 해상도가 달라지면 높이에 비례해 조절합니다.
- 세로 1080×1920에서는 44px 글자를 씁니다. 상자는 가로 가운데에 두고 아래 3.5%를 비웁니다. 상자 최대 너비는 화면의 78%입니다. 너비에 비례해 조절하고 가로 기준으로 계산한 글자 크기를 상한으로 둡니다.
- 두 줄이어도 상자는 하나입니다. 폭은 더 긴 줄에 맞춥니다. 좌우에는 글자 크기의 45%씩, 측정한 글자 잉크의 위와 아래에는 25%씩 여백을 둡니다. 글꼴 em 상자로 높이를 늘리지 않습니다. 배경이 계속 어둡고 충분히 읽히면 `overlay-rounded`에 `caption_box_alpha: 0`을 지정해 상자를 빼고 그림자를 넣을 수 있습니다.

사전 검사는 `build_movie.py --check-only --compact`를 씁니다. `presentation.caption_table`이 있으면 `columns` 순서로 `rows`의 각 자막을 읽습니다. 표가 없으면 기존 `presentation.caption_boxes[]`를 사용합니다. 각 자막의 위치와 크기(`rect`), 화면 높이에서 차지하는 비율(`height_ratio`), 줄 수(`lines`)를 확인합니다. 조립기는 글리프를 실측해 줄을 바꾸고, 두 줄이 되거나 권장 길이를 넘으면 경고합니다. 전각 문자는 한 글자, 나머지는 반 글자로 계산합니다. 세 줄 이상이면 조립을 중단합니다. 경고 구간은 발화 경계를 다시 확인합니다. 기존 SRT 방식의 정지 장면과 하단 띠 자막은 출력 높이의 5%를 유지하고 `caption_lines_estimate`로 예상 줄 수를 알립니다.

실제 MP4와 휴대폰 크기의 플레이어에서 긴 구절과 상단으로 옮겨진 자막을 확인합니다. 중요한 그림과 글자, 재생 버튼, 쇼츠 설명 영역이 겹치면 구도나 분할 지점을 조정합니다. 게시할 때는 앱의 시각 가이드로 실제 가림 영역을 다시 확인합니다.

<a id="영상-미리보기-이미지"></a>
## 영상 미리보기 이미지

모든 MP4 전달본에는 썸네일을 만들고 0번 프레임을 그 썸네일로 바꿉니다. 메신저, 파일 탐색기, 휴대폰 갤러리는 대부분 첫 프레임을 미리보기로 보여 주기 때문입니다. 관찰 근거 영상과 화면 녹화 데모에도 적용하고, 바꾸기 전 MP4는 작업 묶음에 보존합니다. 피드백을 반영해 새 판을 조립하면 썸네일 적용도 새 판에 다시 합니다.

썸네일은 영상과 같은 비율의 `<stem>.thumbnail.png`입니다. 대표 장면 위에 영상이 약속하는 내용을 큰 제목으로 올립니다. 쇼츠는 앱 UI에 가리지 않도록 핵심 글자를 화면 가운데 영역에 둡니다. 새 모션은 같은 제작 도구에서 썸네일 전용 장면을 실제 출력 크기의 정지 화면으로 렌더합니다. 녹화나 제공 영상은 대표 프레임을 배경으로 같은 방식의 장면을 만듭니다. 새 래스터 그림을 생성해야 하면 `tk-image`의 설치와 승인 범위를 확인합니다. 썸네일은 실제 크기로 열어 글자 겹침과 잘림을 확인합니다.

검증한 최종 MP4에 다음 도우미를 실행합니다. 공유용 압축본은 압축 전 원본 화질 MP4를 입력으로 하고 [공유용 CRF](#compressed-video-delivery)를 지정해 화면을 한 번만 다시 인코딩합니다.

```sh
python3 <loaded-package>/scripts/stamp_thumbnail.py --video <final.mp4> --thumbnail <stem>.thumbnail.png --output <stem>.mp4 --crf <CRF> --poster <stem>.poster.jpg
```

도우미는 0번 프레임만 바꾸고 같은 이미지를 cover art로 넣습니다. 음성은 패킷을 그대로 복사합니다. 프레임 수와 길이, 음성 패킷, 0번 프레임과 썸네일의 일치, 1번 프레임과 원본의 일치, cover art를 확인한 뒤에만 새 파일을 쓰고 원본과 기존 출력은 바꾸지 않습니다. 결과 JSON의 SSIM 값을 기록합니다. 자막 MP4와 자막 없는 MP4를 함께 전달하면 두 파일에 같은 썸네일을 넣습니다. 재생을 시작하면 썸네일이 1프레임 보이고, 반복 재생에서는 반복마다 보입니다. `--poster`로 쓴 JPEG를 플레이어 poster로 사용합니다.

도우미가 실패하면 원인과 0번 프레임에 썸네일이 빠졌다는 사실을 보고하고, 자막 없는 사본이 있으면 그 파일에서, 없으면 기본 MP4에서 첫 장면이 드러나는
프레임을 `<stem>.poster.jpg`로 만듭니다. 이미 설치된 FFmpeg/ffprobe만 사용합니다.

```sh
python3 <loaded-package>/scripts/make_poster.py --video <unsubtitled-or-main.mp4> --output <stem>.poster.jpg
```

기본 추출 시각은 0.5초와 영상 길이 절반 중 작은 값입니다. 이는 첫 장면이 보인다는 보장이 아닙니다.
이미지를 직접 검사하고 검거나 페이드 중이거나 자막이 겹치면 같은 첫 장면 안의 `--at <seconds>`를
선택해 새 실행 경로로 다시 추출합니다. 자막이 없는 사본이 있으면 자막판의 프레임으로 대신하지 않습니다.
도우미는 원본 영상을 바꾸거나 재생 offset을 만들지 않고 기존 출력도 덮어쓰지 않습니다. 전달 폴더의
고정 이름 교체는 기존의 검증 후 교체 절차를 따릅니다. 실패하면 영상은 보존하고 poster 공백을 보고합니다.

플레이어에는 `--poster <image>`를 넘깁니다. 상대 poster 경로는 영상 폴더 기준으로 해석하며, 절대 경로도 지원합니다. 생략 시 영상 옆의 같은 stem `.poster.jpg`가 있으면
이를 검증해 사용합니다. 공유 HTML에는 압축한 포스터를 내장합니다.
미리보기 때문에 `src`에 `#t=`를 붙이거나 초기 seek·autoplay·자동 mute를 추가하지 않습니다.
재생 전 poster와 0:00부터 첫 내레이션·자막이 시작되는지를 별도로 확인합니다.

<a id="feedback-player"></a>
## 피드백 플레이어

같은 작업의 전달 폴더에는 고정 파일명을 씁니다. HTML 이름이 페이지와 충돌하면 `--output`으로 다른 이름을 지정합니다. 기존 파일은 기본 거부하며 같은 요청의 실행 소유 플레이어만 `--replace`로 갱신합니다.
설치된 tk-artifacts의 정확한 frontmatter를 검사하려면 플레이어를 실행하는 승인된 Python 환경에 PyYAML이 필요합니다. 파서가 없으면 이 부가 HTML 분기를 중단하고 필요한 선행 조건을 안내합니다. MP4를 만든 뒤(SRT sidecar는 선택) 다음 명령으로 영상 옆의 `<stem>.player.html`을 만듭니다.

```sh
python3 <loaded-package>/scripts/make_feedback_player.py --video <out.mp4> --captions <out.srt> --title "<영상 제목>" --writing-root <tk-explain>/references/html --poster /<video-dir>/<stem>.poster.jpg
```

`<tk-explain>/references/html`은 현재 설치된 공통 자원의 소유자이며 누락·식별 불일치이면 이 부가 HTML 분기만 중단합니다. 공유 HTML에는 압축해 검증한 MP4와 포스터 및 자막을 내장하고 원본은 작업 묶음에 보존합니다. 다운로드 버튼을 누르면 HTML에 내장한 Base64를 MP4 바이트로 복원합니다. 재생과 다운로드가 같은 MP4를 쓰면 HTML에도 한 번만 포함합니다. 호스트의 파일 크기 상한을 알고 있으면 `--max-html-bytes`로 비교합니다. 피드백 HTML은 GIF에서 생략합니다.
만든 플레이어와 내장하기 전 공유용 MP4를 [재생 검사 도우미](../../../../tk-explain/references/html/references/html-output.md#media-check)에 함께 넘겨 재생·종료와 다운로드 바이트를 확인합니다.
생성 실패는 사유와 함께 보고하며 완성 영상 전달은 계속합니다.
플레이어는 영상 메타데이터를 읽으면 표시 영역을 원본 비율로 맞춥니다. `영역 비율`에서 4:3, 16:9, 9:16을 고르면 영상 전체가 그 안에 들어갑니다.
영상 아래 현재 자막은 한 줄로 표시하고 긴 문장은 말줄임합니다. `전문`은 대본의 해당 시각으로 이동합니다. 넓은 화면은 옆의 대본 상자 안에서 재생 위치를 따라갑니다. 좁은 화면에서는 영상과 피드백 아래에서 대본을 펼치고 페이지를 스크롤합니다.
배속(0.75×–2×), 시스템/라이트/다크 테마와 영상 로드 실패 시 로컬 파일 선택을 제공합니다.
입력 시작(focus 또는 첫 input)의 시각을 기록하고 기본적으로 일시정지합니다. 입력 중 seek는 기록 시각을 바꾸지 않습니다. 내용이 있고 현재 위치와 기록 시각이 1초 이상 다르면 `지금 위치(mm:ss)로 바꾸기` 버튼을 보여 줍니다. 버튼은 기록 시각과 자막만 바꾸고 쓴 내용과 입력 커서는 유지하며 툴팁으로 동작을 설명합니다.
저장 버튼 또는 Ctrl/⌘+Enter로 누적하며 IME 조합 중에는 확정 뒤 저장합니다. 빈 내용은 거부합니다.
목록은 시각순으로 선택·이동·수정·삭제할 수 있고 선택 항목을 Markdown으로 복사합니다. 모두 지우기는 확인을 거칩니다.
`localStorage` 키는 `video-feedback:` 뒤에 `[플레이어의 정확한 경로, 영상 이름, 영상 sha256 앞 12자와 cue를 결합한 해시]`를 JSON으로 직렬화합니다. 영상 바이트나 cue가 바뀌면 같은 플레이어·영상의 이전 판 키만 지우고, 같은 입력을 다시 만들면 목록을 유지합니다. 다른 파일·배속·공통 `archify-theme` 키는 보존합니다. 저장 불가 시 복사를 안내하고 계속 동작합니다. 수정은 제자리 저장·취소·IME 확정 뒤 단축키 저장을 지원하며 빈 수정은 거부하고 `edited_at`을 기록합니다. Esc는 수정만 취소합니다. 외부 요청·CDN·폰트 다운로드는 없습니다.
입력 밖 K/스페이스는 재생·정지, J/L은 5초 이동, </>는 배속, N은 입력, Esc는 입력 종료입니다.

복사 결과는 제목·영상 파일명·건수와 `- [00:12] 피드백` 및 있는 경우에만 그 시각 자막을 포함합니다. SRT가 없으면 --captions를 생략하며 대본 열을 숨깁니다.
위치 찍기를 켜면 일시정지하고 크게 표시한 영상의 실제 프레임에 드래그하거나 키보드로 좌표 입력을 조정합니다. 저장은 시각·퍼센트 좌표·텍스트만 유지하고 이미지는 저장하지 않습니다. 목록의 시각 버튼은 프레임으로 이동해 영역을 다시 표시합니다. 복사 예: `- [00:12] (x62 y8 w20 h10) 피드백`. 수신 측은 원본 MP4에서 ffmpeg로 해당 시각의 프레임과 영역을 추출합니다. 자막 없는 MP4의 입력·저장·목록·복사 및 위치 복원은 실제 브라우저에서 확인합니다.
피드백 본문의 줄바꿈은 ` / `로 합칩니다. 붙여 넣은 피드백은 시각으로 beat을 찾고 같은 지적이
다른 장면에도 해당하는지 원고 전체를 검색해 함께 고칩니다. 실제 OS 한글 입력기·클립보드와 브라우저별
동작을 검사하지 않았다면 합성 이벤트나 문자열 확인을 실제 입력·복사 검증으로 보고하지 않습니다.

<a id="narrated-output-bundle"></a>
## 설명 MP4 전달 묶음

[자막 선택 기준](../../media-preferences.md#caption-choice)에 따라 별도 자막을 생략할 때는 `caption_delivery: none`과 `caption_style: none`으로 조립합니다. 자막 상자 설정을 빼고 음원 대조와 내레이션 검사를 유지합니다. 합성 음성을 썼다면 `tts_receipts`를 전달해 [필수 고지](#tts-disclosure-gate)만 한 번 입힙니다. 장면 안에 같은 고지를 따로 그리면 중복됩니다. 별도 SRT 없이 같은 MP4를 피드백 HTML의 재생과 다운로드에 사용합니다.

내레이션이 있는 직접 작성 설명에 hard 자막을 넣을 때는 같은 렌더와 음원에서 자막 없는 MP4, libass hard 자막 MP4와 SRT를 만듭니다. 자막 없는 사본은 `caption_box_color`와 `caption_box_alpha`를 제거하고 `caption_delivery: none`과 `caption_style: none`으로 조립합니다. `narration_requested`, 기준 WAV와 `tts_receipts`를 두 manifest에 보존합니다. 기본 `overlay-rounded` hard 자막은 조립 영수증에 `caption_style_spec`을 기록합니다. 피드백 HTML에 자막 없는 MP4, `--captions <hard.srt>`와 `--caption-style <hard-receipt.json>`을 전달하면 시스템 글꼴과 화면 비례 배치로 자막을 표시합니다. 글자 폭과 줄바꿈은 MP4에 입힌 자막과 달라질 수 있습니다. 자막 버튼으로 끌 수 있습니다. 영상이 작게 표시되면 하단 자막을 브라우저 재생 조작부 위로 올립니다. `band`, `overlay` 또는 브라우저 자막 트랙이 필요한 경우 `--native-captions`를 사용합니다. `--download-video <hard.mp4>`로 다운로드 파일을 연결하고 해당 MP4에서 libass 자막의 위치와 겹침을 확인합니다. 두 자막 옵션을 모두 생략하면 SRT를 대본과 피드백에만 사용합니다. 명시적 soft/off 선택과 접근성 자막 요청을 우선합니다.

원본 픽셀에 이미 자막이 있으면 `caption_delivery: none`으로 기존 자막을 보존하고 `tts_receipts`의 필수 합성 고지만 추가합니다. 기존 SRT는 피드백에 넘길 수 있으며 이 경로에서는 `--native-captions`를 생략합니다. 첫·중간·끝에서 고지와 기존 자막의 위치를 확인합니다. 겹치면 원본과 고지의 위치를 조정할 수 있는 경로를 확인합니다.

내장 음성이 있는 렌더는 승인된 재생 타이밍의 원본 WAV를 `narration_reference_path`로 지정합니다. 음악이나 효과음이 섞인 트랙은 조립 전 최종 믹스 WAV를 음원 대조 기준으로 사용합니다. 내레이션이 있는 animation에서 마지막 발화 뒤에 무음·음악·효과음이 남으면 영상 0초부터 마지막 발화 끝까지만 담은 낭독 전용 WAV를 `speech_reference_path`로 지정합니다. 이 파일은 자막 종료 시각을 검증하며 전체 믹스를 대체하지 않습니다. 자막이 있으면 조립기는 이 파일의 끝과 마지막 자막 끝이 한 프레임 이내인지 확인합니다. 별도 WAV 입력과 합성된 장면 WAV는 `narration_requested: true`에서 조립기가 자동 대조합니다. 조립기는 실제 최종 MP4와 기준 WAV를 같은 모노 8kHz PCM으로 디코딩합니다. MP4 재생 시작부터 오디오 트랙이 시작될 때까지는 무음으로 반영합니다. 1초 단위로 비무음 구간의 파형 유사도와 레벨 및 끝부분 무음을 비교합니다. `audio_comparison`의 상태와 불일치 초를 확인합니다. 이 비교에서는 -45dBFS 근처보다 조용한 구간을 제외하며, 소리가 있는 구간의 진폭 비율은 0.5~2, 파형 유사도는 0.8 이상이어야 합니다. 기준 WAV와 타임라인이 다르면 먼저 승인된 타임라인으로 맞춥니다. 최종본에서 원고의 첫·중간·마지막 발화를 듣고 화면 글이나 자막과 시점이 맞는지 확인합니다.

기존 설치와 새 설치 모두 `scripts/build_movie.py --diagnose-ffmpeg`에서 `subtitles_filter: true`를 확인한 경로로 hard 자막과 합성 고지를 처리합니다. 탐색 순서는 [입력과 타이밍](#inputs-and-timing)을 따릅니다.

<a id="tts-disclosure-gate"></a>
## TTS 고지 게이트

TTS 엔진이나 외부 합성 도구를 사용한 모든 음성은 실행 소유 폴더의 receipt를 `tts_receipts: ["/absolute/run/tts.json"]`로 전달합니다. tiger-audio의 `--json` 출력은 그대로 receipt로 씁니다. 조립기는 기본 고지를 `AI 합성 음성`으로 한 번 표시합니다. 이전 기본 문구의 receipt도 같은 짧은 문구로 처리하며 별도로 제공한 추가 고지는 보존합니다. 외부 도구가 receipt를 제공하지 않으면 [공통 TTS 고지 정본](../../../../tk-audio/references/tts/workflow.md#synthetic-speech-disclosure)에 따라 TigerKit receipt를 작성합니다. 조립기는 waveform만으로 합성 음성을 알아낼 수 없으므로 `tts_receipts`가 비어 있으면 합성 음성 고지를 만들지 않습니다. TTS를 사용했는데 receipt가 빠졌으면 `media_status: ready`도 고지 증거가 아니므로 전달을 보류하고 receipt를 추가해 다시 조립합니다. `disclosure_required`와 `disclosure_notice`가 없는 receipt에도 조립기는 같은 기본 고지를 적용하고, 명시적으로 고지를 끄거나 빈 문구를 전달하면 실패 처리합니다. 공통 문구와 엔진 예외 없음 계약은 [음성 모듈의 합성 고지](../../../../tk-audio/references/tts/workflow.md#synthetic-speech-disclosure)를 따르고 receipt가 추가한 문구도 표시합니다.

조립기는 캡처·카드·연속 렌더링 영상의 전 구간에 옅은 회색 고지를 표시합니다. 글자는 화면의 짧은 변에 맞춰 키우되 작은 프레임에서도 한글 획을 구별할 수 있도록 최소 크기를 둡니다. 배경 상자 없이 짙은 회색 둘레로 글자와 장면을 구분합니다.

필수 고지는 전용 ASS 레이어로 확대·crop·자막 처리 후 입힙니다. 한 줄에 들어가지 않으면 고지 문구마다 줄을 나누고, 긴 문구는 글자 크기를 유지한 채 가용 폭에 맞춰 줄을 나눕니다. 조립기는 자막 글자, 강조 테두리의 획과 callout의 출력 영역을 확인하고, 오른쪽 아래부터 왼쪽 아래, 오른쪽 위, 왼쪽 위 순서로 전 구간에 사용할 위치를 고릅니다. 고지 전문이 화면에 들어가지 않거나 네 모서리에서 모두 다른 요소와 겹치면 조립을 실패 처리합니다.

기존 callout·hard 자막·`disclosure_scene` 선언이 있어도 조립기는 필수 고지 레이어를 적용합니다. 원본에 고지를 직접 넣었다면 중복 표시를 정리합니다. 첫·중간·끝의 디코딩 프레임을 원본 해상도와 실제 축소 시청 크기에서 확인합니다. 밝은 장면, 어두운 장면, 명암이 섞인 장면에서 글자와 둘레가 읽히고 자막·강조·callout과 겹치지 않아야 합니다. `scripts/disclosure.py`의 전 구간 검사도 유지합니다. SRT와 피드백 플레이어에 고지 반복은 강제하지 않습니다.

<a id="feedback-revision-loop"></a>
## 피드백을 반영하는 새 판

작업 폴더에는 새 판마다 이전 장면 코드·원고·측정 타이밍·수동 자막 분할 표를 판 번호와 함께 보존합니다. 실행 소유 폴더에 `presentation-decisions.md`를 두고 박스 색·굵기·반경·여백, 고지 스타일, 확정 zoom 값, 단축/프레임 분할 결정을 기록합니다. 재조립 전에는 이 기록을 읽고 같은 표현 결정을 유지합니다. 요청 범위에서 가역적 표현을 바꿀 때는 변경 이유를 한 줄로 알리고 기록을 갱신합니다. 사용자가 직접 확정한 조건을 바꿔야 하면 변경이 필요한 결정만 확인합니다. 전달 폴더에는 검증된 최신 영상·HTML을 고정 이름 한 벌로 교체합니다. 조립기는 여전히 기존 출력 덮어쓰기를 거부하므로 동일 출력 이름을 재사용할 때 이전 출력은 **복사가 아니라 보관 폴더로 이동**한 뒤 조립합니다. 새 실행 경로에서 생성·검증한 뒤 실행 소유 전달 파일만 원자적으로 갱신합니다. 사용자 파일이나 브라우저 기준 캡처는 이 교체 규칙의 대상이 아닙니다. 바뀐 문장만 재합성하고 나머지 오디오는 일반 파일로 복사합니다. 문장 시작과 측정 길이에 애니메이션을 묶고, 길이가 바뀌면 뒤 장면과 자막을 다시 계산합니다. 시작할 때마다 설치된 tk-video, 글쓰기 공통 참조, [tk-audio 음성 모듈](../../../../tk-audio/references/tts/workflow.md)의 revision 또는 콘텐츠 해시/수정 시각을 이전 기록과 비교하고 달라진 관련 지침을 다시 읽어 적용합니다. 재합성 수·보존 파일·revision 비교를 기존 근거에 남깁니다.
렌더를 중단하면 실행 소유 셸뿐 아니라 렌더·조립·인코딩 자식 프로세스의 종료까지 확인합니다. 기존 종료/정리 소유권 계약을 따르고 이전 출력은 보존하여 식별합니다. 같은 판 번호를 재사용하지 않습니다.

`overlay-rounded`는 `caption_box_color: "RRGGBB"`와 `caption_box_alpha`(0은 투명, 1은 불투명)를 받을 수 있습니다. 대체값은 검정(`000000`), 0.5이며 다크 배경에서는 예를 들어 `5A5A5A`, 0.65부터 대비를 확인합니다. 다른 style에 두 필드를 넘기면 실패하며 자막 없는 사본에서는 제거합니다.

<a id="compressed-video-delivery"></a>
## 공유용 MP4 압축

최종 공유 영상은 기존 조립기에서 원본 화질로 조립한 뒤 [썸네일 도우미](#영상-미리보기-이미지)에 아래 CRF를 지정해 H.264 MP4로 압축합니다. 화면은 이 단계에서 한 번만 다시 인코딩합니다. 내레이션·음악이 포함되면 MP4에 오디오를 유지합니다. 유튜브, 쇼츠와 메신저용으로 원래 비율과 해상도를 유지하고, 명시한 크기 제한이나 출력 형식이 있으면 우선합니다. 아래 값은 최종 공유본을 조립할 때 사용합니다. 썸네일까지 넣어 요구에 맞게 압축하고 검증한 MP4는 재사용합니다.

정지 장면 위주 내레이션은 1080p를 유지하며 `--crf 28`을 시작값으로 선택할 수 있고 26-28을 비교합니다.
음악·효과음이 섞인 모션의 공유 사본은 `--crf 24`를 비교 시작값으로 삼고 믹스를 유지합니다. 2026-12-11 제작 회고에서는 CRF 18 대비 2D 사본이 45%, 3D 사본이 40%였고 평균 VMAF는 각각 97.4, 97.1이었습니다. 같은 3D 영상에서 CRF 28은 평균 95.8이었고, 프레임의 1.5%가 90 미만이었습니다. 움직임이 많은 장면과 작은 글자를 원래 크기로 확인하고 공유 사본에 맞는 값을 고릅니다.

이는 특정 장면에서 확인한 절충값이며 글자 선명도나 SSIM을 일반적으로 보장하지 않습니다. 작은 글자·빠른 움직임·색상 경계는 디코딩한 프레임으로 확인하고 필요하면 값을 낮춥니다. 저수준 기본 CRF 18과 관찰 근거 영상의 기본값은 유지합니다. MP4 H.264와 모노 내레이션으로 호환성을 우선하며 선택한 전달 묶음과 장면 안의 합성 고지는 그대로 유지합니다.

결과를 공유할 때는 사용자가 다운로드할 MP4의 크기를 직접 확인하고, 공유용으로 압축했는지 함께 알립니다. 예를 들어 “공유용으로 압축했습니다(H.264, CRF 22). 파일 크기는 27.4 MB입니다.”처럼 씁니다. 코덱과 CRF는 최종 파일의 인코딩 기록에서 확인한 값만 적습니다.

기존 MP4를 그대로 전달하면 “추가 압축 없이 기존 MP4를 사용했습니다”라고 알립니다. 압축 여부를 확인할 수 없으면 “공유용 압축 여부는 확인하지 못했습니다”라고 밝힙니다.
