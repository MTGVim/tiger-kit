# ADR 0029 · 설명 모션에 Explainroo 채택

## 상태

새 2D·3D 모션의 기본 경로는 [ADR 0033](0033-motionmaxxing-video-backend.md)에서 변경했고, 현재 기본값은 [ADR 0042](0042-cinetic-studio-video-backend.md)를 따릅니다.

승인됨 · 2026-12-09

ExplainRoo 지원은 [ADR 0046](0046-end-explainroo-support.md)에서 종료했습니다.

motion-graphics 경로는 [ADR 0030](0030-retire-motion-graphics-backend.md)에서 철회했습니다.

## 결정

설명 모션의 첫 후보로 Explainroo 공식 `v0.6.2`를 채택합니다. 영상 편집과 호환이 필요한 HTML·Canvas 설명에는 기존 motion-graphics 경로를 유지합니다. Stickman의 캐릭터 모션과 Open Artifacts Motion의 타임라인 편집 경로는 ADR 0025를 따릅니다. [ADR 0025](0025-motion-backend-selection.md) · [Explainroo 실행과 입력](https://github.com/MTGVim/tiger-kit/blob/9d7d652958982e6886c39b09bc28d262aa0314be/skills/tk-video/references/motion/explainroo.md)

| 판단 | 적용 범위 |
| --- | --- |
| `keep` | 공식 프로젝트, 장면 렌더, `recording` 입력, 실제 버전 확인을 사용합니다. |
| `adapt` | 최종 조립에서 기존 자막을 보존하고 필요한 합성 음성 고지를 처리합니다. 새 자막은 피드백 HTML의 브라우저 트랙과 MP4의 libass 자막으로 제공하며, 최종 MP4의 음성을 기준 WAV와 대조합니다. |
| `omit` | 전역 플러그인 패치, 기본 프로젝트나 공급자 코드 변경, 자동 설치 및 자동 인증은 채택 범위에서 제외합니다. |

## 비교 기록

과제 A는 에어컨을 설명하는 한국어 영상입니다. 1920×1080, 30fps, 목표 길이 30~60초, Supertonic 3 F2, Claude Opus 5.5 medium을 공통 조건으로 삼았습니다. 다음 수치는 전달된 실행 기록 기준입니다.

| 후보 | 토큰 | 경과 시간 | 렌더 | 실패 | 관찰 |
| --- | ---: | ---: | ---: | ---: | --- |
| no-skill | 46.5k | 7분 03초 | 1 | 0 | 비교 기준 |
| Explainroo | 56.7k | 7분 55초 | 2 | 0 | 녹음 연결과 장면 조정 경로를 관찰했습니다. |
| BB-video | 67.3k | 13분 04초 | 1 | 1 | 실패 1회가 기록됐습니다. |
| huashu-motion | 92.9k | 16분 57초 | 2 | 1 | 최종 영상의 음성이 누락됐습니다. |
| huashu-art-motion | 125.5k | 23분 30초 | 3 | 3 | 렌더 3회와 실패 3회가 기록됐습니다. |

Explainroo 결과의 13개 별칭은 원고 한 건에서 나왔습니다. 한 장면의 1.35× 조정은 한 번의 관찰입니다. 주제 B·C, 블라인드 비교 및 정식 영상 품질 평가는 수행 기록이 없습니다. 수치는 이 과제의 제작 비용과 실패를 비교하는 데 사용하며 품질 순위나 일반적인 성공률을 뒷받침하지 않습니다. 이번 변경에서는 원래 작업 공간에 보고된 `.tigerkit/tmp/tk-artifacts/lab/motion-backend/protocol.md`를 찾지 못했습니다.

## 공식 버전의 지원 범위

공식 `v0.6.2`(`6b618b5117dd4a2c7df13900907da2726bec4c1b`) 문서와 프로젝트 파서를 확인했습니다. `recording` provider는 프로젝트 `assets/` 아래의 전체 녹음 또는 장면별 음원 폴더를 받습니다. 프로젝트 언어를 먼저 검사하므로 원본 코드에서 `ko`는 이 provider를 지정해도 거부됩니다. 실험에서 본 녹음 경로와 언어 보완은 수정 없는 upstream의 한국어 합성·단어 타이밍·발화 검사 지원을 입증하지 않습니다. 공식 한국어 지원을 확인할 때 이 세 기능과 최종 렌더를 다시 검증합니다. [공식 녹음 입력](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/voices.md#L58-L92) · [프로젝트 파서](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/src/project.js#L389-L425)
