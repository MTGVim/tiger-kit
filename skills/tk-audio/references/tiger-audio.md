# tiger-audio 준비와 실행

## 읽기 전용 확인

Apple Silicon macOS와 Linux x86_64(glibc 2.28 이상)에서 `command -v uv`, `command -v git`, `command -v tiger-audio`를 확인합니다. CLI가 있으면 `tiger-audio --version`으로 0.0.3 이상인지 확인하고 `tiger-audio doctor --json`의 종료 코드와 선택한 엔진 상태를 읽습니다. 종료 코드 3이어도 선택하지 않은 엔진에만 문제가 있으면 이번 작업의 준비 여부는 선택한 엔진으로 판정합니다. `not_installed`는 첫 준비가 필요한 상태이며, `incomplete`이면 누락 항목을 확인합니다. 음성은 `supertonic.voices`에서 선택 화자를 확인하고, VoxCPM2를 쓰면 0.0.5 이상인지와 `voxcpm2`의 상태를, PulipTTS를 쓰면 0.0.6 이상인지와 `pulip`의 상태를 확인합니다. 음악은 `ace-step`의 `instrumental_ready` 또는 `vocal_ready`를 확인합니다. 음악이나 VoxCPM2의 실행 환경에 빌드가 필요하면 Mac의 명령줄 개발 도구 또는 Linux C/C++ 컴파일러를 확인합니다. 합성 경로가 여러 개라면 한 경로의 누락을 확인한 뒤에도 다른 선택 경로의 점검은 계속합니다. 엔진과 모델의 새 버전은 `check_backends.py tk-audio`가 설치본의 고정값을 읽어 확인합니다.

