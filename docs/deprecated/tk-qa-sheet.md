# tk-qa-sheet 퇴역

2026-12-13에 `tk-qa-sheet`를 설치 목록에서 제거했습니다. 사용 빈도가 낮았던 수동 QA 전용 HTML 시트와 렌더러는 [제거 전 소스](https://github.com/MTGVim/tiger-kit/tree/79fe493002e1bc671b75010d94e1c4ed8ffca4ac/skills/tk-qa-sheet)에서 확인할 수 있습니다.

실제 앱 동작은 [tk-verify](../../skills/tk-verify/SKILL.md)로 검증합니다. 사람에게 넘길 점검이 남으면 [tk-develop의 검증 인계 절차](../../skills/tk-develop/references/continuation.md)에 따라 기존 검증 결과를 Markdown 체크리스트로 정리합니다.

Skills CLI로 설치한 TigerKit 전역 사본은 [tk-update](../../skills/tk-update/SKILL.md)가 원본에서 제거된 것을 확인하면 백업 후 정리합니다. 이전 방식으로 설치한 사본은 [설치 이전 도우미 안내](../../scripts/tk_sync/usage.md)를 따릅니다. 이 도우미는 등록된 배포본과 파일이 일치하는 사본만 정리 대상으로 표시합니다.
