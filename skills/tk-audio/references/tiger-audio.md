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
- 음악이나 효과음의 크기 흐름, 무음, 박자를 장면에 맞추려고 재거나, 낭독·음악·효과음을 한 파일로 섞거나, 여러 사람의 대사를 이을 때는 코드를 새로 쓰지 않고 [측정과 믹스](mix.md)의 도우미를 사용합니다. 생성한 음악은 요청한 길이보다 일찍 끝나고 뒤가 무음일 수 있으므로 장면에 맞출 때는 측정해 쓸 길이를 정합니다.
- 종료 코드 0과 JSON의 `files`를 확인합니다. CLI는 WAV 전체의 형식과 신호를 검사한 뒤 저장합니다. 오류가 있으면 `error.message`, `error.hint`와 결과에 표시된 후보를 전달합니다. 근거가 있고 기존 요구와 권한을 충족하는 방법으로 복구할 수 있으면 방법을 알리고 진행합니다. 사용자가 정한 조건이나 권한을 바꿔야 하면 [공통 질문 기준](../../tk-questioning/references/questions.md)에 따라 필요한 결정이나 승인을 확인합니다.
- 합성한 말이 대본대로 들리는지 확인할 때는 받아쓰기 코드를 새로 쓰지 않고 `python3 <tk-audio>/scripts/check_speech.py <WAV> --text '<대본>' [--lang ko]`를 실행합니다. 도우미는 Hugging Face 캐시에 받아 둔 `ggml-large-v3-turbo-q5_0.bin`의 [고정 리비전](https://huggingface.co/ggerganov/whisper.cpp/tree/5359861c739e955e79d9a303bcbc70fb988958b1)만 씁니다. 모델이 없으면 다운로드 승인 범위를 확인한 뒤 오류에 나온 `hf download` 명령을 실행합니다. 출력의 `cer`는 글자와 숫자만 비교한 오류율입니다. 높으면 `heard`와 대본을 비교하고, 원인이 받아쓰기 오류인지 직접 듣고 판단합니다.
