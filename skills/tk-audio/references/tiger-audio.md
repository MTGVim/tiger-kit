# tiger-audio 준비와 실행

## 읽기 전용 확인

Apple Silicon macOS와 Linux x86_64(glibc 2.28 이상)에서 `command -v uv`, `command -v git`, `command -v tiger-audio`를 확인합니다. CLI가 있으면 `tiger-audio --version`으로 0.0.3 이상인지 확인하고 `tiger-audio doctor --json`의 종료 코드와 선택한 엔진 상태를 읽습니다. 종료 코드 3이어도 선택하지 않은 엔진에만 문제가 있으면 이번 작업의 준비 여부는 선택한 엔진으로 판정합니다. `not_installed`는 첫 준비가 필요한 상태이며, `incomplete`이면 누락 항목을 확인합니다. 음성은 `supertonic.voices`에서 선택 화자를, 음악은 `ace-step`의 `instrumental_ready` 또는 `vocal_ready`를 확인합니다. 음악 실행 환경에 빌드가 필요하면 Mac의 명령줄 개발 도구 또는 Linux C/C++ 컴파일러를 확인합니다. 합성 경로가 여러 개라면 한 경로의 누락을 확인한 뒤에도 다른 선택 경로의 점검은 계속합니다.

설치나 다운로드가 필요하면 [외부 도구 준비](../../tk-skill-vet/references/external-tools.md)에 따라 출처, 설치 위치, 이번에 받을 모델과 용량을 확인합니다. CLI와 모델 준비는 `yolo`의 가역적 준비 권한과 이전 승인을 적용하고 부족한 권한만 한 번 요청합니다. CLI 설치는 `uv tool install git+https://github.com/MTGVim/tiger-audio --python 3.12`, 기존 uv 설치본의 갱신은 `uv tool upgrade tiger-audio`를 사용합니다. 생성 명령은 부족한 자산을 자동으로 내려받으므로 실행 전에 선택한 엔진·화자·음악 모드의 승인 범위를 확인합니다. 기본 자산 경로는 `~/.tigeraudio/`이며, 검증한 기존 모델은 공식 안내의 `TIGER_AUDIO_MODEL_SOURCE`로 재사용할 수 있습니다. [설치, 다운로드와 모델 재사용](https://github.com/MTGVim/tiger-audio#첫-실행과-다운로드)

## 명령과 결과

예시의 파일과 폴더는 실행 소유의 새 절대 경로로 바꿉니다.

```bash
tiger-audio tts --file narration.txt --lang ko --voice F2 --split -o /absolute/clips --json
tiger-audio sfx "rain" --loop --duration 20 -o /absolute/rain.wav --json
tiger-audio sfx --sound page/turn --n 2 -o /absolute/takes --json
tiger-audio sfx --set film -o /absolute/effects --json
tiger-audio music "warm ambient piano" --duration 30 -o /absolute/music.wav --json
```

- 효과음 설명은 대상, 동작, 재질, 횟수 등 요청 조건을 살려 영어로 전달합니다. 한 번만 재생하는 환경음에는 `--no-loop`를 사용합니다. 카탈로그 매칭, 길이 또는 반복 조건이 충족되지 않으면 CLI의 원인과 후보를 보고합니다. 변형이나 세트를 만들 때는 새 폴더를 사용합니다. 선택된 디자인 ID·반복 여부·실제 길이와 파일 목록을 전달합니다. 반복 구간의 이음새는 직접 들은 경우에만 확인으로 보고합니다.
- 음악은 용도와 분위기를 담은 영어 설명과 1~600초 사이의 정수 길이를 전달합니다. 1~7초 또는 121~600초를 요청하면 `tiger-audio` 0.0.4 이상인지 확인합니다. 요청 길이가 이 범위를 벗어나면 지원 범위를 알리고, 길이나 다른 제작 도구를 바꾸기 전에 사용자의 선택을 확인합니다. 무보컬은 기본 모드를 사용하고, 보컬곡에는 `--lyrics-file`로 UTF-8 가사를 전달합니다. `--lang`은 가사 언어이며 기본값은 한국어입니다. 지정한 BPM과 seed를 보존합니다. 영상 조립에는 JSON에 기록된 실측 길이를 사용합니다.
- 종료 코드 0과 JSON의 `files`를 확인합니다. CLI는 WAV 전체의 형식과 신호를 검사한 뒤 저장합니다. 오류가 있으면 `error.message`, `error.hint`와 결과에 표시된 후보를 전달합니다. 근거가 있고 기존 요구와 권한을 충족하는 방법으로 복구할 수 있으면 방법을 알리고 진행합니다. 사용자가 정한 조건이나 권한을 바꿔야 하면 [공통 질문 기준](../../tk-questioning/references/questions.md)에 따라 필요한 결정이나 승인을 확인합니다.