설치나 다운로드가 필요하면 [외부 도구 준비](../../tk-skill-vet/references/external-tools.md)에 따라 출처, 설치 위치, 이번에 받을 모델과 용량을 확인합니다. CLI와 모델의 준비 범위가 함께 확정되면 필요한 항목을 한 번에 승인받거나 이전 승인을 재사용합니다. CLI 설치는 `uv tool install git+https://github.com/MTGVim/tiger-audio --python 3.12`, 기존 uv 설치본의 갱신은 `uv tool upgrade tiger-audio`를 사용합니다. 생성 명령은 부족한 자산을 자동으로 내려받으므로 실행 전에 선택한 엔진·화자·음악 모드의 승인 범위를 확인합니다. 기본 자산 경로는 `~/.tigeraudio/`이며, 검증한 기존 모델은 공식 안내의 `TIGER_AUDIO_MODEL_SOURCE`로 재사용할 수 있습니다. [설치, 다운로드와 모델 재사용](https://github.com/MTGVim/tiger-audio#첫-실행과-다운로드)

## 명령과 결과

예시의 파일과 폴더는 실행 소유의 새 절대 경로로 바꿉니다.

```bash
tiger-audio tts --file narration.txt --engine pulip --voice baram --split -o /absolute/clips --json
tiger-audio tts --file narration.txt --lang ko --voice F2 --split -o /absolute/clips --json
tiger-audio sfx "rain" --loop --duration 20 -o /absolute/rain.wav --json
tiger-audio sfx --sound page/turn --n 2 -o /absolute/takes --json
tiger-audio sfx --set film -o /absolute/effects --json
tiger-audio music "warm ambient piano" --duration 30 -o /absolute/music.wav --json
```

- <a id="puliptts"></a>PulipTTS는 `--engine pulip`으로 쓰며 한국어만 읽습니다. 낭독 원고에서 영어, 버전 번호와 음수는 미리 한글 발음으로 적고 자막 원문은 그대로 둡니다. 결과의 `respell`은 사전에 없어 철자로 읽었거나 빠뜨린 말입니다. 그 말을 한글 발음으로 고쳐 해당 문장만 다시 합성합니다. 철자로 읽는 것이 맞는 약어는 그대로 둡니다.
- <a id="voxcpm2"></a>감정을 연기하는 인물의 대사는 `--engine voxcpm2`로 만듭니다. 인물마다 목소리를 먼저 하나 만들고 그 WAV로 모든 대사를 읽어 같은 목소리를 유지합니다. 옵션과 예시, 내려받는 용량과 필요한 메모리는 `tiger-audio tts --help`에서 확인합니다. 메모리가 모자라 멈추면 오류의 `hint`를 따릅니다. Supertonic을 제안하면 목소리가 달라진다는 점을 알리고 바꿀지 확인합니다. 제안이 없으면 메모리를 확보할 때까지 합성을 멈춥니다.
- 효과음은 설치된 카탈로그의 소리로만 만들며, 영어 설명에 그 소리가 따르지 못하는 조건이 있으면 종료 코드 2로 거절됩니다. `doctor`에서 `earshot`이 `ready`이면 만들기 전에 필요한 소리를 한 번에 검색해 ID와 설명을 확인합니다.

  ```bash
  earshot="$(tiger-audio doctor --json | python3 -c 'import json, sys; print(json.load(sys.stdin)["engines"]["earshot"]["runtime"])')/venv/bin/earshot"
  for words in "deep cinematic impact" "cloth rustle"; do "$earshot" sounds --search "$words" | head -8; done
  ```

  - 한 번 나는 소리와 `(loop)`가 붙은 환경음은 ID를 `--sound`에 넣어 만듭니다. `--sound`에 설명이나 `--loop`를 함께 주면 거절되고, `soft` 같은 세기나 횟수는 반영되지 않습니다.
  - 세기나 횟수가 중요하거나 타자·걸음처럼 동작이 이어지는 소리는 `"soft zipper"`, `"two knocks on a door"`, `"keyboard typing"`처럼 검색에서 찾은 대상·동작과 필요한 조건만 적은 설명으로 만들고, 정해진 길이는 `--duration`에 넣습니다.
  - 검색은 맞는 소리가 없어도 가까운 결과를 냅니다. 대상·동작·재질이 맞는 소리가 없거나 사용자가 정한 조건을 빼야 하면 가까운 소리를 후보 파일로 만들고, 차이를 알려 확인받은 뒤 확정합니다. 그 밖에 뺀 조건은 결과와 함께 알립니다.
  - `ready`가 아니면 다운로드 승인 범위를 확인한 뒤 요청 조건을 살린 영어 설명으로 만듭니다.
  - 한 번만 재생하는 환경음에는 `--no-loop`를 사용합니다. 카탈로그 매칭, 길이 또는 반복 조건이 충족되지 않으면 CLI의 원인과 후보를 보고합니다. 변형이나 세트를 만들 때는 새 폴더를 사용합니다. 선택된 디자인 ID·반복 여부·실제 길이와 파일 목록을 전달합니다. 반복 구간의 이음새는 직접 들은 경우에만 확인으로 보고합니다.
- 음악은 용도와 분위기를 담은 영어 설명과 1~600초 사이의 정수 길이를 전달합니다. 1~7초 또는 121~600초를 요청하면 `tiger-audio` 0.0.4 이상인지 확인합니다. 요청 길이가 이 범위를 벗어나면 지원 범위를 알리고, 길이나 다른 제작 도구를 바꾸기 전에 사용자의 선택을 확인합니다. 무보컬은 기본 모드를 사용하고, 보컬곡에는 `--lyrics-file`로 UTF-8 가사를 전달합니다. `--lang`은 가사 언어이며 기본값은 한국어입니다. 지정한 BPM과 seed를 보존합니다. 영상 조립에는 JSON에 기록된 실측 길이를 사용합니다.
- 음악이나 효과음의 크기 흐름, 무음, 박자를 장면에 맞출 때는 분석 코드를 새로 쓰는 대신 [측정 도우미](../scripts/measure_audio.py)로 후보 파일을 한 번에 잽니다. FFmpeg가 읽는 음원과 영상 파일을 여러 개 받습니다.

  ```bash
  python3 /absolute/installed-skills/tk-audio/scripts/measure_audio.py /absolute/music.wav --bpm 120
  ```

  길이, 통합 음량, 최대 피크, 0.5초 구간별 크기(모든 채널의 평균, `--step`으로 간격 변경), 무음 구간, 갑자기 커지는 시각을 출력합니다. 생성한 음악은 요청한 길이보다 일찍 끝나고 뒤가 무음일 수 있으므로 `끝까지` 표시된 무음과 그 앞의 작아지는 구간을 확인해 쓸 길이를 정합니다. `--bpm`에 생성할 때 지정한 값을 주면 그 값의 ±2% 안에서 찾은 빠르기와 첫 박 후보 두 개도 나옵니다. 빠르기를 모르는 음원의 박자는 듣고 정합니다. 괄호 안의 배수가 클수록 그 간격에서 소리가 또렷하게 커집니다. 두 후보가 반 박자 차이로 비슷하면 어느 쪽이 정박인지는 듣고 정합니다. `--json`은 같은 값을 JSON으로 출력합니다. 손상된 부분이 있는 파일은 읽은 만큼의 값과 오류를 함께 내고 종료 코드 1로 끝납니다.
- <a id="mix"></a>낭독, 음악과 효과음을 한 파일로 섞을 때는 믹서를 새로 쓰는 대신 시간표를 적어 [믹스 도우미](../scripts/mix_audio.py)를 실행합니다. 경로는 시간표 파일 기준이고 시각은 영상 시작 기준 초입니다. 낭독, 음악, 효과음은 필요한 것만 적습니다.

  ```json
  {"duration_s": 40, "lufs": -14, "voice": {"path": "narration.wav"},
   "music": {"path": "music.wav", "gain_db": -10, "duck_db": 8, "fade_out_s": 1.5},
   "effects": [{"path": "impact.wav", "hit_s": 12.5, "gain_db": -6}, {"path": "whoosh.wav", "start_s": 20, "pan": -0.4}]}
  ```

  ```bash
  python3 -B /absolute/installed-skills/tk-audio/scripts/mix_audio.py mix.json --out /absolute/mix.wav
  ```

  - 낭독 파일은 0초부터 놓이고 음악은 한 번만 재생됩니다. `duck_db`는 말하는 동안 음악을 낮추는 크기입니다.
  - `hit_s`는 효과음에서 가장 큰 순간을 그 시각에 맞추고, `start_s`는 파일의 시작을 맞춥니다.
  - `lufs`를 빼면 전체 음량은 그대로 두고 최대 피크만 제한합니다. 나머지 필드와 기본값은 `--help`에 있습니다.
  - 결과 JSON에서 `voice_over_music_db`(말하는 동안 낭독이 음악보다 큰 정도), `over_mix_db`(효과음이 그 순간을 가운데 둔 0.5초 동안의 낭독과 음악보다 큰 정도. 그 구간이 무음이면 `null`), `music_ends_s`를 읽고 `gain_db`를 고칩니다. `limited_db`가 0보다 크면 피크를 그만큼 눌렀다는 뜻이며, 그 순간의 낭독도 함께 작아집니다. 값이 크면 겹치는 큰 효과음의 `gain_db`나 `lufs`를 낮춥니다.
  - 여러 사람의 대사만 이어 한 파일로 만들 때는 음량을 맞춘 문장을 `effects`에 `start_s`와 함께 적습니다. 음악도 넣으려면 이렇게 만든 WAV를 `voice`로 지정해 한 번 더 섞어야 말하는 동안 음악이 작아집니다. 영상에 넣을 대사는 [배치 도우미](../../tk-video/references/motion/cinetic.md#음성과-장면의-시간표)로 장면에 맞춥니다.
  - 다시 섞을 때는 새 파일 이름을 씁니다. 균형은 직접 들어 본 경우에만 확인했다고 보고합니다.
- 종료 코드 0과 JSON의 `files`를 확인합니다. CLI는 WAV 전체의 형식과 신호를 검사한 뒤 저장합니다. 오류가 있으면 `error.message`, `error.hint`와 결과에 표시된 후보를 전달합니다. 근거가 있고 기존 요구와 권한을 충족하는 방법으로 복구할 수 있으면 방법을 알리고 진행합니다. 사용자가 정한 조건이나 권한을 바꿔야 하면 [공통 질문 기준](../../tk-questioning/references/questions.md)에 따라 필요한 결정이나 승인을 확인합니다.
