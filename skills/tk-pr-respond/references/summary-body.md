# 요약 본문 검증

요약은 파일이나 구조화된 도구 인수에 리터럴로 준비합니다. 게시·갱신할 때마다, 자식의 발행을 확인할 때도 정확한 댓글 본문을 새로 읽어 원문을 별도로 출력하지 않고 [본문 검사기](../scripts/check_summary.py)의 표준 입력으로 전달합니다.

```sh
python3 "$respond/scripts/check_summary.py" --head "$sha" --mentions kim lee --rereview kim
```

`respond`는 설치된 tk-pr-respond 경로, `sha`는 현재 head입니다. 본문과 별도로 승인된 전체 멘션 대상과 재검토 마커 대상을 각각 지정합니다. 빈 명단도 옵션을 씁니다. 이 검사는 해당 본문의 마커와 멘션만 대조합니다. 근거 누락이나 검사 실패는 `Unverifiable`입니다. 발행 담당자는 head당 요약 하나를 유지하며 같은 댓글을 수정하고 다시 읽어 확인합니다.
