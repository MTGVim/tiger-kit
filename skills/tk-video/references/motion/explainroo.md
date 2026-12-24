# ExplainRoo로 2D와 3D 영상 만들기

기존 ExplainRoo 프로젝트를 수정하거나, 사용자가 ExplainRoo를 지정하거나, [기본값을 되돌린](../backend-selection.md#rollback) 경우에 따릅니다. 새 영상의 기본 도구는 [Cinetic Studio](cinetic.md)입니다. [콘티와 제작 범위](workflow.md#video-planning-frontier)에 맞춰 진행합니다. 도구 설치와 음원 준비에는 [제작 전 점검](../external-production.md)의 결과를 재사용합니다. 새 프로젝트는 npm 최신판과 같은 버전의 로컬 CLI를 사용합니다. 새 패키지가 필요하면 설치 승인 후 `npx --yes --package=explainroo@latest -c 'command -v explainroo && explainroo version'`으로 경로와 버전을 확인합니다. 아래 명령의 `explainroo` 자리에 확인한 실행 파일의 절대 경로를 넣습니다. 프로젝트에 실행 버전과 경로를 기록하고 수정과 최종 렌더에도 같은 CLI를 사용합니다. 버전이 바뀌면 해당 버전의 `docs`와 대표 장면으로 입력 형식, 언어 지원과 렌더 옵션을 확인합니다. 새 프로젝트는 아래 [시간표](#음성과-장면의-시간표)를 정한 뒤 프로젝트 도우미로 만듭니다. ExplainRoo의 내장 음성을 쓰는 영상만 `explainroo init film --size 16:9 --title "제목"`으로 시작합니다. 비율과 제목은 콘티에 맞춥니다.

<a id="explainroo-environment"></a>
## 실행 환경

Node.js 20.11 이상, Chrome 또는 Chromium, FFmpeg와 FFprobe를 확인합니다.

새 프로젝트는 `npm view explainroo dist-tags.latest`로 최신 배포 버전을 확인합니다. 같은 버전의 로컬 CLI가 있으면 재사용합니다. 새 패키지가 필요하면 승인 후 이 문서 첫 문단의 최신판 실행 명령을 사용합니다. 기존 프로젝트는 제작 기록과 호환되는 버전을 우선합니다. 최신판 조회가 실패하면 확인한 로컬 버전과 조회 실패를 알립니다. 선택한 CLI에서 `version`과 `doctor --json`을 실행합니다. `doctor`의 종료 코드와 항목별 상태를 함께 확인합니다. 외부 WAV 조립에서는 내장 음성 런타임·모델, espeak-ng와 misaki의 누락을 화면 렌더에 필요한 Node.js·Chrome·FFmpeg 오류와 구분합니다. 이 경로에서는 `doctor --fetch`와 내장 음성 생성을 생략합니다.

<a id="gpu-render"></a>
ExplainRoo는 GPU를 쓸 수 있으면 반드시 GPU로 렌더합니다. 0.6.2의 기본 헤드리스 브라우저는 macOS에서 WebGL을 CPU(SwiftShader)로 그립니다. macOS에서는 첫 실행 전에 `export EXPLAINROO_CHROME=<tk-video>/references/video/scripts/gpu_chrome.sh`로 [GPU 래퍼](../video/scripts/gpu_chrome.sh)의 절대 경로를 지정하고 `still`, `sheet`, 구간 렌더와 최종 렌더에 계속 사용합니다. 래퍼는 CPU 렌더용 인자를 빼고 설치된 Google Chrome이나 Chromium을 Metal로 실행합니다. 실행 권한이 없다는 오류가 나면 래퍼에 `chmod +x`를 적용합니다. 이미 다른 브라우저로 렌더한 프로젝트를 이어받으면 대표 장면의 글꼴과 색을 다시 비교합니다.

3D 장면이 있으면 대표 장면에서 `WEBGL_debug_renderer_info`의 `UNMASKED_RENDERER_WEBGL` 값을 확인하고, 1초 이내 구간을 렌더한 시간으로 전체 소요 시간을 추정합니다. 이름에 `SwiftShader`나 `llvmpipe`가 있으면 CPU로 그리는 상태입니다. GPU가 있는 환경이면 GPU로 바꾼 뒤 전체 렌더를 시작합니다. GPU를 쓸 수 없으면 이유와 늘어난 예상 시간을 먼저 알립니다. 래퍼는 macOS에서만 확인했고 Linux 설정은 미검증입니다.

3D 장면이 있으면 렌더 브라우저의 WebGL 2 지원과 로컬 Three.js, 필요한 애드온과 물리 라이브러리의 사용 가능 여부를 확인합니다. 새 ExplainRoo 3D 프로젝트는 `npm view three dist-tags.latest`로 최신판을 확인합니다. 물리 계산에 cannon-es를 쓸 때만 `npm view cannon-es dist-tags.latest`도 실행합니다. 같은 버전이 있으면 재사용하고, 설치가 필요하면 승인 후 프로젝트 안에서 `three@latest`와 필요한 경우에만 `cannon-es@latest`를 준비합니다. 조회에 실패하면 로컬 버전과 확인하지 못한 항목을 알립니다. 제작 중이거나 기존 영상을 수정할 때는 [프로젝트에 기록한 버전](#장면과-3d-구현)을 유지합니다. 버전 기록이 없는 기존 프로젝트는 `vendor/`의 본체와 애드온, 기존 물리 라이브러리와 잠금 파일을 그대로 사용합니다.

## 음성과 장면의 시간표

1. 내레이션이 있으면 승인된 녹음을 사용하거나 [tk-audio](../../../tk-audio/SKILL.md)로 먼저 문장별 WAV를 합성합니다. 엔진과 화자, 합성 기록을 보존하고 발음과 쉼을 확인합니다. [표시용 자막과 낭독 원고](../video/references/narration.md#caption-and-speech-text)를 문장 번호로 연결합니다. 내레이션이 없으면 콘티에서 정한 동작과 읽는 시간으로 장면 길이를 정합니다.
2. 장면별 WAV를 `timeline.json`에 적고 배치 도우미를 실행합니다. 도우미가 문장 시작, 장면 경계와 전체 길이를 계산합니다. `fps`는 `video.json`의 값(기본 30)과 같게, `path`는 `timeline.json` 위치 기준으로 적습니다.

   ```json
   {"fps":30,"scenes":[{"id":"intro","clips":[{"path":"intro-1.wav"},{"path":"intro-2.wav","gap_s":0.6}]},{"id":"outro","min_s":2.5}]}
   ```

   ```bash
   python3 <tk-video>/references/video/scripts/place_narration.py --timeline timeline.json --out narration.wav --speech-reference
   ```

   소리가 나는 구간을 기준으로 장면 앞 `lead_s` 0.3초, 문장 앞 간격 `gap_s` 0.3초, 장면 끝 `tail_s` 0.5초를 둡니다. 맨 위에 적으면 기본값이, 장면의 `lead_s`·`tail_s`나 문장의 `gap_s`에 적으면 그곳만 바뀝니다. 장면 길이는 최소 1초이며 `min_s`로 늘리고, 출력 프레임 단위로 올림합니다. 자막 시각은 같은 파일로 [구절 시각 계산](../video/references/assembly.md#caption-times)을 실행해 얻습니다. 단어에 맞춰 움직이는 장면은 그 단어가 실제로 들리는 시각을 확인합니다. 대사를 고치면 WAV만 바꾸고 새 출력 이름으로 다시 실행합니다.
3. 한국어는 외부 WAV로 조립합니다. 0.6.2는 `recording`에서도 `language: "ko"`를 거부합니다. 같은 `timeline.json`으로 화면 전용 프로젝트를 만듭니다. 내레이션이 없으면 장면마다 `id`와 `min_s`만 적습니다.

   ```bash
   python3 <tk-video>/references/video/scripts/make_film_project.py film --backend explainroo --timeline timeline.json --size 16:9 --title "제목" --explainroo <확인한 CLI 경로>
   ```

   도우미가 `explainroo init`을 실행한 뒤 `video.json`, 한글 테마 `korean-look.json`, 장면 길이를 적은 `script.md`, 장면별 시각을 담은 `timing.js`를 만듭니다. 자막·음악·효과음·워터마크는 끄고 카메라와 장면 전환 효과도 넣지 않습니다. 콘티와 다른 값만 고치고, 장면 길이를 바꾸는 `targetSeconds`는 생략합니다. `language: "en"`은 빈 발화 장면을 처리하는 설정이며 한글 문구는 그대로 그립니다. 발화란은 비워 두고 내장 `voice` 단계는 건너뜁니다. 대사나 장면 길이를 고치면 같은 명령을 다시 실행합니다. 이때는 `script.md`의 장면 길이와 `timing.js`만 바뀝니다. 도우미 없이 만든 기존 프로젝트는 임시 폴더에 도우미로 새 프로젝트를 만들어 `video.json`의 설정을 옮기고, `script.md`의 `## intro {min=4.5}`에 출력의 `duration_s`를 직접 적습니다. `pace: 1`과 `end: 0`이 빠지면 화면 길이가 시간표와 달라집니다.
4. `scenes.js`를 새로 쓰고 `export default { intro(s) { … } }`처럼 같은 ID의 함수를 내보냅니다. `import { scenes } from './timing.js'`로 시각을 가져옵니다. `scenes.intro.at_s`는 문장마다 소리가 시작되는 시각이고 장면 시작을 0으로 센 초이므로 `at`에 그대로 넣습니다. 시각표에 맞춰 화면 문구를 배치하고 [자막 선택 기준](../media-preferences.md#caption-choice)을 적용합니다.

ExplainRoo의 `captions: "auto"`는 세로·정사각형 영상에서 내레이션의 단어별 시각을 바탕으로 하단 자막을 만듭니다. 말풍선과 장면 문구는 `scenes.js`에서 직접 배치합니다. 위처럼 발화란을 비운 한국어 영상은 외부 WAV를 붙여도 ExplainRoo가 자막을 만들지 않습니다.

장면 글로 발화를 모두 전달하거나 최종 조립에서 자막을 넣을 때는 ExplainRoo의 자동 자막을 끕니다. `video.json`의 `captions: false`를 크기별 설정이 덮어쓸 수 있으므로 실제 출력 크기의 설정(예: `sizes.shorts.captions`)과 렌더 결과를 확인합니다. [합성 음성 고지](../video/references/assembly.md#tts-disclosure-gate)는 최종 조립에서 한 번만 넣습니다.

## 장면과 3D 구현

2D는 장면의 안전 영역인 `s.safe` 안에 글자와 도형을 배치합니다. `s.draw`로 직접 그린 내용은 검사기가 내부 글자까지 확인할 수 없으므로 실제 크기에서 읽어 봅니다.

- 새 3D 프로젝트는 [최신판 점검](#explainroo-environment)을 마친 뒤 실제로 사용한 Three.js와 물리 라이브러리의 버전을 제작 기록에 남깁니다. 수정과 재렌더에는 이 버전을 재사용합니다.
- Three.js 본체와 애드온은 같은 npm 패키지에서 가져와 프로젝트 `vendor/`에 둡니다. 예를 들어 Three.js의 `three.module.js`와 필요한 `RoundedBoxGeometry`, `Reflector`를 사용합니다. 불러오는 하위 모듈도 상대 경로 구조대로 보존합니다. 애드온의 `three` 참조가 같은 로컬 모듈로 해석되도록 상대 경로나 로컬 번들을 사용합니다. 전체 렌더 전에 외부 네트워크 없이 대표 장면에서 모듈 로딩과 WebGL 2, 사용한 애드온과 물리 동작을 확인합니다. 호환성 문제가 생기면 오류와 영향을 알리고 버전을 바꿀 때는 같은 장면을 다시 검사합니다.
- 모델과 카메라, 조명과 재질을 구성하고 화면 밖 캔버스에 그립니다. `s.draw` 안에서 장면 시각 `s.t` 또는 전체 시각 `s.T`로 자세와 카메라를 정한 뒤 `renderer.render(scene, camera)` 직후 `ctx.drawImage(renderer.domElement, …)`로 합성합니다. 렌더러와 모델은 재사용하되 직전 프레임의 자세나 실시간 타이머에 의존하지 않습니다.
- 충돌이나 낙하는 필요할 때만 cannon-es 등으로 고정 시간 간격마다 미리 계산합니다. 위치와 회전을 로컬 JS 모듈로 내보내고 두 표본 사이를 보간합니다. 0.6.2의 프로젝트 서버는 JSON 파일 요청을 거부합니다. 같은 시각을 순서대로 재생할 때와 되감아 볼 때 비교하고, 접촉 직전과 직후의 깊이·가림·반사를 확인합니다. WebGL이 실패하면 실제 렌더 브라우저의 오류를 확인하고, 합의한 3D 표현을 바꿔야 할 때는 그 변경을 먼저 확인합니다.

## 수정과 렌더

모든 명령에 [GPU 렌더 설정](#gpu-render)을 적용합니다. 수정한 장면은 `explainroo still film intro@2.4`처럼 장면 ID와 장면 안의 시각을 지정해 확인합니다. 전체 흐름은 `explainroo sheet film`으로 확인합니다. 여러 `still` 결과나 렌더한 영상의 여러 시각은 [프레임 시트 도우미](../video/workflow.md#visual-scan)로 한 장에 모읍니다. 동작이 바뀌면 전환을 포함한 해당 구간만 먼저 렌더합니다. 아래 초 단위 범위는 실제 장면에 맞춥니다. 검토본과 전체본은 별도 경로에 쓰고, 기존 통과본이 있으면 새 파일명을 사용합니다.

```sh
explainroo render film --from 1 --to 4 --quality fast --scale 0.5 --out preview.mp4
explainroo render film --quality final --out render.mp4
```

전체 렌더 전에 `explainroo check film`으로 배치와 시간을 검사하고 경고 원인을 확인합니다. 음량이나 자막만 바뀌고 장면 시각이 같으면 기존 화면 렌더를 재사용합니다. 최종 MP4의 프레임률과 길이를 확인합니다. 가변 프레임률이면 [연속 영상 조립](../video/references/assembly.md#continuous-rendered-video) 전에 콘티의 고정 프레임률로 변환하고 경계 시각을 대조합니다.

## 최종 음원과 자막

- [배치 도우미](../video/scripts/place_narration.py)가 만든 `narration.wav`를 외부 음원으로 씁니다. 이미 정한 화면 시각에 맞출 때는 `scenes` 대신 `{"duration_s":4.5,"clips":[{"path":"intro.wav","start_s":0.2}]}`처럼 영상 시작 기준 초를 적습니다. 이때 각 클립의 끝이 전체 길이 안에 들어가야 합니다.
- 화면 렌더에 무음 트랙이나 기본 효과음이 있으면 외부 음원을 붙이기 전에 `ffmpeg -n -i render.mp4 -map 0:v:0 -c:v copy -an picture.mp4`로 화면 사본을 만듭니다. 낭독만 있을 때는 `mode: animation`과 이 사본의 `video_path`를 지정하고 `python3 <tk-video>/references/video/scripts/build_movie.py --manifest narration.json --audio narration.wav --output final.mp4`로 조립합니다.
- 배경음이나 효과음도 있으면 [믹스 도우미](../../../tk-audio/references/mix.md#mix)로 승인한 음원을 시간표대로 섞고 말하는 동안 배경음을 낮춥니다. 전체 길이에 맞춘 스테레오 믹스를 화면 사본에 한 번만 넣고 `audio_role: mixed`, `narration_reference_path`에 기준 믹스 WAV를 지정합니다. 내장 오디오를 쓸 때는 `--audio`를 생략합니다.
- 내레이션이 있으면 `narration_requested: true`, 합성 음성이 있으면 `tts_receipts`와 [합성 고지](../video/references/assembly.md#tts-disclosure-gate)를 적용합니다. 마지막 발화 뒤 여백이 있으면 배치 도우미가 `--speech-reference`로 함께 만든 `narration-speech.wav`를 `speech_reference_path`에 넣습니다. 이 파일은 마지막 발화 끝에서 잘려 있습니다. 자막을 넣을 때는 마지막 자막도 그 시각에 한 프레임 이내로 맞춥니다.
- 같은 입력으로 `--check-only --compact`를 먼저 실행합니다. [전달 묶음](../video/references/assembly.md#narrated-output-bundle)의 실제 MP4에서 `audio_comparison` 결과, 첫·중간·마지막 발화와 화면·자막의 동기, 합성 고지와 한글 표시를 확인합니다. [피드백 플레이어](studio.md)에는 검증한 조립본을 연결합니다.

## 프로젝트 한글 글꼴

프로젝트 도우미가 [Pretendard Regular](../video/assets/pretendard-regular.woff2)를 `assets/fonts/`에 복사하고 `video.json`의 `fonts`와 `korean-look.json`의 본문·제목에 등록합니다. 사용이 허용된 다른 글꼴이나 굵은 글꼴을 이미 확보했으면 같은 폴더에 복사하고 두 파일에 이름과 굵기를 더합니다. 도우미 없이 만든 프로젝트에 한글을 넣을 때는 임시 폴더에 도우미로 만든 프로젝트에서 글꼴 파일, `korean-look.json`, `video.json`의 `theme`과 `fonts`를 옮깁니다.

한글 문구가 있는 장면을 `still`로 렌더해 글리프와 줄바꿈을 확인합니다. 원본 프로젝트나 웹폰트를 외부에 공유하기 전에 글꼴 배포 조건을 확인합니다. [Explainroo 설정](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/settings.md#custom-looks) · [한글 글꼴 배포](../video/references/korean-fonts.md#영상과-글꼴-파일의-배포)
