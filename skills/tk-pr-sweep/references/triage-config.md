# triage 설정 형식

실행 모드에서 `$XDG_CONFIG_HOME/tigerkit/pr-triage.json` 저장을 요청받았거나 마커 설정을 고칠 때 읽습니다. 조회 시 마커 적용은 `scripts/triage.mjs`가 담당합니다.

```json
{
  "repositories": ["owner/repository"],
  "toolAuthoredCommentMarkers": ["<!-- review-tool:"],
  "informationalCommentMarkers": ["<!-- status-report:"],
  "policy": "Focus on review requests and blocked CI; describe project decisions in concise Korean."
}
```

저장소의 보고 도구가 출력하는 HTML 주석 접두사만 마커로 설정합니다. `toolAuthoredCommentMarkers`는 일치한 댓글만 도구 작성으로 분류합니다. 마커가 없으면 계정 유형과 `[bot]` 접미사를 확인합니다. `informationalCommentMarkers`는 해당 댓글만 답글 검토에서 제외합니다. 계정 유형·검토자·리뷰 결정·재검토 대상은 그대로 유지합니다.
