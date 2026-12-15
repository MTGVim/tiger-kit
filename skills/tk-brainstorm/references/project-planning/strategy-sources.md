<a id="source-dispositions"></a>
# 출처별 처리 판단

<a id="pinned-evidence"></a>
## 고정된 근거

주 출처는 [phuryn/pm-skills](https://github.com/phuryn/pm-skills/tree/8607e3b077817f89bf4a9b623246219734ac3be0)입니다.
다음 위치에서 구현과 포함된 논거를 읽었습니다.

- `pm-execution/skills/outcome-roadmap/SKILL.md`
- `pm-product-discovery/skills/opportunity-solution-tree/SKILL.md`
- `pm-product-discovery/skills/prioritize-features/SKILL.md`

보충 출처는 [mattpocock/skills wayfinder](https://github.com/mattpocock/skills/blob/c55ee46073ed923f86ce59a5eb3b6d895095d1b7/skills/engineering/wayfinder/SKILL.md)입니다.
이 정확한 절차에 대한 upstream 동작 평가는 검증되지 않았습니다. 저장소 구조 테스트는 인터뷰 품질을 입증하지 않습니다. TigerKit은 자체 동작 사례를 제공합니다.

| 처리 판단 | 요소 | TigerKit 결정 |
| --- | --- | --- |
| keep | 기능 목록보다 결과를 중심에 둡니다. | 각 마일스톤에는 수혜자와 관련된 결과와 완료 근거가 필요합니다. |
| adapt | 결과·기회·해결책·실험을 분리합니다. | 필수 트리 깊이나 개수 없이 관련 대안과 한정된 조사를 사용합니다. |
| adapt | 영향, 노력, 위험과 전략적 정합성을 고려합니다. | 권한, 역량, 의존성과 운영 부담을 포함합니다. 수치 근거가 없으면 정성적으로 판단합니다. |
| adapt | Wayfinder의 미지정 범위와 제외 범위를 구분합니다. | 조건부 후속 단계를 제외된 작업과 별도로 보존합니다. |
| omit | 분기별 기간, 고정 해결책 개수·상위 5개 개수를 생략합니다. | 기한 없음과 부족한 근거도 유효합니다. 정밀성을 꾸며 내지 않습니다. |
| omit | tracker map, 배정, 조사 전달과 런타임을 생략합니다. | 로드맵 작성은 작업 실행이나 이슈 발행이 아닙니다. |

<a id="existing-owners-and-distinct-gap"></a>
## 통합 이후 소유권

이 기록은 폐기된 `tk-roadmap`의 역사적 출처와 적용 판단을 보존합니다. 현재 [전략 수립 기준](strategy-planning.md)을 필요할 때 읽습니다. `tk-brainstorm`은 프로젝트 방향·목표·우선순위와 마일스톤 대안을 대화로 검토하고, `tk-research`는 외부 대안을 조사하며, 구체적인 제품 기능·사용자 경험 결정도 `tk-brainstorm`이 다루고, `tk-develop`은 승인된 저장소 구현을 수행합니다. 독립적인 로드맵 인터뷰·저장소 없는 비기술 계획 전담 스킬·공통 실행기는 제공하지 않습니다.

출처 예시는 보편적인 도메인 규칙이 아닙니다. 이전 스킬에서 재사용한 전략 기준의 고지는 [upstream 라이선스](../../THIRD_PARTY_NOTICES.txt)와 [TigerKit 고지](LICENSE.txt)에 보존합니다.
