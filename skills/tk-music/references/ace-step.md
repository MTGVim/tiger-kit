<a id="ace-step-lab"></a>
# ACE-Step Lab 준비와 복구

[외부 도구 준비와 기록](../../tk-skill-vet/references/external-tools.md)에 따라 쓸 수 있는 ACE-Step 설치를 재사용하고 확인한 설치 정보를 기록합니다. 새 버전은 별도 점검 요청에서 확인합니다.

`tk-music`에서 제작에 필요한 시점에 승인된 설치와 검증을 맡습니다. Lab에는 Metal용 `ace-lm`과 `ace-synth`, 2B Turbo Q4_K_M GGUF와 플래너·텍스트 인코더·VAE용 GGUF, 모델 링크, 오프라인 sandbox 프로필이 들어갑니다. [배포 파일 목록](../scripts/ace-step-files.json)이 파일별 상대 경로와 SHA-256, ACE-Step·GGML·모델 revision을 고정합니다.

경로가 이미 사용 중이거나 검사에 실패하면 원인을 확인합니다. 복원 또는 재설치 전에, 교체할 ACE-Step 파일·하위 경로와 로컬 해시 기록을 확인합니다. 공유 `lab`에 함께 있는 자료는 제자리에 둡니다. 정확한 백업 경로를 승인받아 해당 항목을 먼저 보관하고, 작업이 실패하면 승인된 백업에서 원래 경로를 복구합니다.

최초 설치는 공개 GGUF 다운로드와 Metal 실행 파일 빌드를 기본으로 제안합니다. 승인 전에 macOS Metal, Apple 개발 도구, CMake, Python 3.12, `sandbox-exec`, `ffmpeg`·`ffprobe`와 여유 공간을 확인합니다. 빌드할 소스와 revision, 재사용할 GGUF와 다운로드 용량(전체 약 3.28 GB), 새 작업 경로와 최종 Lab 경로를 보여 줍니다.

1. [고정 GGUF 리비전](https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/tree/666ac70204440867d8c01ba4b119cc79c95b370a)의 공개 파일은 로그인 없이 받을 수 있습니다. 이미 받은 `.gguf`는 파일 목록과 SHA-256이 같으면 재사용하고, 나머지 파일을 내려받습니다. 다운로드 URL은 `https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/resolve/<model_revision>/<파일명>`입니다. SHA-256이 파일 목록과 하나라도 다르면 중단합니다.

2. 새 작업 경로에서 [acestep.cpp](https://github.com/ServeurpersoCom/acestep.cpp/tree/973517be024ff8b6bbd50e0adc9e308ab2ed71b3)를 복제하고 파일 목록의 `runtime_revision`을 checkout합니다. `git submodule update --init ggml`로 GGML을 가져옵니다. 두 checkout의 HEAD가 각각 `runtime_revision`, `ggml_revision`과 일치하는지 확인한 뒤 깨끗한 소스에서 빌드합니다.

   ```bash
   cmake -S "<source>" -B "<build>" -DCMAKE_BUILD_TYPE=Release \
     -DBUILD_SHARED_LIBS=OFF -DGGML_METAL=ON -DGGML_METAL_EMBED_LIBRARY=ON
   cmake --build "<build>" --target ace-lm ace-synth
   ```

3. 최종 경로는 `~/.tigerkit/artifacts/lab/ace-step`입니다. 같은 파일시스템의 새 비공개 작업 디렉터리에 소유자만 쓸 수 있는 `ace-step` 디렉터리를 만들고, 빌드한 실행 파일 두 개와 검증한 GGUF를 목록의 상대 경로에 배치합니다. `tk-music/scripts/generate.py`의 `MODEL_LINKS`대로 Lab 내부 상대 링크를 만들고, `RUNTIME_RELATIVE["sandbox"]`에 `sandbox_profile(작업 Lab의 실제 절대 경로)`를 저장합니다. 작업 Lab 밖의 소유자만 쓸 수 있는 디렉터리에, 이 Mac에서 빌드한 실행 파일 두 개의 상대 경로를 키로 하고 SHA-256을 값으로 하는 JSON 기록을 만듭니다. 기록 파일도 소유자만 쓸 수 있어야 합니다. 배포 파일 목록의 GGUF 해시는 그대로 사용합니다. 기존 파일이 검사에 실패하면 원인을 확인하고 사용자 승인 범위에서 복구합니다.
4. `python3 -B <tk-music>/scripts/generate.py --check-runtime --lab-root <작업 Lab> --local-build-record <작업 기록>`에서 `verified`를 확인합니다. 같은 Lab과 기록을 지정해 짧은 무보컬과 보컬 입력으로 WAV를 생성하고 전체 디코딩과 길이를 확인합니다. 최종 Lab과 기록 경로가 비어 있는지 재확인합니다. 프로필을 최종 절대 경로에 맞추고 Lab을 옮긴 뒤 승인된 해시 기록을 `~/.config/tiger-kit/ace-step-build-sha256.json`에 배치합니다. 두 디렉터리 모두 심볼릭 링크와 타인의 쓰기 권한을 확인합니다. 기록 배치 후 별도 경로 플래그 없이 런타임 검사를 반복하고 사용자에게 준비된 위치를 알립니다.

사용자가 Lab 복원을 선택하면 이 파일 목록과 일치하는 바이너리와 모델, 해당 바이너리에 필요한 GGML 라이브러리를 보관한 신뢰할 수 있는 사본을 확인합니다. 승인 후 사본을 기본 경로 `~/.tigerkit/artifacts/lab`의 해당 위치에 복원합니다. 모델 링크와 절대 경로를 반영한 프로필을 확인합니다. `--lab-root <복원 경로>`를 지정해 `--check-runtime`과 대표 합성을 실행하고, 기본 경로로도 런타임을 다시 확인합니다. 복원 시 배포 파일 목록의 해시를 사용합니다.

## 모델 갱신

기존 Lab은 현행 파일 목록과 일치하면 재사용합니다. 모델을 갱신할 때는 설치 당시 목록으로 기존 모델을 확인하고 현행 배포 목록의 revision, 해시, 크기와 대조합니다. 현행 배포 목록의 검증을 마친 실행기와 모델 조합만 설치 후보로 제시합니다. 새로 받을 파일과 용량, 교체 범위와 백업 경로를 확인하고 승인받습니다. 같은 해시의 파일은 다시 받고 설치할 필요가 없습니다. 받은 파일은 임시 Lab에서 해시와 대표 WAV를 검증하고 이전 사본을 복구용으로 보존합니다.
