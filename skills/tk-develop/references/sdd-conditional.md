# SDD 조건부 절차

`sdd.md`에서 해당 조건이 성립할 때만 읽습니다.

<a id="wide-migration"></a>
## Wide migration 분할

안전하다면 `Wide migration`을 `expand → migrate batch(es) → contract`로 나누고 마이그레이션 배치 크기를 `blast radius`와 검증 가능성에 맞춥니다. 모든 단계를 `green`으로 유지합니다. 독립적인 `green`이 구조적으로 불가능할 때만 `Seed`에 통합과 최종 검증 경계를 명시합니다. 이를 일반적인 예외로 만들지 않습니다.

<a id="runtime-baseline"></a>
## 런타임 기준선

승인된 런타임 검증 계획에 편집 전 기준선이 필요하면 첫 Unit 구현 전에 계획된 검증자(`tk-verify`)를 호출합니다. 성공한 기준선 결과는 `phase: baseline`, `baseline_capture: Pass`, `verification_complete: false`, `resume_parent: required`, 실행·재현 식별 정보와 `next_required`를 담아야 합니다. 재개와 중단은 [계속 진행](continuation.md)을 따릅니다. 이는 완료된 Unit이나 완료된 SDD 결과가 아닙니다.
