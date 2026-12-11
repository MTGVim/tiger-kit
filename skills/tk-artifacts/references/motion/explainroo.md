# Explainroo 설명 모션

설명 모션의 첫 후보는 공식 Explainroo `v0.6.2`입니다. 설치본의 실제 진입점과 버전을 확인한 뒤 `check`, `still` 또는 `sheet`, `render`, `verify`를 해당 버전의 제작 지침에 따라 사용합니다. 이 버전의 고정 commit은 `6b618b5117dd4a2c7df13900907da2726bec4c1b`입니다. 필요한 런타임과 설치 승인은 [외부 제작 도구](../external-production.md)를 따릅니다. [공식 스킬](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/skills/explainroo/SKILL.md)

<a id="built-in-guides"></a>
## 기본 형식과 장면 가이드

기획에서는 확인한 설치본의 `formats`로 후보를 찾고 `formats <이름>`으로 해당 가이드를 읽습니다. 현재 영상에 맞는 구성과 장면 기법을 골라 기획안에 적용합니다. 예를 들어 `vertical-short`의 첫 1초에 영상의 질문을 어떤 화면으로 드러낼지, `narrated-explainer`에서 어떤 사례를 어떤 순서로 보여 줄지 제안합니다. 템플릿을 고르기 전이나 맞는 템플릿이 없을 때도 `docs pictures`의 장면 배치와 카메라 가이드를 활용합니다. 구체적인 동작과 전환은 필요에 따라 `docs scene-api`에서 확인합니다. [공식 형식](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/formats.md) · [공식 장면 가이드](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/pictures.md)

Explainroo 스킬을 호출할 때는 채택한 형식과 적용할 장면 기법을 합의한 기획안과 함께 전달합니다. 플롯, 화면 방향, 길이·비율, 내레이션·화자와 자막에는 사용자 요청과 합의를 템플릿 및 Explainroo 스킬 기본값보다 우선 적용합니다. 세부 타이밍과 배치 등 맡긴 판단은 그 기획안 안에서 구체화합니다. 구현 제한으로 합의한 내용이 달라져야 한다면 [영상 기획 합의](workflow.md#video-planning-frontier)에서 영향받는 결정만 다시 확인합니다.

제작을 승인받으면 `explainroo init <프로젝트-경로>`로 초기화합니다. 템플릿을 채택했다면 `--format <이름>`을 붙이고, 생성된 `format.md`와 예제의 장면 도우미를 활용합니다. 같은 기획안을 `script.md`, `scenes.js`, `video.json`에 옮겨 대사와 화면을 현재 영상에 맞게 작성합니다. `script.md`와 `scenes.js`의 장면 ID를 맞춥니다. 장면 ID를 바꾸면 `video.json`의 `cover`처럼 해당 ID를 참조하는 설정도 갱신합니다. `still`이나 `sheet`에서 핵심 장면의 화면을 합의한 연출과 대조합니다.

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
4. 렌더의 음악과 효과음을 살리는 경우에는 한국어 낭독과 섞어 최종 WAV 하나를 만듭니다. 낭독 구간의 음악 볼륨을 낮춰 대사가 묻히지 않게 합니다(덕킹). 배경음이 없는 경우에는 시간표에 맞춘 낭독 WAV를 사용합니다.
5. 렌더 사본에서 오디오 트랙을 제거한 뒤 `build_movie.py --audio <최종-WAV>`로 조립합니다. manifest의 `tts_receipts`에 생성 기록을 넣고 시간표에 맞춘 자막을 전달합니다. 음악이 마지막 발화 뒤에도 이어지면 타임라인과 같은 시점에서 시작해 마지막 발화에서 끝나는 낭독 전용 WAV를 `speech_reference_path`로 지정합니다. 조립기는 이 WAV를 자막 범위 검사에 사용하고, `narration_reference_path`를 지정하는 경우에는 최종 믹스 검증에 사용합니다. 최종 MP4에서 첫 대사와 자막의 시작, 장면 전환과 마지막 발화의 동기를 확인합니다. WAV 길이가 바뀌면 시간표도 다시 계산합니다. [연속 영상 조립](../video/references/assembly.md#continuous-rendered-video)

단어를 말하는 순간 화면을 바꿔야 하는 경우에는 해당 단어의 시각도 확인합니다. 한국어 지원을 추가하는 패치를 별도로 승인받았다면 고정 버전의 제작용 사본에 적용하고, 실제 한국어 발화와 자막이 화면 동작에 맞는지 짧은 장면으로 검증한 뒤 본편에 사용합니다.

## 프로젝트 한글 글꼴

시스템에 설치된 글꼴을 Explainroo 장면에 쓰려면 사용이 허용된 파일을 프로젝트 `assets/fonts/`에 복사합니다. `video.json`의 `fonts`에 프로젝트 기준 상대 경로를 넣습니다. 예를 들어 TigerKit의 Pretendard WOFF2를 `assets/fonts/pretendard-regular.woff2`에 복사했다면 다음 값을 기존 설정에 합칩니다.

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

먼저 `ffprobe`로 렌더 MP4의 평균 프레임 속도(`avg_frame_rate`)와 명목 프레임 속도(`r_frame_rate`)를 읽습니다. 두 값이 모두 목표인 30fps라면 원본을 그대로 조립 사전 점검에 사용합니다. 두 값이 다르거나 목표 30fps와 다르면 새 사본을 30fps 고정 프레임 속도(CFR)로 만들고 다시 확인합니다. 다른 프레임 속도를 명시적으로 정한 작업은 그 값을 씁니다.

```sh
ffprobe -v error -select_streams v:0 -show_entries stream=avg_frame_rate,r_frame_rate -of json render.mp4
ffmpeg -n -i render.mp4 -map 0:v:0 -map '0:a:0?' -vf fps=30 -c:v libx264 -pix_fmt yuv420p -c:a copy render-cfr.mp4
ffprobe -v error -select_streams v:0 -show_entries stream=avg_frame_rate,r_frame_rate -of json render-cfr.mp4
```

위 예시는 원래 음원을 보존합니다. 한국어 낭독을 별도 WAV로 조립할 때는 위 제작 순서에 따라 조립 입력 사본의 오디오 트랙을 제거합니다. 조립 전 `build_movie.py --check-only`로 영상 길이와 타이밍을 다시 확인합니다.

선택한 장면·원고·편집 원본을 보존합니다. 렌더 MP4를 [연속 영상 조립](../video/references/assembly.md#continuous-rendered-video)으로 검사합니다. 영상에 자막이 이미 입혀졌다면 필수 합성 음성 고지만 추가합니다. 자막을 별도로 만들 때는 자막 없는 MP4, 피드백 HTML과 libass로 자막을 입힌 MP4를 준비합니다. 기본 `overlay-rounded` 자막은 플레이어에 `--captions <hard.srt> --caption-style <hard-receipt.json>`를 전달해 입힌 자막과 같은 스타일 명세로 표시합니다. `band`나 `overlay`를 선택했거나 브라우저 자막 트랙이 필요하면 `--native-captions`를 사용합니다. 시청에 사용할 실제 최종 MP4의 음성을 기준 WAV와 대조하고, 사용한 엔진·화자·타이밍과 검사 결과를 기록합니다. [피드백 플레이어](studio.md) · [채택 결정과 근거](https://github.com/MTGVim/tiger-kit/blob/main/docs/adr/0029-motion-backend-explainroo.md)
