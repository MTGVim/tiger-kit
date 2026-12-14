# 작업 출력 경로

[worktree 상태 도우미](repository/references/worktree-state.md)가 반환한 상태 루트 아래 `tmp/<skill>/<run-id>/`, `evidence/<skill>/<run-id>/`, `retro/`를 사용합니다. 세션별 [`yolo` 보고서](repository/references/worktree-state.md#yolo-report)는 `yolo/<session-id>/REPORT.md`에 모읍니다. 쓰기 전에 대상·소유권과 잠금을 확인합니다. 최종 사용자 파일을 보관하는 묶음은 [등록용 산출물 경로](output-paths.md)를 사용합니다.

<a id="goal-state"></a>
## 과거 목표와 실행 기록

폐기된 `tk-goal`이 작성한 `.tigerkit/goal/<run-id>/`의 목표, 전략, 상태와 증거는 사용자가 소유한 과거 자료입니다. 새 Goal 실행을 등록하거나 갱신하지 않고 읽기 전용으로 참조합니다. 작업 공간 제거 전에 필요한 파일은 사용자가 승인한 안전한 지속 위치에 별도로 보존하며 다른 기록을 덮어쓰거나 자동 삭제하지 않습니다. 이 경로의 존재는 새 실행, 기존 권한 승계 또는 외부 Ralphex의 자동 재개를 허용하지 않습니다.

기존 `.tigerkit/ralph/` 장부와 사용자의 계획 문서도 원래 위치에 보존합니다. TigerKit은 이 장부를 자동 검사·이전·실행하거나 삭제하지 않습니다.

<a id="persistent-recovery-backups"></a>
## 되돌리기용 지속 백업

승인된 변경을 되돌릴 복구 사본은 임시 산출물이 아닙니다. 세션 임시 공간·자동 정리 경로·제거할 worktree·자동 지침 로드 디렉터리 밖의 사용자 소유 지속 경로에 둡니다. 쓰기 전에 절대 경로, nonsymlink 경계, 소유권, 제한적인 권한과 세션 이후 보존을 확인하고 고유한 사본만 만듭니다. 일반 파일은 바이트 일치와 원래 위치·권한 등 복원 메타데이터를 검증하고, DB 등은 담당자의 일관된 백업·복원 계약을 따릅니다. 비밀 값이나 원문 없이 절대 백업 경로와 검증 결과를 보고하며 실행 종료 후에도 보존합니다. 지속성과 검증 가능한 사본을 입증할 수 없으면 임시 폴더로 대체하지 않고 종속 변경을 중단합니다.

이 사용자 소유 지속 백업의 명시적 목적지에는 worktree 상태 경로 해석이 필요하지 않습니다. 다른 쓰기·변경 권한을 부여하지 않으며 저장소 보고·임시 작업에는 일반 경로 정책을 그대로 적용합니다.

<a id="recovering-a-blocked-file-branch"></a>
## 차단된 파일 분기 복구

기존 권한 안에서 [선행 조건 복구](../../tk-questioning/references/questions.md#unmet-prerequisites)를 적용합니다. worktree를 식별하지 못하면 worktree 귀속 파일 분기를 보류하고 정확한 경로와 실패 원인을 알립니다. 사용자가 선택한 기존 worktree가 있으면 그 위치에서 다시 확인합니다. 독립 제작물의 기본 저장과 채팅으로 전달할 수 있는 작업은 각각의 조건에 따라 계속합니다.
