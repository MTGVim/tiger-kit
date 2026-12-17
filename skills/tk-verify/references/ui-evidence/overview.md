<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

사람이 읽는 글을 쓰거나 고칠 때만 설치된 [저작 관문](../../../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../../../tk-writing/references/clear-writing.md)를 먼저 읽고 적용합니다. 같은 작업에서 읽은 기준은 재사용하고 인계 전에 같은 기준으로 검사해 고칩니다. 코드·명령·식별자·기계 판독 형식·인용·고정 문구는 보호합니다. 변경·전송·발행은 승인 범위에서만 합니다. 별도 재작성 스킬·에이전트·승인 단계 없이 기존 작성·검증·승인 절차를 따릅니다.
<!-- /tigerkit:universal-authoring-gate -->


<a id="shared-ui-evidence"></a>
# 공통 UI 근거

아래 조건이 성립하는 참조만 읽고 기준과 공백을 호출자에게 반환합니다. 호출자는 범위, 승인과 완료에 대한 책임을 유지합니다. 참조는 조건부 지식으로만 사용합니다. 워크플로 실행, 설치, 변경, 비밀 접근, Git 또는 발행은 담당 스킬과 기존 승인 범위에서만 수행합니다.

소유 스킬은 기억, 다른 설치본, 하드코딩한 홈이나 소스 checkout fallback이 아니라 현재 설치된 스킬 모음(`dependencies.json`)에서 확인합니다. 소유 스킬이나 자원이 없거나 식별이 다르면 해당 행동을 중단합니다. `/tk-update`를 안내하고 필요한 설치는 별도 승인을 받은 뒤에 수행합니다. `<package>`, "package-local"과 "this package"는 링크가 다른 소유자를 명시하지 않는 한 호출자의 설치된 패키지를 뜻합니다.

<a id="conditional-references"></a>
## 조건부 참조

- [UI 근거](references/ui-evidence.md): UI label과 진입 경로를 수집, 검증 또는 보고할 때 읽습니다.
