# Explainroo 설명 모션

설명 모션의 첫 후보는 공식 Explainroo `v0.6.2`입니다. 이 버전의 고정 commit은 `6b618b5117dd4a2c7df13900907da2726bec4c1b`입니다. 필요한 런타임과 설치 승인은 [외부 제작 도구](../external-production.md)를 따릅니다. [공식 스킬](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/skills/explainroo/SKILL.md)

<a id="built-in-guides"></a>
## 기본 형식과 장면 가이드

기획 전에 고정 revision의 공식 문서를 읽고, 승인된 작업공간 설치본에서 `explainroo --version`, `explainroo docs`를 실행해 필요한 기능과 지원 조건을 확인합니다. `docs <topic> --sections`로 필요한 절을 고릅니다. `formats`로 가능한 형식을 찾고 후보의 `formats <이름>`을 읽습니다. `docs pictures`와 `docs scene-api`에서 장면과 동작에 필요한 절을 골라 읽습니다. 이 결과로 대표 장면을 구성합니다. 예를 들어 `vertical-short`에서는 첫 화면에 질문을 드러내고, `narrated-explainer`에서는 한 사례를 어떤 순서로 보여 줄지 정합니다. 시청 결과가 달라지는 선택만 [영상 기획 합의](workflow.md#video-planning-frontier)에 올립니다. [공식 형식](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/formats.md) · [공식 장면 가이드](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/pictures.md)

Explainroo 스킬을 호출할 때는 채택한 형식과 적용할 장면 기법을 합의한 기획안과 함께 전달합니다. 플롯, 화면 방향, 길이·비율, 내레이션·화자와 자막에는 사용자 요청과 합의를 템플릿 및 Explainroo 스킬 기본값보다 우선 적용합니다. 세부 타이밍과 배치 등 맡긴 판단은 그 기획안 안에서 구체화합니다. 구현 제한으로 합의한 내용이 달라져야 한다면 [영상 기획 합의](workflow.md#video-planning-frontier)에서 영향받는 결정만 다시 확인합니다.

제작을 승인받으면 `explainroo init <프로젝트-경로>`로 초기화합니다. 템플릿을 채택했다면 `--format <이름>`을 붙이고, 생성된 `format.md`와 예제의 장면 도우미를 활용합니다. 같은 기획안을 `script.md`, `scenes.js`, `video.json`에 옮겨 대사와 화면을 현재 영상에 맞게 작성합니다. `script.md`와 `scenes.js`의 장면 ID를 맞춥니다. 장면 ID를 바꾸면 `video.json`의 `cover`처럼 해당 ID를 참조하는 설정도 갱신합니다. `still`이나 `sheet`에서 핵심 장면의 화면을 합의한 연출과 대조합니다.

<a id="scene-authoring-and-preview"></a>
## 장면 작성과 미리보기

텍스트, 화살표와 강조는 `s.text`, `s.arrow`, `s.annotate` 같은 기본 요소를 우선 검토합니다. 두 목록을 비교할 때는 한 화면에서 함께 읽게 하고, 비교할 값에는 표시를 붙입니다. 한 영역을 가까이 보여 줘야 할 때는 `s.focus`와 실제 카메라 구도를 확인합니다. 사용자 정의 그림은 `s.draw`를 사용하고, 레이아웃 확인이 필요한 그림에는 `box`를 지정합니다. `check`는 그림 내부의 글자를 개별 요소로 검사할 수 없으므로 해당 프레임을 직접 봅니다. [공식 Scene API](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/scene-api.md)

프로젝트 `check`로 배치와 타이밍을 검사합니다. 장면을 수정하면 수정한 장면의 `still`을 먼저 확인합니다. 움직임도 바뀌었으면 `render <프로젝트> --from <시작-초> --to <끝-초> --quality fast --scale 0.5`로 해당 구간을 봅니다. 자막과 안전 영역처럼 실제 픽셀 크기로 판단해야 하는 부분은 원래 크기 정지 화면에서 해당 영역을 잘라 확인합니다. 모든 수정 장면을 확인한 뒤 전체 `--quality final`을 렌더합니다. 15초 미만 영상은 전체 렌더가 구간 확인보다 빠르면 전체본으로 반복 점검할 수 있습니다. [공식 명령](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/commands.md)

## 3D 장면

외부 라이브러리와 브라우저 렌더러가 필요한 장면은 승인된 의존성으로 대표 장면부터 시험합니다. 설치본에서 모듈 로딩, WebGL 컨텍스트와 실제 결과 프레임을 확인합니다. 시간에 따라 계산하는 물리 동작은 고정 간격으로 사전 계산하고 렌더 시각으로 결과를 조회해 같은 시각에 같은 프레임을 그립니다. [공식 Scene API](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/scene-api.md)

## 녹음 입력과 한국어

지원 언어의 제공 음성이나 tk-tts 검증 WAV를 프로젝트의 `assets/`에 두고 `video.json`에 다음 값을 지정합니다.

```json
"voice": { "provider": "recording", "src": "assets/narration.wav" }
```

장면별 WAV는 `src`에 `assets/narration/`을 지정하고 장면 ID와 같은 이름의 파일을 둡니다. 전체 녹음은 `script.md`의 발화에 맞추어 장면별로 나뉘며 `lead`와 `hold`가 장면 간 여백을 더합니다. 녹음 입력도 언어 설정, 단어 타이밍과 발화 검사 조건을 따릅니다. [공식 녹음 입력](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/voices.md#L58-L92)

공식 `v0.6.2` 프로젝트 파서는 `language: "ko"`를 거부합니다. 이 제한은 `recording` provider를 선택해도 적용됩니다. 한국어 내레이션 요청에서는 공식 설치본을 사용해 화면을 렌더하고, 한국어 음성과 자막은 별도로 준비합니다. 프로젝트 소스 변경, 설치 및 인증에는 해당 작업의 별도 권한이 필요합니다. [공식 언어 목록](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/languages.md) · [프로젝트 파서](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/src/project.js)

### 한국어 영상 제작 순서

1. `tk-tts`로 문장이나 장면별 한국어 WAV를 먼저 생성합니다. 사용할 발화와 음성 파일을 확인합니다.
2. 실제 WAV 길이와 의도한 여백으로 장면 길이, 화면이 바뀌는 시점, 자막 시작·종료 시각을 정합니다. 장면 길이는 최소 1초로 두고 영상 프레임 단위로 올림합니다. 장면과 자막에 같은 시간표를 사용합니다.
3. Explainroo 원고의 해당 장면은 내레이션 없이 두고, `min`에 계산한 장면 길이를 지정합니다. 화면 요소의 `at`에는 장면 시작부터 흐른 초를 지정합니다. `pace: 1`, `end: 0`을 지정하고 `targetSeconds`는 비워 둡니다. 렌더 후 장면 시작과 영상 길이가 시간표에 맞는지 확인합니다. [장면 길이](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/writing.md) · [화면 요소 시각](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/scene-api.md)
4. [내레이션 배치 도우미](../video/scripts/place_narration.py)로 시간표를 48kHz 모노 낭독 WAV로 만듭니다. `timeline.json`에는 예를 들어 `{"duration_s": 4.5, "clips": [{"path": "intro.wav", "start_s": 0.4}]}`처럼 전체 길이와 각 WAV의 시작 초를 씁니다. 상대 파일 경로는 JSON 위치를 기준으로 해석합니다. `python3 <tk-video>/references/video/scripts/place_narration.py --timeline timeline.json --out narration.wav`를 실행합니다. 도우미는 목표 샘플 수로 여백을 채우고, FFmpeg 출력 길이·파일 크기와 실행 시간을 제한합니다. 별도 믹스에서 `apad`, `aloop`, `-stream_loop -1` 또는 끝이 없는 lavfi 입력을 사용하면 입력이나 필터에서 길이를 제한하고 출력 `-t`, `-fs`와 실행 시간 상한을 지정합니다. 종료는 유한한 생성 범위와 출력 상한으로 보장합니다. 음악을 섞을 때는 발화 구간에 음악 음량을 낮춰 대사가 들리게 합니다.
5. manifest에 `narration_requested: true`를 지정하고 `tts_receipts`에 생성 기록을 넣습니다. [자막 원문과 발음용 원고 분리](../video/references/narration.md#caption-and-speech-text)에 따라 표시용 자막을 전달합니다. 조립할 음원이 마지막 발화 뒤에도 이어지면(낭독 WAV 끝의 무음이나 믹스의 배경음) 같은 시간표에서 `duration_s`를 마지막 발화 끝으로 지정해 낭독 전용 WAV를 하나 더 만들고 `speech_reference_path`에 넣습니다. 조립기는 이 WAV를 자막 범위 검사에 사용합니다.
6. 음원 구성에 맞는 [연속 영상 조립](../video/references/assembly.md#continuous-rendered-video) 경로를 사용합니다.
   - **낭독만 있을 때** 렌더 사본에서 기존 오디오를 제거하고 `build_movie.py --manifest narration.json --audio narration.wav --output final.mp4`로 조립합니다.
   - **음악이나 효과음도 있을 때** 낭독과 배경음을 영상 시간표에 맞춘 스테레오 WAV로 섞습니다. 아래 명령으로 믹스를 렌더 사본에 넣습니다. manifest에서 `video_path`는 그 렌더 사본, `audio_role`은 `"mixed"`, `narration_reference_path`는 합치기 전의 `mix.wav`를 가리킵니다. `build_movie.py --manifest mixed.json --output final.mp4`로 조립하면 스테레오가 유지되고 원본 WAV와 최종 믹스를 대조합니다.

   ```sh
   ffmpeg -n -i render-cfr.mp4 -i mix.wav -map 0:v:0 -map 1:a:0 \
     -c:v copy -c:a aac -ac 2 -b:a 192k -movflags +faststart render-mixed.mp4
   ```

7. 조립 결과에서 `audio_comparison.status`를 확인하고, 최종 MP4에서 첫 대사와 자막의 시작, 장면 전환과 마지막 발화의 동기를 대조합니다. WAV 길이가 바뀌면 시간표도 다시 계산합니다.

여러 판을 만드는 경우 공통 대본과 화면 문구를 한 원본에서 읽고, 판마다 달라지는 문장과 장면만 각 제작 입력에 둡니다. 승인된 반영 범위 안의 판만 다시 렌더하고 검증합니다. 새 파일을 검증한 뒤 기존 전달 경로와 플레이어의 재생·다운로드 파일을 함께 갱신합니다. 같은 라이브러리 ID를 다시 등록할 때는 이미 승인한 범위에서 등록하고 저장된 제목과 프로젝트를 재사용합니다. [피드백 플레이어](studio.md) · [등록과 전달](../../../tk-artifacts/references/library.md#등록-및-전달)

단어를 말하는 순간 화면을 바꿔야 하는 경우에는 해당 단어의 시각도 확인합니다. 한국어 지원을 추가하는 패치를 별도로 승인받았다면 고정 버전의 제작용 사본에 적용하고, 실제 한국어 발화와 자막이 화면 동작에 맞는지 짧은 장면으로 검증한 뒤 본편에 사용합니다.

## 프로젝트 한글 글꼴

시스템에 설치된 글꼴을 Explainroo 장면에 쓰려면 사용이 허용된 파일을 프로젝트 `assets/fonts/`에 복사합니다. `video.json`의 `fonts`에 프로젝트 기준 상대 경로를 넣습니다. 기본 글꼴은 [tk-explain의 Pretendard Regular WOFF2](../../../tk-explain/references/html/assets/pretendard-regular.woff2)를 사용합니다. 이 파일을 프로젝트의 `assets/fonts/pretendard-regular.woff2`로 복사하고 다음 값을 기존 설정에 합칩니다. 사용이 허용된 굵은 글꼴 파일을 이미 확보한 경우에는 해당 파일과 굵기를 추가로 등록합니다. 따로 확보한 글꼴이 없으면 Regular로 진행합니다.

```json
{
  "theme": "korean-look.json",
  "fonts": [{"family": "Pretendard", "src": "assets/fonts/pretendard-regular.woff2", "weight": 400}]
}
```

아래 `korean-look.json`은 등록한 글꼴을 본문과 제목 역할에 지정합니다.

```json
{
  "extends": "clean",
  "fonts": {
    "body": {"family": "Pretendard", "weight": 400},
    "display": {"family": "Pretendard", "weight": 400}
  }
}
```

한글 문구가 있는 장면을 `still`로 렌더해 글리프와 줄바꿈을 확인합니다. 원본 프로젝트나 웹폰트를 외부에 공유하기 전에 글꼴 배포 조건을 확인합니다. [Explainroo 설정](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/settings.md#custom-looks) · [한글 글꼴 배포](../video/references/korean-fonts.md#영상과-글꼴-파일의-배포)

## 최종 출력

`video.json`에서 `"watermark": false`를 기본으로 설정합니다. 도구 워터마크는 요청받았을 때만 켜며, 필요한 합성 음성 고지는 별도로 유지합니다. 전달 전에 MP4 크기를 확인합니다. 분당 약 10MB를 넘거나 전달 채널의 한도가 더 낮으면 [설명 영상의 용량 선택](../video/references/assembly.md#설명-영상의-용량-선택)을 참고해 공유용 사본을 준비하고 원본을 보존합니다.

최종 렌더에서 [프레임별 밝기 검사와 장면 접촉 시트](../video/workflow.md#visual-scan)를 실행합니다. 밝기가 급변했다가 돌아온 후보는 전후 프레임을 열어 의도한 컷과 대조합니다. 번쩍임이 확인되면 원인을 고친 뒤 수정 구간을 다시 검사합니다.

먼저 `ffprobe`로 렌더 MP4의 평균 프레임 속도(`avg_frame_rate`)와 명목 프레임 속도(`r_frame_rate`)를 읽습니다. 두 값이 모두 목표인 30fps라면 원본을 그대로 조립 사전 점검에 사용합니다. 두 값이 다르거나 목표 30fps와 다르면 새 사본을 30fps 고정 프레임 속도(CFR)로 만들고 다시 확인합니다. 다른 프레임 속도를 명시적으로 정한 작업은 그 값을 씁니다.

```sh
ffprobe -v error -select_streams v:0 -show_entries stream=avg_frame_rate,r_frame_rate -of json render.mp4
ffmpeg -n -i render.mp4 -map 0:v:0 -map '0:a:0?' -vf fps=30 -c:v libx264 -pix_fmt yuv420p -c:a copy render-cfr.mp4
ffprobe -v error -select_streams v:0 -show_entries stream=avg_frame_rate,r_frame_rate -of json render-cfr.mp4
```

위 예시는 원래 음원을 보존합니다. 한국어 음성의 최종 오디오 경로는 위 제작 순서의 음원 구성에 맞춰 선택합니다. 조립 전 `build_movie.py --check-only`로 영상 길이와 타이밍을 다시 확인합니다.

선택한 장면·원고·편집 원본을 보존합니다. 렌더 MP4를 [연속 영상 조립](../video/references/assembly.md#continuous-rendered-video)으로 검사합니다. 영상에 자막이 이미 입혀졌다면 필수 합성 음성 고지만 추가합니다. 자막을 별도로 만들 때는 자막 없는 MP4, 피드백 HTML과 libass로 자막을 입힌 MP4를 준비합니다. 기본 `overlay-rounded` 자막은 플레이어에 `--captions <hard.srt> --caption-style <hard-receipt.json>`를 전달해 입힌 자막과 같은 스타일 명세로 표시합니다. `band`나 `overlay`를 선택했거나 브라우저 자막 트랙이 필요하면 `--native-captions`를 사용합니다. 시청에 사용할 실제 최종 MP4의 음성을 기준 WAV와 대조하고, 사용한 엔진·화자·타이밍과 검사 결과를 기록합니다. [피드백 플레이어](studio.md) · [채택 결정과 근거](https://github.com/MTGVim/tiger-kit/blob/main/docs/adr/0029-motion-backend-explainroo.md)

자막과 음성을 조립한 **실제 전달 MP4**에 `verify <최종.mp4> --view-width <시청-폭-px> --json`을 실행합니다. 검은 화면·정지·무음·음량·글자 크기 결과를 확인합니다. 종료 코드가 성공이어도 경고와 알림(`hint`)을 실제 영상과 대조하고, 퀴즈처럼 의도한 쉼은 검사 근거에 남깁니다. `v0.6.2`는 파일 검사의 `--language ko`도 거부합니다. 한국어 MP4에는 `--script` 없이 영상·음향 검사만 적용하고, 실제 발음은 [청취 확인](../video/references/narration.md#speech-rate-check)으로 검증합니다. [공식 파일 검사](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/commands.md)

제품 화면 녹화가 필요하면 `record`와 `s.recording()`을 검토하고 [실제 화면 캡처 절차](../video/workflow.md#plan-and-collect)를 적용합니다. 플랫폼별 결과가 필요하면 해당 크기와 `package` 지원을 확인합니다. 한국어처럼 별도 조립하는 경우에는 검증한 최종 MP4로 패키지를 구성하고, 그 영상에 맞는 자막·표지를 확인합니다. 외부 발행은 해당 승인을 따릅니다. [공식 녹화·패키징 명령](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/commands.md)

## 트러블슈팅

Explainroo 0.6.2 기준입니다. 한국어 프로젝트 설정을 거부하면 [녹음 입력과 한국어](#녹음-입력과-한국어)의 별도 조립 경로를 사용합니다. 도구 워터마크가 남으면 프로젝트 설정을 확인하고 필요하면 렌더 명령에 `--no-watermark`를 명시합니다. 2026-12-11에 설치본의 렌더 도움말에서 플래그를 확인했습니다. [공식 명령](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/commands.md)

3D 프로젝트의 코드 검사가 이전보다 오래 걸리면 먼저 같은 프로젝트의 최근 검사 시간과 진행 출력을 확인합니다. 2026-12-11 제작 회고에는 약 4분이 걸린 검사가 있었습니다. 해당 장면을 먼저 확인할 때는 [장면 작성과 미리보기](#scene-authoring-and-preview)의 구간 렌더를 사용합니다. `check --step`은 검사 표본 간격을 바꾸므로 중간 점검에 적용할 때는 표본 범위를 기록합니다. 최종 검사는 합의한 검증 기준을 적용합니다.
