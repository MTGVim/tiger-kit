# 시험 버전

사용자가 새 버전이나 다른 양자화판을 써 보자고 하면 TigerKit의 갱신을 기다리지 않고 이 프로젝트에서 먼저 시험합니다.

1. 기존 설치본은 그대로 두고 작업 폴더나 새 설치 경로에 준비합니다. 다운로드와 설치에는 [외부 도구 준비](external-tools.md)의 승인 기준을 적용합니다.

   | 도구 | 준비 방법 |
   | --- | --- |
   | Cinetic Studio | 새 영상 프로젝트를 [`--cinetic-ref <전체 커밋>`](../../tk-video/references/motion/cinetic.md)으로 만듭니다. |
   | 이미지 실행기와 모델 | 새 폴더에 빌드하거나 내려받고 [`generate_moss.py`](../../tk-image/references/local-image-fallback.md)의 경로 옵션으로 지정합니다. |
   | 음성·음악·효과음 엔진 | [tiger-audio 저장소](https://github.com/MTGVim/tiger-audio)의 사본에서 `src/tiger_audio/engines.json`을 고칩니다. `TIGER_AUDIO_HOME`을 새 폴더로 지정하고 `uv run --project <사본> tiger-audio`로 실행합니다. |
   | Playwright CLI 같은 작업 도구 | 시험본을 따로 두지 않고, 승인받아 설치본을 갱신합니다. |

2. 준비한 버전을 작업 폴더의 `.tigerkit/backend-trials.json`에 적습니다. `verify`는 실제 버전을 출력하는 명령이며, 출력에 `version`이 없으면 실행할 수 없는 것으로 봅니다.

   ```json
   {"trials": [{"name": "stable-diffusion.cpp", "version": "43c763e", "path": "/절대/경로/sd-cli", "verify": ["/절대/경로/sd-cli", "--version"]}]}
   ```

3. 담당 스킬은 실행하기 전에 작업 폴더에서 `check_backends.py`를 실행해 이 기록을 읽고 적힌 경로로 실행합니다. 결과에 나온 버전을 기록과 대조합니다. 이미지는 `used:` 줄의 경로와 `sd_cli_version`, 음성·음악·효과음은 JSON의 `revision`과 `model_revision`, 영상은 프로젝트의 `vendor/cinetic.json`에서 확인합니다. 다르면 그 결과를 쓰지 않고 알립니다. 시험 버전을 실행할 수 없을 때 기존 버전으로 몰래 바꾸지 않습니다.
4. 잘 안 되면 사용자에게 알리고 기록을 지운 뒤 기존 버전으로 돌아갑니다. 결과가 좋거나 사용자가 원하면 `tk-retro`로 상류에 버전 갱신을 요청하는 초안을 만듭니다. 갱신한 설치본이 같은 버전이 되면 기록을 지웁니다.
