# ADR 0015. 업무 중심 진입점과 공통 참조 배포

상태는 승인된 로컬 구현입니다. [이슈 #581](https://github.com/MTGVim/tiger-kit/issues/581)의 기준 revision은 `fc30d53ac8ace44d7703efa4e759a7ca822c1e91`입니다.

[ADR 0031](0031-separate-production-and-registration.md)이 설명·영상 제작과 등록의 소유권을 갱신합니다.

## 결정

작업을 시작하는 스킬 31개만 등록합니다. 7개 공통 소유 영역은 `tk-setup-skills/references/` 아래에 일반 파일로 배포합니다. 기존 `skills@1.7.4 add --copy`는 선택한 스킬 폴더를 재귀 복사하므로 별도 packaging과 심볼릭 링크 없이 정본·실행 도우미·라이선스를 함께 가져옵니다. 문서는 같은 설치 컬렉션에서 현재 선택에 필요한 정확한 파일을 읽습니다. 설치 의존성 그래프와 설정 도우미는 기존 소유자가 유지합니다. [ADR 0004](0004-shared-reference-skills.md)의 정본 단일화, 선택 설치, 누락 시 중단과 권한 경계를 보존합니다.

제작은 tk-artifacts, 채팅 설명은 tk-explain, 웹과 데스크톱 검증은 tk-verify에 둡니다. tk-ui-pattern은 사용성 요청에 한해 실제 과업과 외부 제품 근거를 조사합니다. 제작 또는 검증의 깊은 실행 지침과 실행 도우미는 사용하는 모듈 옆에 둡니다. 사용자 결정·설치·외부 전송·발행 승인 및 원본 검증 증거의 경계를 유지합니다.

업데이트에서 기존 설치의 파일 전체를 고정 baseline과 대조합니다. 사용자가 선택하고 내용이 일치하는 폐기 경로만 스킬 탐색 범위 밖으로 옮겨 복구할 수 있게 합니다. 기존 설치에서 참조하는 공통 파일, 수정본과 식별할 수 없는 사본은 보존합니다.

## 조사와 적용

[writing-skills](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/writing-skills/SKILL.md)와 [subagent-driven-development](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/subagent-driven-development/SKILL.md)를 같은 revision에서 확인했습니다.

- keep — 깊은 참조는 실제 분기에서만 읽고 필요한 자료를 찾을 수 있는지 확인합니다. 구현과 독립 검토의 책임을 구분합니다.
- adapt — 기존 호스트 설치기에서 일반 파일 복사·선택 설치·전이 참조를 검사합니다. 기존 모델 행동과 파일 배포 성공을 별개로 기록합니다.
- omit — 모델 라우팅, 새 실행 장부와 orchestration runtime을 도입하지 않습니다. upstream의 전체 모델 평가와 배포 전체를 검증 근거로 사용하지 않습니다.
