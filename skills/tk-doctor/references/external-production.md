<a id="external-production-tools"></a>
## 외부 제작 도구

baoyu-skills가 적합하면 현재 호스트의 설치와 실제 실행 기능을 읽기 전용으로 확인하고 [공식 문서](https://github.com/JimLiu/baoyu-skills)를 따릅니다. Open Artifact는 기존 설치를 유지하되 설치되어 있어도 제작 백엔드로 선택하지 않습니다.

모션은 [Barty-Bart/motion-graphics](https://github.com/Barty-Bart/motion-graphics)(MIT)를 사용합니다. 설치된 스킬 디렉터리에서 `explainer-high-energy`, `explainer-engaging`, `explainer-default`, `motion-broll`, `sound-effects`의 존재를 읽기 전용으로 확인합니다. 없으면 아래 정적 검토 및 승인 절차를 거쳐 `npx skills add Barty-Bart/motion-graphics`를 안내합니다. 렌더 선행 조건인 Playwright Chromium과 `ffmpeg`도 확인합니다.

1. 설치·업데이트할 외부 스킬·플러그인의 출처, 정확한 불변 revision과 패키지 경로를 확정합니다. 업데이트는 기존 기준도 확인합니다. 이 참조를 직접 읽은 호출자가 [외부 스냅샷 정적 검토](vet/workflow.md)를 적용해 실제 대상의 코드와 지침을 실행하지 않고 검토합니다.
2. 검토 범위 안의 설치 권고가 나온 대상만 설치 후보로 제시합니다. 출처·대상·revision이 미확정이거나 판정이 `Hold`·`Reject`이면 해당 설치 분기를 중단하고 근거와 가능한 대안을 안내합니다.
3. 권고 범위의 출처·revision·호스트·설치 범위·대상·명령을 알리고 별도 설치 승인을 받습니다. 승인이나 사용자 결정을 묻기 직전에 현재 설치된 [공통 질문 정본](questioning/references/questions.md)을 읽습니다. 정본이 없으면 해당 분기를 중단하고 tk-doctor를 안내합니다.

승인되면 해당 호스트의 공식 설치 절차를 실행하고 실제 스킬 로딩과 필요한 기능을 확인한 뒤 원래 작업을 재개합니다. 새 세션이 필요하면 그 사실과 재개 방법을 알립니다. 거절하면 요청에 맞는 독립 파일 또는 채팅으로 대체할 수 있는 범위를 알리고 진행하며, 충족하지 못한 기능은 미완료로 남깁니다. Archify와 Manim을 자동 폴백이나 설치 후보로 선택하지 않습니다. 외부 스킬을 TigerKit 내부 카탈로그의 패키지인 것처럼 등록하지 않습니다. 설치 제안은 호출자가 담당하며 tk-doctor는 사용자 요청에 따른 설정을 지원합니다.
