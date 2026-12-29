# ADR 0046 · ExplainRoo 지원 종료

상태 · 2026-12-29 채택

## 배경

[ADR 0042](0042-cinetic-studio-video-backend.md)는 새 영상의 기본 도구를 Cinetic Studio로 바꾸면서, 결과가 별로면 되돌릴 수 있게 ExplainRoo를 남겼습니다. 그 뒤로 안내 문서, 프로젝트 도우미와 갱신 검사에서 두 도구를 함께 관리했습니다.

2026-12-29에 Cinetic Studio와 fframes 1.5.0으로 세 주제를 한 편씩 만들어 비교했습니다. 사용자는 설치 부담과 3D 주제의 결과를 보고 Cinetic Studio를 유지하고 fframes는 넣지 않기로 했습니다. ExplainRoo 지원도 끝내기로 했습니다. 이 비교에는 ExplainRoo가 포함되지 않았으므로 두 도구의 품질을 다시 비교한 결과는 아닙니다.

## 결정

- `tk-video`는 새 영상에 ExplainRoo를 제공하지 않습니다. 되돌리기 절차, 전용 생성 코드와 저장 설정값을 없앱니다.
- 기존 ExplainRoo 프로젝트의 원본과 MP4는 지우지 않습니다. 내용을 고칠 때는 Cinetic Studio로 새로 만듭니다. 사용자가 ExplainRoo를 직접 설치해 고치는 일은 막지 않지만 TigerKit은 절차를 제공하지 않습니다.
- 저장된 `explainerRenderer: explainroo`는 `cinetic`으로 처리하고 한 번 알립니다.
- 메시, 반사, 물리 계산이 필요한 3D 장면은 영상 프로젝트 안에서 Three.js 같은 렌더러로 프레임을 만들어 Cinetic Studio에 합성합니다.
- `tk-update`는 ExplainRoo를 관리 대상 도구로 갱신하지 않으며 설치된 패키지를 지우지도 않습니다. `full`은 다른 npm 전역 패키지처럼 갱신합니다.
- ADR 0042의 ExplainRoo 유지와 되돌리기 결정을 대체합니다. 기본 도구 결정은 유지합니다.

## 영향

- 기존 ExplainRoo 영상은 작은 수정에도 장면을 새 도구로 옮겨야 합니다.
- Three.js로 만든 프레임을 합성하는 방법은 실제 영상으로 확인하지 않아 미검증입니다. 확인한 뒤 이 항목을 갱신합니다.
- 다시 지원하려면 새 ADR로 결정하고, 제거 직전 커밋에서 필요한 부분을 가져옵니다.
