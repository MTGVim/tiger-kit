# 영상 제작 도구 준비

새 2D·3D 모션은 현재 세션에서 Motionmaxxing으로 제작합니다. [공식 설치 안내](https://github.com/Tejashmakwana/motionmaxxing#install)를 확인하고 실제 호스트에서 로드한 `SKILL.md`와 `runtime/`을 확인합니다. 현재 설치본이 필요한 기능을 제공하면 그대로 사용합니다.

Motionmaxxing이 없으면 [외부 스킬 검토와 승인](../../tk-skill-vet/references/workflow.md#review-and-approval)에 따라 설치 또는 중단을 사용자에게 제시합니다. 설치를 승인받았으면 [공식 저장소](https://github.com/Tejashmakwana/motionmaxxing)를 사용해 승인된 호스트의 사용자 스킬 경로에 등록합니다. 별도 Git 사본이 있으면 공식 `install.sh`의 `--dir`로 해당 경로를 지정해 기본 심볼릭 링크 방식을 사용합니다. 설치기의 대상과 기존 파일을 확인한 뒤 실행합니다. 설치 후 현재 호스트에서 로드되지 않으면 호스트의 스킬 새로고침 또는 재시작 절차를 안내합니다.

공식 저장소를 별도 사본으로 준비할 경우, 승인한 실제 절대 경로에 다음 절차를 사용합니다. `TARGET`은 사용자 전역 스킬 디렉터리 아래의 `motionmaxxing` 경로입니다.

```sh
git clone https://github.com/Tejashmakwana/motionmaxxing "$SOURCE"
bash "$SOURCE/install.sh" --dir "$TARGET"
```

## 실행 환경 확인

Motionmaxxing의 `scripts/providers.sh`와 설치 요건으로 Node.js, Python, Chrome, FFmpeg·FFprobe를 확인합니다. `ready`와 별도로 누락된 필터와 도구 경로를 확인합니다. TigerKit 조립기까지 필요한 환경은 `python3 <tk-video>/references/video/scripts/build_movie.py --diagnose-ffmpeg`로 실제 사용할 FFmpeg에서 두 제작 경로의 필터·인코더를 함께 확인합니다. FFmpeg 후보가 여러 개면 Motionmaxxing도 같은 바이너리를 사용하도록 PATH를 맞춥니다. 3D 제작에서는 실제 사용할 브라우저에서 WebGL과 대표 장면 렌더를 확인합니다.

스크립트가 실패하거나 경로를 확인할 수 없으면 현재 세션에서 OS별 설치 경로와 실제 실행 결과를 확인하고 동일한 검사로 재검증합니다. 필수 기능이 부족하면 필요한 도구의 설치·보완 또는 중단을 제안합니다. 별도 제작 환경과 버전 고정은 [비교·평가 작업의 독립 제작 세션](../../tk-delegation/references/external-production.md#independent-production)에 사용합니다.
