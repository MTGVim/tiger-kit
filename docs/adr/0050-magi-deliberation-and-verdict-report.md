# ADR 0050 · 독립 심의는 tk-magi가, 판정 보고의 모양은 tk-writing이 맡는다

상태 · 2026-12-30 채택. [이슈 597](https://github.com/MTGVim/tiger-kit/issues/597)

## 배경

기획이 정하지 않은 동작을 에이전트가 버그로 보고 먼저 고친 뒤 확인을 요청하는 일이 있었습니다. 의도 확인 절차는 이미 있었지만 "버그로 보고 바꿀 때"만 읽게 되어 있어 개선 제안으로 들어온 변경은 지나쳤고, PR 리뷰 대응과 `tk-improve`에는 그 절차로 가는 안내가 없었습니다. 사용자는 정해진 안을 따로 따져 보는 방법과, 여러 스킬의 판정을 같은 모양으로 보는 방법도 원했습니다.

## 결정

- 의도 확인의 규칙은 그대로 `tk-develop`에 두고, 읽는 조건을 감사·리뷰 지적과 개선 제안까지 넓힙니다. `tk-pr-respond`와 `tk-improve`는 고치기 전에 그 문서를 직접 읽습니다.
- `tk-magi`는 사용자가 직접 부를 때만 실행하는 읽기 전용 심의입니다. 묻고 답하며 방향을 정하는 일은 `tk-brainstorm`에 남깁니다.
- 삼각형 보고는 `tk-writing`의 [판정 보고](../../skills/tk-writing/references/verdict-report.md) 한 곳에서 정합니다. 렌더러를 만들지 않고 본보기를 보고 씁니다. 각 스킬의 검토 인원과 판정 방식은 바꾸지 않습니다.

## 참고한 프로젝트

2026-12-30의 최신 커밋을 읽었습니다. 코드, 문구와 그림은 가져오지 않았으므로 배포본에 추가할 고지는 없습니다. 라이선스 파일이 없는 저장소에서는 개념만 참고했습니다.

| 프로젝트와 커밋 | 라이선스 | keep | adapt | omit |
| --- | --- | --- | --- | --- |
| [fshiori/magi](https://github.com/fshiori/magi/tree/5daa5f874976b377a75d886b4396af38a9660f46) | 파일 없음 | 서로 보지 않는 첫 답, 소수 의견 보존 | 상호 비평은 의견이 갈릴 때 한 번 | 단어가 겹치는 정도로 재는 합의 점수, 강제 결론, 한 모델로 대신한 결과 |
| [ladiossoop5star/open_magi](https://github.com/ladiossoop5star/open_magi/tree/bae85a11c74ee1c403b2a860c9b0b76688499337) | MIT | 셋에게 같은 안건을 주는 읽기 전용 조사 | 확인한 사실을 정리한 뒤 재판정 | 훅, 상태 파일, 회차별 보고서 |
| [weiting-tw/MAGI-System](https://github.com/weiting-tw/MAGI-System/tree/f18355dcabc8b69ac7a5ae3eaaa78da93bab94c2) | MIT | 찬성, 반대, 기권의 구분 | 거부권 대신 표로 정할 수 없는 조건 | 여러 공급자와 MCP 강제 |
| [float1122/magi-system](https://github.com/float1122/magi-system/tree/74d11176b10a4c4523a98d7ee70a7304a679e436) | MIT | 쓸 수 없는 답을 표에서 빼기 | 자리별 상태 표시 | 고정 인격, 10-20개 중첩 위임 |

[hirakujira/MAGI-System](https://github.com/hirakujira/MAGI-System/tree/b895eb6be5fd496ae896c578343fbb4b46147382), [TomaszRewak/MAGI](https://github.com/TomaszRewak/MAGI/tree/98a4d0184b1b0013e2216689c770127b6aff2efc), [lordpba/AI_Magi](https://github.com/lordpba/AI_Magi/tree/e081f605a056d2836e7478735bde5c44758acde0)는 커밋과 라이선스 유무만 확인했습니다. 웹 화면과 별도 실행 환경이 필요한 방식이라 구현은 읽지 않았고 가져온 것도 없습니다.

[Superpowers의 병렬 위임](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/dispatching-parallel-agents/SKILL.md)에서는 대화 이력을 넘기지 않고 필요한 맥락만 만들어 동시에 맡기는 원칙이 같습니다(`keep`). 서로 다른 문제를 나눠 맡기는 대신 같은 안건을 다른 관점으로 맡깁니다(`adapt`).

## 다시 검토할 조건

본보기를 따라 쓴 보고에서 테두리가 되풀이해 어긋나면 틀만 그리는 작은 도우미를 다시 검토합니다.
