# Cinetic Studio로 영상 만들기

새 영상의 기본 제작 경로입니다. [콘티와 제작 범위](workflow.md#video-planning-frontier)에 맞춰 진행하고, 도구와 음원 준비에는 [제작 전 점검](../external-production.md)의 결과를 재사용합니다.

처음에는 [기본 커밋 `3f7836b6`](https://github.com/Leonxlnx/cinetic/tree/3f7836b6b7b49f09c4b9768d8930b1ca8004164b/skills/cinetic-studio)의 `cinetic-studio` 폴더만 씁니다. 프로젝트 도우미가 이 폴더를 영상 프로젝트의 `vendor/`에 복사하고 전체 파일의 지문을 확인합니다. 저장소를 플러그인으로 설치하면 Remotion을 쓰는 Cinetic 2까지 들어오므로 영상 프로젝트마다 이 폴더만 복사합니다.

`tk-update`는 기존 사용자에게 [갱신 도우미](../video/scripts/update_cinetic.py)를 실행합니다. 사용자별 설정이 아직 없으면 기본 Python 패키지 네 가지를 uv로 오프라인에서 불러올 수 있는 환경을 기존 사용 환경으로 판단합니다. GitHub 최신 커밋과 Python 3.12에서 함께 설치 가능한 최신 PyPI 휠을 임시 환경에 준비합니다. macOS의 sandbox-exec 또는 Linux의 bubblewrap으로 네트워크를 차단하고 스틸 한 장을 렌더합니다. 검증을 통과하면 커밋, 지문과 패키지 버전을 `~/.local/share/tigerkit/cinetic/current.json`에 함께 교체합니다. 격리 도구가 없거나 검사에 실패하면 기존 버전을 유지합니다.

## 파일 위치

- 작업 파일은 [상태 루트](../../../tk-ask-repo/references/output-paths.md)의 `tmp/tk-video/<run-id>/`에 만듭니다. 음성 후보, 스틸, 구간 렌더와 `work/`의 렌더 조각이 여기에 남습니다.
- 전달본은 [산출물 묶음](../../../tk-artifacts/references/artifact-paths.md) `.tigerkit/artifacts/<slug>/`에, 다시 만들 때 필요한 파일은 그 안의 `workspace/`에 둡니다. 프로젝트 폴더에서는 `work/`, `stills/`, `__pycache__/`를 빼고 복사하며 `timeline.json`, 음원과 합성 기록, 조립 manifest를 함께 넣습니다. manifest의 절대 경로는 복사한 위치로 고칩니다.
- 전달하기 전에 `workspace/`의 프로젝트에서 구간 하나를 다시 렌더해 복사본만으로 재현되는지 확인합니다. Git 저장소에서 작업했으면 `git status --short`에 영상 작업 파일이 나오지 않는지도 확인합니다. 확인하면서 복사본에 생긴 렌더, `work/`와 `__pycache__/`는 지웁니다.

## 음성과 장면의 시간표

원고나 구성을 바꾸면 이전 원고와 `timeline.json`을 먼저 보존하고 콘티를 고칩니다. 전체 원고에 [합성 전 원고 점검](../video/references/narration.md#pre-synthesis-copy-check)을 다시 적용해 결과를 기록한 뒤 바뀐 문장만 합성합니다.

1. 내레이션이 있으면 승인된 녹음을 쓰거나 [tk-audio](../../../tk-audio/SKILL.md)로 문장별 WAV를 먼저 합성합니다. 엔진과 화자, 합성 기록을 보존하고 발음과 쉼을 확인합니다. [표시용 자막과 낭독 원고](../video/references/narration.md#caption-and-speech-text)를 문장 번호로 연결합니다. 음악과 효과음도 tk-audio에서 만들거나 사용자가 제공한 파일을 씁니다. Cinetic 문서의 음원 검색(`sound.py suggest`)과 외부 음원 내려받기는 사용자가 요청한 경우에만 씁니다.
   화자가 여럿이면 [화자 배정](../../../tk-audio/references/tts/workflow.md#cast)에 따라 화자마다 따로 합성합니다. 모든 문장을 [음량 후처리](../../../tk-audio/references/tts/references/postprocessing.md)로 한꺼번에 맞춘 다음 말하는 순서대로 시간표에 넣습니다. 엔진이 달라도 배치 도우미가 샘플레이트를 맞춥니다.
2. 장면별 WAV를 `timeline.json`에 적고 배치 도우미를 실행합니다. `path`는 `timeline.json` 위치 기준입니다. `fps`는 따로 정하지 않았으면 60을 씁니다. 장면 `id`는 함수 이름이 되므로 영문자, 숫자와 `_`만 쓰고 숫자로 시작하지 않습니다.

   ```json
   {"fps":60,"scenes":[{"id":"intro","clips":[{"path":"intro-1.wav"},{"path":"intro-2.wav","gap_s":0.6}]},{"id":"outro","min_s":2.5}]}
   ```

   ```bash
   python3 <tk-video>/references/video/scripts/place_narration.py --timeline timeline.json --out narration.wav --speech-reference
   ```

   소리가 나는 구간을 기준으로 장면 앞 `lead_s` 0.3초, 문장 앞 간격 `gap_s` 0.3초, 장면 끝 `tail_s` 0.5초를 둡니다. 맨 위에 적으면 기본값이, 장면의 `lead_s`·`tail_s`나 문장의 `gap_s`에 적으면 그곳만 바뀝니다. 장면 길이는 최소 1초이며 `min_s`로 늘리고, 출력 프레임 단위로 올림합니다. 자막 시각은 같은 파일로 [구절 시각 계산](../video/references/assembly.md#caption-times)을 실행해 얻습니다. 내레이션이 없으면 장면마다 `id`와 `min_s`만 적고 배치 도우미 없이 3번으로 넘어갑니다.
3. 같은 `timeline.json`으로 프로젝트를 만듭니다.

   ```bash
   python3 <tk-video>/references/video/scripts/make_film_project.py film --timeline timeline.json --size 16:9 --title "제목"
   ```

   `vendor/cinetic-studio/`, 한글 글꼴, 실행 파일 `film.py`, 시각표 `timing.py`, 장면마다 빈 함수가 있는 `scenes.py`가 생깁니다. 크기는 `16:9`, `9:16`(`shorts`), `1:1`을 지원합니다. 새 프로젝트는 GitHub에서 이 컴퓨터가 마지막으로 검증한 커밋을 내려받습니다. 이미 만든 프로젝트가 있으면 `--cinetic <그 프로젝트>/vendor/cinetic-studio`로 내려받기를 생략합니다. 재사용 사본은 그 프로젝트의 `vendor/cinetic.json`에 적힌 커밋과 지문으로 검사하고, 활성 버전이 달라도 그 사본을 유지합니다. 기록과 지문이 다르면 그 사본은 버립니다. 에이전트는 `--cinetic`을 빼고 같은 명령을 다시 실행해, 지금 검증된 Cinetic으로 새 프로젝트를 만듭니다. 다시 받아야 하면 [외부 도구 준비](../../../tk-skill-vet/references/external-tools.md)의 승인 기준을 적용합니다. 복구는 에이전트가 수행합니다. 새 버전을 시험하는 `--cinetic-ref <전체 커밋>`만 예외입니다. 이 옵션은 새로 만드는 프로젝트에만 적용되고, 넣은 커밋과 지문을 `vendor/cinetic.json`에 기록합니다. 다른 프로젝트와 설치된 스킬은 그대로입니다. 대사나 장면 길이를 고치면 같은 명령을 다시 실행합니다. 이때는 `timing.py`만 바뀌고 기존 프로젝트의 실행 파일과 패키지 버전은 그대로 남습니다.

## 장면 작성

`scenes.py`의 장면 함수는 `intro(c, s)` 형식입니다. `c`는 전체 크기의 Skia 캔버스이고, `s`로 다음 값과 도구를 씁니다.

| 이름 | 내용 |
| --- | --- |
| `s.t`, `s.T`, `s.frame` | 장면 시작 기준 초, 영상 시작 기준 초, 영상 전체의 프레임 번호 |
| `s.at`, `s.duration` | 문장마다 소리가 시작되는 장면 시각의 목록, 장면 길이 |
| `s.text(문구, x, y, 크기, 색, align=, alpha=, font=, middle=)` | 한 줄 글자. 기본은 가운데 정렬이며 `y`는 글자의 세로 가운데 |
| `s.image(배열, x, y, 너비, 높이)` | RGB 또는 RGBA `uint8` 배열을 그림. 3D 화면을 합성할 때 사용 |

- `from film import paint`로 색 붓을, `import stage as st`로 Cinetic의 시간 곡선과 도형 변환을, `import fx`로 장면 효과를 가져옵니다. 화면은 받은 시각만으로 정하고 이전 프레임이나 난수의 현재 상태에 기대지 않습니다.
- 한글은 `s.text`로 그립니다. 기본 `skia-python` 144.1과 Cinetic의 `lettering.py`를 그대로 쓰면 공백 뒤의 글자가 한 칸씩 밀리고 마지막 글자가 사라집니다. `film.py`가 이 문제를 고친 뒤 글자를 배치합니다. `lettering`을 직접 쓸 때도 `film.py`로 실행하면 같은 보정이 적용됩니다. 굵은 글꼴이나 다른 글꼴은 `fonts/`에 넣고 `font=`에 경로를 지정합니다. Cinetic 문서와 달리 명조와 필기체도 쓸 수 있으며, 가는 획이 읽히는지 스틸로 확인합니다. 글꼴에 없는 글자는 오류로 알려 줍니다.
- 빠르게 움직이는 화면은 `scenes.py`에 `SAMPLES = 2`처럼 적어 프레임마다 여러 시각을 겹쳐 그립니다. 그만큼 렌더 시간이 늘어납니다.
- 연출은 `vendor/cinetic-studio/`의 문서에서 필요한 절만 읽습니다. 새 영상의 전환과 효과는 `references/effects.md`, 글자 움직임은 `references/type-and-vfx.md`, 제품 소개는 `references/launch.md`, 화면 조작 설명은 `references/directing.md`에 있습니다. 음성·음악·자막·합성 고지와 최종 조립에는 이 문서와 TigerKit의 기준을 우선 적용합니다. 설명 영상에서는 Cinetic이 권하는 빠른 편집보다 대사를 듣고 화면을 이해하는 시간을 먼저 확보합니다.

### 설명 영상에 쓸 기능

콘티를 쓸 때 다음 표에서 장면을 이을 방법을 고릅니다. 프로젝트를 만들기 전에도 참고할 수 있습니다.

| 설명에서 필요한 일 | 기능 | 쓰지 않을 때 |
| --- | --- | --- |
| 앞 화면의 물건이 다음 화면에서도 같은 물건임을 보이기 | `stage.Pose.match`, `stage.track` | 서로 다른 대상을 같은 것으로 오해할 때 |
| 그림과 숫자를 같은 순간에 바꾸기 | `motion.sweep` | 숫자를 먼저 읽어야 할 때 |
| 비교할 자료를 새 묶음으로 바꾸기 | `fx.bands`를 흐림 없이 사용 | 같은 자료의 분류만 바뀔 때 |
| 움직이는 물건이 글자를 가리는지 확인하기 | `motion.quad_gap` | 기울어진 글자나 복잡한 외곽은 스틸로 확인 |
| 말풍선이 메모처럼 다른 모양으로 이어지기 | `motion.contour` | 읽어야 할 글자가 안에 남아 있을 때 |
| 오래 멈춘 구간 찾기 | `tempo.py` | 이해하도록 일부러 멈춘 구간은 유지 |

<a id="cinetic-3d"></a>
### 3D 장면

깊이, 회전이나 가림이 설명에 필요한 장면만 3D로 만듭니다. 모델과 셰이딩 코드는 그 편의 프로젝트 폴더에 새 모듈로 작성하고, 계산한 화면을 `s.image`로 합성합니다. 구나 단순한 입체는 NumPy로 직접 계산할 수 있습니다. 같은 자세를 여러 번 그리면 결과를 캐시합니다. 메시, 반사나 물리 계산이 필요해 CPU로 그리기 어려우면 Three.js 같은 렌더러를 같은 프로젝트의 `vendor/`에 두고 프레임을 만들어 합성합니다. 이 방법으로 만든 영상은 아직 없어 미검증입니다. 반사가 있는 짧은 장면 하나를 만들어 확인한 뒤 전체를 제작합니다.

새 Three.js 프로젝트는 `npm view three dist-tags.latest`로 최신판을 확인합니다. 물리 계산에 cannon-es를 쓸 때만 `npm view cannon-es dist-tags.latest`도 실행합니다. 같은 버전이 있으면 재사용하고, 설치가 필요하면 승인 후 프로젝트 안에 준비합니다. 조회에 실패하면 로컬 버전과 확인하지 못한 항목을 알립니다. 본체와 애드온은 같은 npm 패키지에서 가져오고, 실제로 사용한 Three.js와 물리 라이브러리의 버전을 제작 기록에 남깁니다. 수정과 재렌더에는 이 버전을 재사용합니다. 버전 기록이 없는 기존 프로젝트는 `vendor/`의 파일을 그대로 씁니다.

브라우저로 WebGL 프레임을 만들 때 GPU를 쓸 수 있으면 GPU로 그립니다. Playwright의 헤드리스 기본 설정은 WebGL을 CPU(SwiftShader)로 그리므로, macOS에서는 브라우저 실행 파일 자리에 [GPU 래퍼](../video/scripts/gpu_chrome.sh)의 절대 경로를 지정합니다. 대표 장면에서 `WEBGL_debug_renderer_info`의 `UNMASKED_RENDERER_WEBGL` 값을 확인하고, 1초 이내 구간을 만든 시간으로 전체 소요 시간을 추정합니다. 이름에 `SwiftShader`나 `llvmpipe`가 있으면 CPU로 그리는 상태입니다. GPU를 쓸 수 없으면 이유와 늘어난 예상 시간을 먼저 알립니다. 래퍼는 macOS에서만 확인했고 Linux 설정은 미검증입니다.

3D 코드는 그 편의 프로젝트에만 두고 공용 폴더나 캐시로 옮기지 않습니다. 다음 편의 3D는 이전 편의 코드를 찾지 않고 새로 작성합니다. 사용자가 같은 모델을 이어 쓰자고 지정했을 때만 그 프로젝트의 코드를 가져옵니다.

## 스틸, 구간 렌더와 재렌더

`film.py`는 uv가 고정한 Python과 패키지로 실행합니다. 첫 실행에서 uv가 패키지를 내려받습니다.

```bash
uv run --no-project film/film.py still --cues
uv run --no-project film/film.py still intro@2.4 outro@0.5 --sheet
uv run --no-project film/film.py render preview.mp4 --from 1 --to 4 --scale 0.5
uv run --no-project film/film.py render picture.mp4
```

첫 판과 구성을 바꾼 판은 전체 렌더가 끝나면 조립이나 검토를 시작하기 전에 파일 경로와 달라진 장면을 사용자에게 보냅니다. 답을 기다리지 않고 다음 단계를 진행합니다.

- 전체 렌더 전에 바뀐 장면을 `still --cues`로 확인합니다. 문장이 시작되고 0.3초 뒤와 장면의 첫·마지막 프레임을 뽑아 `contact-sheet-<장면>.png`로 모읍니다. 뒤에 장면 이름을 적으면 그 장면만 뽑습니다. 12장이 넘으면 여러 장으로 나눕니다. 조립한 영상의 장면 경계는 [`scan_visual.py --at`](../video/workflow.md#visual-scan)으로 확인합니다.
- `still`은 장면 안의 초를 받아 `stills/`에 PNG를 저장합니다. `--sheet`를 붙이면 적은 순서대로 이름을 달아 `contact-sheet.png` 한 장에도 모으고 그 경로만 출력합니다. 가로 화면은 한 줄에 3장, 세로 화면은 5장까지 놓이며, 글자를 읽으려면 한 번에 12장 안쪽으로 나눕니다. 글자 겹침과 화면 밖으로 나간 요소는 자동으로 검사하지 않으므로 장면마다 직접 봅니다. [썸네일](../video/references/assembly.md#영상-미리보기-이미지)은 `scenes.py`에 시간표에 없는 함수 `thumbnail(c, s)`를 추가하고 `still thumbnail`로 저장합니다.
- 동작을 바꾸면 전환을 포함한 구간만 먼저 렌더합니다. 1초 정도의 구간으로 전체 시간을 어림한 뒤 전체를 렌더합니다. 기본으로 네 프로세스가 나눠 그리며, 다른 작업과 컴퓨터를 함께 쓰면 `--jobs`를 줄입니다.
- 렌더 조각은 `work/parts/`에 남습니다. 중단했거나 같은 입력으로 다시 렌더하면 끝난 조각을 재사용합니다. 프로젝트의 파일이 하나라도 바뀌면 전체를 다시 그립니다. `work/`, `stills/`, 이름이 `.`으로 시작하는 파일과 `assets/` 밖의 MP4는 비교에서 빠지므로 장면이 읽는 영상은 `assets/`에 둡니다. 출력 이름은 실행마다 새로 정합니다.
- 전체 렌더가 끝나면 그 판을 만든 `.py` 파일을 `.source/<출력 이름>/`에 저장합니다. 이전 판으로 돌아가거나 비교할 때 씁니다. 원고와 `timeline.json`은 저장되지 않으므로 따로 보존합니다.
- 출력은 고정 프레임률의 무음 H.264이며 `yuv420p`, 제한 색 범위입니다. 음량이나 자막만 바뀌고 장면 시각이 같으면 기존 화면 렌더를 재사용합니다.

## 최종 음원과 조립

- 낭독만 있으면 `mode: animation`과 `video_path`에 `picture.mp4`를 지정하고 `build_movie.py --manifest <조립>.json --audio narration.wav --output final.mp4`로 조립합니다. 배경음이나 효과음이 있으면 [믹스 도우미](../../../tk-audio/references/mix.md#mix)로 영상 전체 길이의 스테레오 WAV를 만들고 `ffmpeg -n -i picture.mp4 -i mix.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 320k picture-mix.mp4`로 화면에 먼저 넣습니다. 이때 `video_path`는 `picture-mix.mp4`로, `audio_role`은 `mixed`로, `narration_reference_path`는 `mix.wav`로 지정하고 `--audio`를 생략합니다. `--audio`로 넣은 음원은 낭독용 모노 48kbps로 바뀌므로 음악에는 맞지 않습니다. Cinetic의 `stage.finish`는 음원만 붙이고 자막, 합성 고지와 음원 대조를 처리하지 않으므로 이 조립을 대신할 수 없습니다.
- 내레이션이 있으면 `narration_requested: true`를, 합성 음성이 있으면 `tts_receipts`와 [합성 고지](../video/references/assembly.md#tts-disclosure-gate)를 적용합니다. 마지막 발화 뒤 여백이 있으면 배치 도우미가 만든 `narration-speech.wav`를 `speech_reference_path`에 넣습니다.
- 자막은 [자막 선택 기준](../media-preferences.md#caption-choice)으로 정합니다. 영상에 자막을 입히려면 `caption_style`과 함께 `caption_delivery: hard`를 지정하고 결과 화면에서 자막을 확인합니다.
- 같은 입력으로 `--check-only --compact`를 먼저 실행합니다. [전달 묶음](../video/references/assembly.md#narrated-output-bundle)의 실제 MP4에서 `audio_comparison`, 첫·중간·마지막 발화와 화면의 동기, 자막, 합성 고지와 한글을 확인합니다. [피드백 플레이어](studio.md)에는 검증한 조립본을 연결합니다.

화면의 속도를 점검할 때는 `vendor/cinetic-studio/scripts/tempo.py`가 오래 멈춰 있는 구간을 찾습니다. NumPy가 필요하므로 `uv run --no-project --offline --python 3.12 --with numpy==<film.py 첫머리의 numpy 버전> python film/vendor/cinetic-studio/scripts/tempo.py picture.mp4 --out pace.json`으로 실행합니다. 버전은 `film/film.py`에 적힌 값을 넣습니다. 오프라인에서 패키지를 찾지 못하면 내려받지 말고 [제작 전 점검](../external-production.md)으로 돌아갑니다. 결과는 참고 자료이며, 대사를 이해하도록 일부러 멈춘 구간은 그대로 둡니다.
