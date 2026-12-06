# ADR 0024 · 로컬 음악 생성에 ACE-Step 채택

상태: 채택

비교 기록의 현재 담당 경로는 [ADR 0026](0026-retire-tk-lab.md)을 따릅니다.

## 배경

사용자는 ACE-Step 1.5로 생성한 음악을 듣고 로컬 기본 모델을 선택했습니다. BGM 비교에서는 2B Turbo의 Q4_K_M와 Q6_K, 인스트루멘탈과 여성 리드 보컬을 실제 생성했습니다. 완성곡 Lab은 ACE-Step 1.5 계열을 활성 후보로 두고, 다른 모델과 양자화 비교 기록은 보존하고 있습니다.

기존 승인 Lab의 `input-receipt.json`은 ACE-Step C++ 실행기 `973517be024ff8b6bbd50e0adc9e308ab2ed71b3`, GGML `ef4555b7aede4467a5de803b103615e0a5f30dd8`, 가중치 revision `666ac70204440867d8c01ba4b119cc79c95b370a`와 로컬 바이너리·모델 해시를 기록합니다. 여기서 사용한 Turbo DiT 파일은 `acestep-v15-turbo-Q4_K_M.gguf`입니다. 실행 기록의 기준 경로는 `~/.tigerkit/artifacts/lab/`입니다.

## 결정

`tk-music`의 기본 실행기로 ACE-Step 1.5 2B Turbo Q4_K_M Metal GGUF를 채택합니다. 기존 Lab의 `ace-lm`과 `ace-synth`, 검증된 GGUF 파일과 `MTL0` 실행을 사용합니다. 모델이나 실행기가 없거나 기록한 해시와 다르면 중단합니다. 새 다운로드, 설치, 다른 실행기나 모델로의 자동 대체는 하지 않습니다.

일반 BGM 요청은 인스트루멘탈로 합성합니다. 단독 보컬곡은 여성 리드 보컬을 기본으로 합성합니다. 사용자가 보컬 여부를 지정하면 실행 입력에 반영합니다. 구조화 필드와 `caption`에 명시된 보컬 여부가 상충하면 제출 전에 요청을 거절합니다. 기존 파일 재사용은 현재 경로를 유지하고, 말하는 내레이션은 `tk-tts`에서 처리합니다.

소유권을 나눕니다. `tk-music`은 요청 기본값, 음악 합성, WAV 전체 디코드·길이와 실행기·모델 검증을 담당합니다. `tk-artifacts`는 제작 문맥, 목적지, 라이브러리 등록과 최종 전달을 담당하고 영상·게임의 새 음악도 같은 `tk-music` 경로로 전달합니다. 중요한 입력이 빠진 단독 음악 요청만 필요한 조건을 질문합니다. `tk-lab`은 후보 비교와 측정·청취 근거를 보존합니다.

WAV가 성공적으로 디코드되고 측정 길이가 확인되어도 음색 지시·가사·음질이 맞다는 증거는 아닙니다. 제작자는 이를 사용자 청취 확인과 구분해 전달합니다.

## 실행 경로와 근거

`skills/tk-music/scripts/generate.py`는 검증 manifest의 해시와 실제 Lab 파일을 대조하고, 승인된 로컬 실행기에만 새 요청을 전달합니다. 인스트루멘탈은 `ace-synth`로 직접 보내며 보컬곡은 `ace-lm`이 만든 계획에서 원문 가사·설명·길이를 확인한 뒤 합성합니다. `sandbox-exec`의 기존 오프라인 프로필, `ffmpeg` 전체 디코드, `ffprobe`의 PCM16 형식과 길이 검사를 거친 새 WAV만 전달합니다. 기존 파일을 덮어쓰지 않습니다.

2026-12-06 기준 upstream `obra/superpowers@22f0b463e7a5e579904dd6211a520321035526f7`의 [`writing-skills`](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/writing-skills/SKILL.md)와 [`test-driven-development`](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/test-driven-development/SKILL.md)를 확인했습니다.

| 판단 | TigerKit 반영 |
| --- | --- |
| Keep | 업스트림의 테스트 우선 순서와 작은 실행 예제를 유지합니다. |
| Adapt | 설치된 모델·실행기 revision과 파일 hash, 오프라인 Metal 실행, 새 WAV 검증을 이 Mac의 ACE-Step Lab에 맞춥니다. 설치·비교·산출물 등록은 각각 `tk-doctor`, `tk-lab`, `tk-artifacts`의 기존 책임을 사용합니다. |
| Omit | 제공자 선택, 모델 다운로드, 세션·전역 상태, 범용 런너는 추가하지 않습니다. 결정적 요청·WAV 검사 테스트와 기존 가중치의 짧은 합성으로 실행 경계를 확인하며 독립 검토는 코디네이터가 맡습니다. |

## 결과와 재검토

기존 비교 Lab, 음원, 청취 화면, 가중치와 실행 기록은 변경하지 않습니다. 사용자가 다른 후보의 비교를 요청하거나 하드웨어, 실행기, 모델 revision 또는 라이선스가 바뀌면 `tk-lab`에서 근거를 모으고 이 ADR의 기본 모델을 다시 검토합니다. WAV 기술 검증만으로 사용자 청취 판단을 대체하지 않습니다.
