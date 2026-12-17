<a id="provenance"></a>
# 출처 기록

아래는 도입 당시의 출처·적응 결정 이력입니다. 과거 HTML 기본값을 현행 의무로 사용하지 않습니다. 현재 출력·완료 계약은 `SKILL.md`가 소유하며 기본은 대화, HTML·시각자료는 요청한 산출물 분기입니다.

upstream 증류를 위한 유지보수 기록이며, 스킬의 읽기 경로에 포함되지 않습니다.

## clear-writing.md

- `docwriter-org/plain-writing-skill`, `f0d3630983ac7a82aa580f1c1509d72df739ee12`: 관련 배경, 구체적인 주어, 일관된 설명과 용어를 참고합니다. 규칙 3과 15는 한국어의 내용 없는 강조 및 가운뎃점 요구 사항에도 참고했습니다. 관련 없는 서식 금지를 가져오지 않고, 근거 있는 구체성과 보호 대상 리터럴에 맞게 조정합니다.
- `hjongc/humanizer-kr`, `a1a7069a32f669afe4b10e35e9522ff504a13263`: 독자·문체 적합성, 맥락에 맞는 편집, 절제된 주장과 내부 자연스러움 검토를 참고합니다.
- `snflkd/fluent-korean`, `ce8683f0eba8cddb91de4dcd151425ff73e60498`: 한국어 문장 성분, 조사·어미, 정확한 어휘와 리터럴 표현의 경계를 참고합니다. 이는 근거와 예시를 갖춘 선택적 조정이며, upstream의 전역 출력 스타일을 대체하지 않습니다.

- `evergreentree97/K-Humanizer`, `324435d561ba48d53de6b7d3fb3dd72cf77030dc`: 관계를 지어내지 않으면서 유용한 문단 연결을 보존합니다.
- `epoko77-ai/im-not-ai`, `9747f036cdc28a1a8aea4dc71fef1f7846eb96f7`: 맥락에 따른 강도, 밀도에 따른 선택적 편집, 새로운 문체 결함 방지와 경험적 근거가 추정 패턴에 어긋날 때의 보수적 수정을 참고합니다. 분류 체계, 작성자 판정과 수치 임계값은 가져오지 않습니다.

- `conorbronsdon/avoid-ai-writing`, `c4783463cf019a8943364c1ef5f80e0a4c8bff94`: 수정 후보에서 근거 있는 수정까지의 범위, 영향받지 않은 구절의 보존과 수정이 없는 유효한 결과를 참고합니다. 탐지기, 분류 체계, 검토 횟수 예산이나 공개 감사 기록은 가져오지 않습니다.

- `conorbronsdon/avoid-ai-writing`, `5dd2e4ab72b9e0b7e125e5cb592af87033da4fda`(`9b8d030ce5c846af9520a4f6e5eb7d3b8d80ff43`과 비교): 기계적 보존과 의미 보존의 분리, 동등한 수치 표기와 미완료 검증의 정직한 보고를 참고합니다. 두 번의 내부 검토와 하나의 최종 결과를 유지하고, 이러한 보호 장치만 조정합니다. upstream 검증기, 탐지기, 인수인계 봉투 형식, 수정 예산과 공개 검증 보고서는 제외합니다.

스타일 예시의 사실적 경계는 `addyosmani/clarity`,
`e27ceeff60368cf6966b4ea00a5b9b36418ee9a0`의 `SKILL.md`, `references/edit.md`와
`evals/cases.json`(`voice_sample_controls_style_not_facts`)도 참고합니다. 진실 보존을 유지하고,
표현에만 예시를 사용하도록 조정하며, 공동 집필, 탐지기와 공개 검토 보고서는 제외합니다.
프로젝트 친숙도는 기존 독자·맥락 계약을 독립적으로 확장한 것이며,
검증된 upstream 프로젝트 친숙도 규칙이 있다는 주장이 아닙니다.

원본 MIT 고지는 호출 패키지의 `THIRD_PARTY_NOTICES.txt`에 있습니다.

평가적 강도와 확실성의 구분은 `dotoricode/korean-humanizer`, `4fc566b7d7ded76887f7a85c0886e44796e5e38c`(`references/ko-ai-signals.md`와 기본 스킬 QA)를 참고합니다. 양보 표현 보존은 `conorbronsdon/avoid-ai-writing`, `bdeb726580634868b254972d8eab1a9340d9db16`(`FALSE_CONCESSION`, PR #359와 해당 fixture)을 참고합니다. 의미 보존과 과잉 교정을 금지해야 하는 사례를 조정하고, 탐지기 정규식, 분류 체계, 출력 템플릿과 런타임 도구는 제외합니다.

주장과 근거의 결합은 `AIScientists-Dev/academic-humanizer`,
`94b88b23703bed7df507acae7d6d5876209a0cdf`도 참고합니다. 근거 추가, 학술 분류 체계와 발표 매체 규칙은 제외합니다.

의미 있는 양태 표현은 `epoko77-ai/im-not-ai`,
`92b2936956d65d62ff4b19b75cccad8e3429bf43`도 참고합니다. A-10/G-2와 그 수정 이력은 반복되더라도 주장 강도를 보존해야 한다는 근거가 됩니다. 장르 전반에 의미적 동등성을 적용합니다. 특정 분야에만 해당하는 예외, 고정 반복 임계값, 완곡 표현 사전, 표지 개수와 런타임 복원은 제외합니다.

다시 쓰기에만 한정하는 범위는 `dotoricode/korean-humanizer`, `93580567d4c965024e5b9eb1fb96ace3e7b45907`(`SKILL.md`, PR #6과 패키지 스킬 QA)를 참고합니다. 명시적으로 요청된 조언은 보존하면서 편집 전용 경계를 조정합니다. 고정 출력 절과 배포·런타임 도구는 제외합니다.

## html-output.md

동적 그림 출처 기록(2026-10-05): `nicobailon/visual-explainer`의
`5846f5aef34a23c8fea389d2f23ce56224cbf840`, `plugins/visual-explainer/SKILL.md`,
해당 패키지의 `references/diagrams.md`(Live figure)와 `templates/page.html`입니다.
가벼운 상호작용과 읽을 수 있는 정적 상태를 유지합니다. 공유 순수 모델
계산, 작은 컨트롤, 검증된 기본값과 단순화된 모델의 공개를 조정합니다.
upstream 템플릿, 외부 의존성, 강제적인 그림 우선 표현과
자동 열기는 제외합니다. 별도의 upstream 동작 평가와 런타임 효과는
미검증 상태입니다. 호출 패키지의 `THIRD_PARTY_NOTICES.txt`에 MIT 고지를 보존합니다.

## interactive-examples.md

출처는 동작에 참고합니다. 출처의 런타임과 스타일 지침은 의존성이나 권한이 아닙니다.

- 동적 그림 선택(issue #460): `nicobailon/visual-explainer`의
  `5f378868e0ea745a6284b51e710c390f0c76f72c`, `plugins/visual-explainer/SKILL.md`
  (그림 선택), `references/motion.md`(Live figure), `eval/`의 방법론,
  프롬프트와 판정기를 다시 확인했습니다. 매개변수에 따른 결과를 유지하고, 선택 예시를
  기존 정적·단계별 진행 경계에 맞게 조정합니다. 공유 계산, 작은 컨트롤,
  가정과 정적 대체 경로는 이미 `../../html/references/html-output.md`와 기존
  평가가 담당합니다. 이를 중복 작성하지 않습니다. 도구 모음, 렌더러, 템플릿과 그림 우선
  기본값은 제외합니다. 동적 그림에 특화된 upstream 동작 평가나 효과 결과는
  찾지 못했습니다. upstream 런타임 효과는 재현하지 않았습니다. 기존 MIT 고지를 적용합니다.

- `Unclecheng-li/AI_Animation`, `skills/flowchart/SKILL.md`, revision `22ce6df3754c3d914caee78e59b24903191f01bc`: 사용자가 제어하는 단계 진행과 일시정지·초기화를 갖춘 재생을 유지합니다. 움직임은 설명용 전이와 처음에 일시정지된 상태에 맞게 조정합니다. 필수 연속 애니메이션, 장면·행 할당량, CDN 글꼴과 고정 시각 스타일은 제외합니다.
- `CopilotKit/OpenGenerativeUI`, `apps/agent/skills/advanced-visualization/SKILL.md`, revision `457e60cdf7f63fb78004486e1dc7ba753194696d`, 8~9부: 직접 조작, 자체로 이해할 수 있는 시각 요소와 색상에만 의존하지 않는 단서를 유지합니다. 콘텐츠에 따른 시각화 선택을 완전한 초기화와 눈에 보이는 인과 차이가 있는 오프라인 설명에 맞게 조정합니다. sandbox·도구 계약, 호스트 브리지, 외부 라이브러리와 위젯 전용 설명 규칙은 제외합니다.

출처의 메커니즘과 설계 근거를 확인했습니다. 로컬 산출물 비교는 예시 수준의 근거이며, 일반적인 upstream 성능 주장이 아닙니다. 전체 호스트 런타임과 영상 백엔드 효과는 이 계약의 범위 밖입니다.

<a id="document-navigation-2026-10-07"></a>
## 문서 탐색(2026-10-07)

`EveryInc/compound-engineering-plugin@142dbabc23c86884f2e353502eb20a5fdd2a6d3d`의
`skills/ce-ideate/references/html-rendering.md`(탐색·독립형 불변 조건)와
`docs/plans/2026-05-11-001-feat-output-html-mode-plan.md`(단일 파일과 패키지 로컬
복사의 근거)를 검토했습니다. 의미 단위의 절, 고정·간결한 기본 탐색, 해시와 details를 조정합니다.
원본 템플릿·스타일, CDN 글꼴, 기본 추적 commit과 오케스트레이션은 제외합니다. 런타임
효과는 재현하지 않았습니다. 현재 정본 계약은 `tk-explain/references/html/references/html-output.md`입니다.
소비자는 해당 설치된 담당 스킬을 읽으며, MIT 고지는 이 패키지의 `THIRD_PARTY_NOTICES.txt`에 유지합니다.

<a id="html-quality-extension-2026-10-07"></a>
## HTML 품질 확장(2026-10-07)

제공된 반복 산출물 제안과 TigerKit 기준판 `56c8a50603bd1649465a74b2e8af373a0e51a8a9`에서
명시적인 재사용 의도와 확인 가능한 계약·템플릿의 빈틈을 파악할 수 있습니다. 오프라인 읽기와
해시 탐색을 유지합니다. 중립적인 QA 테마 구조와 프로젝트 전체 투영을 조정합니다. 특정 분야 전용
스크립트와 원시 세션 세부 내용은 제외합니다. 보고된 독점 `dataviz` 번들은 참조 전용이며,
어떤 문구, 코드, 팔레트나 검증 스크립트도 포함하지 않습니다. 배포·라이선스와 upstream
동작은 여기서 독립적으로 검증하지 않았습니다. 일반 차트 규칙과 중립 토큰은
독립적으로 작성했습니다. 런타임·제공자 관찰은 조건부이며 호환성 주장이 아닙니다.

<a id="verification-outcome-structure-2026-10-13"></a>
## 검증 결과 구조(2026-10-13)

확인한 보고서 생성 사례와 명시적인 재사용 출력 요청에서 빈틈이 드러났습니다.
최종 상태 주입이 정적 검사 성공과 화면 검증 불가를 하나의 일반
문단으로 합쳤습니다. 2026-10-13에 조회한 W3C WAI [콘텐츠 구조](https://www.w3.org/WAI/tutorials/page-structure/content/)는
관련 정보를 의미 있는 문단과 별도 목록 항목으로 구성하도록 뒷받침합니다.
의미적 그룹화를 유지합니다. 독립적으로 작성한 굵은 검사 라벨과 문서 하단 요약을
사용자의 훑어읽기 요구에 맞게 조정합니다. upstream 예시 콘텐츠, 스타일과 런타임 장치는 제외합니다. WAI
지침 자체가 굵은 라벨이나 요약 위치를 의무화하지는 않습니다. 템플릿 마크업과 변경
검사는 구조적 보호만 확인하며, 브라우저 렌더링이나 모델 준수율을 입증하지 않습니다.

<a id="content-only-document-assembly-2026-10-25"></a>
## 콘텐츠만 작성하는 문서 조립(2026-10-25)

당시 최신 `nicobailon/visual-explainer@5f378868e0ea745a6284b51e710c390f0c76f72c`의
`plugins/visual-explainer/SKILL.md`, `templates/page.html`과 `eval/README.md`를 검토했습니다. 또한
`mattpocock/skills@5beb35b040e3de97e54fa9e386d7e42d15c295c2`의
`skills/productivity/teach/SKILL.md`(Assets와 범위가 정해진 수업)를 검토했습니다. 구현과
포함된 설계 근거는 로컬 자산 주입, 재사용과 작은 원본 수정을 지향합니다.
visual-explainer 평가는 정확성과 토큰 사용을 구별합니다. upstream 런타임과
종단 간 소요 시간은 재현하지 않았습니다.

- **유지:** 공통 표현의 로컬 삽입, 재사용 가능한 의미 컴포넌트와 원본 수정을 유지합니다.
- **조정:** 기존 오프라인 HTML, 설정, 내보내기와 브라우저 검증 계약 아래에서
  독립적으로 작성한 stdlib 빌더와 셸을 사용하도록 조정합니다. 새로 만드는 일반적인
  설명·수업 문서에만 이를 기본값으로 둡니다. 유지되는 생성기와 특수 인터페이스는 담당자를 유지합니다.
- **제외:** 원본 도구 모음·코드·템플릿, 외부 글꼴·CDN, 자동 브라우저 열기,
  그림 우선·산문 할당량, 추가 Markdown, 소비자 런타임과 렌더링 검사 면제를 제외합니다.

TigerKit에 빠져 있던 것은 실행 가능한 셸 조립이었습니다. 이미 CSS/JS와 탐색
마크업 지침을 제공했지만, 에이전트는 여전히 그 마크업을 구성하고 자산을 인라인으로 넣어야 했습니다.
작성해야 하는 마크업의 감소는 관찰 가능한 메커니즘이며, 종단 간 속도 주장이 아닙니다.
현재 사용자 요청은 한 단계 HTML과 콘텐츠·검증 품질을 명시적으로 보존합니다.

<a id="independent-artifact-review-and-recognitionaction-coverage-2026-10-26"></a>
## 독립 산출물 검토와 인식·행동 범위(2026-10-26)

당시 최신 `mattpocock/skills@5beb35b040e3de97e54fa9e386d7e42d15c295c2`
(`skills/productivity/teach/SKILL.md`를 맥락에 유지하고 주 정체성을 재확인했습니다)와
`obra/superpowers@2ce8aa15d05bd57213e6f746f953aafb7ded7a8b`
(`skills/requesting-code-review/SKILL.md`, `code-reviewer.md`)를 검토했습니다. 후자의 구현과
설계 근거는 진행 전에 새로운 검토자 맥락, 확인한 근거, 심각도와 수정을
사용합니다. 별도의 upstream 콘텐츠 검토 평가는 확인하지 못했습니다. tests/README.md
조회가 불가능했고 upstream 런타임·학습 효과는 재현하지 않았습니다.

- **유지:** 범위가 정해진 교육 목표, 완전한 풀이 자료와 근거 기반 독립 검토를 유지합니다.
- **조정:** 현재의 명시적 사용자 작업 절차를 한 명의 읽기 전용 반대 관점 콘텐츠 검토자,
  현재 산출물의 정체성, 목표를 막는 누락, 수정·재검토와 실행 불가의 정직한 보고에 맞게
  조정합니다. 인식에 필요한 입력, 공간상의 행위자·경로와 답 공개 전의 정확한 질문 상태를 가르칩니다.
- **제외:** 코드 검토·merge 판정, Git 범위 템플릿, 검토자 맥락으로 제공하는 작성자 평가,
  오케스트레이션 런타임, 새 스킬, 연쇄 검토자, 문체 할당량과 숙달 추론은 제외합니다.

기존의 인과 설명문, 공간 배치 범위, 검증기 사전 점검과 인라인 참조는 이미
존재하며 유지합니다. 이제 설명·수업 제작의 브라우저 검사에는 명시적인 사용자 범위가
필요합니다. 별도로 요청된 검사는 기존 제공자·근거·안전 계약을 유지합니다.
다른 HTML 담당자는 범위가 정해진 UI 검사를 유지합니다. 출처 검사와 콘텐츠 검토는 여전히 필수입니다.
지침과 fixture는 독립적으로 작성했으며, 원본 코드·템플릿을 복사하지 않습니다.

<a id="reader-formatting-and-bounded-figures-2026-10-26"></a>
## 독자용 서식과 경계가 있는 그림(2026-10-26)

원래의 독자용 서식 번들은 한 설명에 대한 반복 피드백과
수동 `applied-once` 결과를 기록합니다. 이후 제공된 비교에서는 독자가
첫 스킬 실행본보다 대조본을 선호했다고 보고했습니다. 수정 실행본은 맥락, 초반 그림과 확인 문제를 복원했지만,
독자 비교는 아직 진행 전입니다. 단축이 원인이라는 설명은 근거 있는 가설이며,
원인을 분리한 인과 결과가 아닙니다. `applied-once`를 유지합니다. 이 근거를 `field-tested`로 격상하지 않습니다.
그리드 넘침 가설은 너비 360px의 넓은 SVG 기준본·재현으로 별도 확인했습니다.
어느 결과도 독자의 이해나 종단 간 속도를 입증하지 않습니다.

GitHub Docs의 `Troubleshooting content type`과 `LICENSE`를
`github/docs@564868161b9cd8bb75f789079690fb44a4a5149d`에서 검토했습니다
(`content/contributing/style-guide-and-content-model/troubleshooting-content-type.md`,
CC BY 4.0, https://creativecommons.org/licenses/by/4.0/). GitHub의 콘텐츠는
알려진 문제와 더 넓은 문제 해결을 구별하며 범주 기반 제목을 제공합니다. 네 가지
한국어 보조 절 분류는 제공된 제안을 독립적으로 조정한 것이며,
GitHub의 의무 사항이 아닙니다. upstream 문구, 구현이나 템플릿을 복사하지 않습니다.
별도의 upstream 평가는 확인하지 못했습니다.

- **유지:** 구체적인 인과 설명, 독립 콘텐츠 검토, 필요할 때의 정확한 식별자,
  공개 출처 기록, 필수 경고·검증 구조와 오프라인 출력을 유지합니다.
- **조정:** 드문 강조, 문장 나누기, 범주 제목, 눈에 보이는 그림 경계,
  단일 담당자의 설치된 참조, 안전한 그리드 축소와 두 개의 논리적 참조 행을 조정합니다.
  짧게 만드는 대상은 문장입니다. 필요한 상황, 초반 그림, 인과 단계, 선택한
  요약·확인 문제와 정확한 비교값은 유지합니다. 메커니즘보다 동기를 제공하는 상황을 먼저 두고,
  읽기 순서상 주요 그림을 가까이 배치합니다. 반응형 배치와 선택적 확인 문제를 보존합니다.
  이는 이전의 한 줄 참조 기본값을 재검토한 것이며, 자연스러운 여러 줄 줄바꿈은 유지합니다.
  바로 붙는 인용은 정확히 어느 절·주장을 뒷받침하는지 식별할 수 있을 때만 줄일 수 있습니다.
  연구의 검사기 소유 인용·역링크 범위는 바뀌지 않습니다.
- **제외:** 복사한 비공개 예시, 물리적으로 두 줄이라는 엄격한 제한, 표 안의 코드 전면 금지,
  불확실한 외부 라이선스 주장, 광범위한 글쓰기 규칙 중복과 새 문서 런타임을 제외합니다.
  당시 필수 요약 상자와 더 엄격한 첫 문장 규칙은 미검증 제안이었습니다.
  그 단일 비교만으로 이러한 기본값을 추가하지 않았습니다.

2026-11-03 정책 제안 설명의 추가 사례로 위 결정을 부분 재검토했습니다. 사용자 보고에 따르면
한국어 약 280자·세 문장인 Answer가 finalize를 통과했지만 현황·권고·서로 다른 결정이 섞여
독자가 권고를 늦게 발견했습니다. 권고를 먼저 두고 채택·보완·보류를 분리한 뒤 수용되었다는
단일 사례이며 독자 이해의 일반적인 개선이나 인과 효과는 입증하지 않습니다. 고정한 archify
`a4065941f12be7967436261d9934784e381d423c`의 authoring이 결론 문단과 최대 네 개 이유를 구분하는
계약 안에서, 결론의 순서·분량만 기존 작성자 검사에 추가합니다. 한국어 세 문장·약 150자는 잠정
재검토 기준이며 필수 요약 상자·보편적인 첫 문장 형식·별도 한국어 다듬기 리뷰는 도입하지 않습니다.
긴 결정 세부는 이유 목록이나 표 패널로 옮기고 짧은 기존 개념 결론은 보존합니다. 원고에서 고쳐
재생성하며 렌더러의 단일 문단 구조나 reader-formatting의 반복 Label 접두사 제외 규칙은 바꾸지 않습니다.

여기서 검증한 것은 위의 GitHub 1차 문서와 라이선스뿐입니다. 번들은 Google
Cloud, Red Hat, Oracle과 Splunk도 개념적 영향으로 명시하지만, 해당 페이지, 정확한 판본과
라이선스는 이번 변경에서 검증하지 않았으며 어떤 콘텐츠도 포함하지 않습니다.

<a id="shared-reader-corrections-2026-10-26"></a>
## 공통 독자 인터페이스 수정(2026-10-26)

제공된 HTML 산출물 제안과 참조 구현은 명시적인 재사용
작업 절차이며, 일반화 전에 한 번 적용했다고 보고되었습니다. 일반화된 브라우저 동작은
미검증 상태였습니다. TigerKit `ec09ba42`와 비교하여 원문 보존, 오프라인
내보내기와 패키지 로컬 사본을 유지합니다. 코드 헤더, 로컬 공유 보호 장치, 선택적 미리보기와
취소 가능한 도착 단서를 조정합니다. 특정 분야 전용 CSS, 무조건적인 공유 제거와 줄바꿈
제거는 제외합니다. 밀도와 강조는 기존 독자용 서식 지침이 담당하므로 그 담당 영역을 확장합니다.

2026-10-26에 확인한 디자인 출처는 `anthropics/skills`,
`skills/frontend-design/SKILL.md`, 콘텐츠 blob `a5333457c414d20d625f307df945842c0952ecc3`;
<https://impeccable.style/slop/>; <https://vercel.com/design/guidelines>입니다.
독립적으로 작성한 문구와 코드로 의미적 강조와 접근성 있는 아이콘·상태 동작을
조정합니다. 페이지 템플릿, 시각 브랜딩, 글꼴, 오케스트레이터와 필수
스타일 검토는 제외합니다. Impeccable 원본 경로 조회는 404를 반환하여 공개 카탈로그를
대신 읽었습니다. 원본 런타임이나 동작 평가를 실행하지 않았습니다. 사용자
수정 횟수, 이해도 또는 토큰 비용이 측정상 개선되었다고 주장하지 않습니다. 과거 로컬 회귀 검사는 Git 이력의
`cbd9b064:evals/changes/html-reader-corrections.md`에 기록되어 있습니다. 저장소 평가 프레임워크는 폐지되었습니다.

<a id="repeated-link-return-navigation-2026-10-26"></a>
## 반복 링크의 복귀 탐색(2026-10-26)

반복 링크가 모호하다는 사용자 보고를 TigerKit `096ce0bc` 및
MediaWiki Help:Cite의 revision `8659984`, “Multiple uses of the same footnote”와
“Set references to use ^ and letters”와 비교했습니다.
<https://www.mediawiki.org/w/index.php?title=Help:Cite&oldid=8659984>.
서로 구별되는 기본 복귀 앵커를 유지합니다. 링크 양 끝에 출현 라벨을 적용하고,
인용에는 source.occurrence를, 용어에는 대상별 번호를 사용하도록 조정합니다. 일시적인
최근 출발점 표시는 독립적으로 작성한 TigerKit 확장입니다. 위키 문법,
런타임, 템플릿, 스킨과 소스 코드는 제외합니다. upstream 런타임·평가는 실행하지 않았으며
NamuWiki 동작도 주장하지 않습니다. 상호작용 근거는 로컬 브라우저 회귀 검사가 담당합니다.

<a id="standalone-looping-svg-2026-10-28"></a>
## 독립형 반복 재생 SVG(2026-10-28)

`praveenvijayan/animdiagram@a8edca75f041ebb75c74ac9d3b3fbec3b9cd5486`의
`SKILL.md`, `scripts/timeline.py`, `scripts/check.py`와 README를 비교했습니다. 공통 인과 시계,
움직이는 패킷 없이도 전달되는 정적 의미와 움직임 감소 대체 경로를 유지합니다. 이를 기존
설명 담당자의 명시적 SVG 분기에 맞게 조정하고, 독립적으로 작성한 작은 stdlib 장면 컴파일러를 사용합니다.
원본 스타일 시스템, 스킨, 자동 브라우저 미리보기, MP4 내보내기, 추가 호출과 런타임은 제외합니다.
원본은 MIT이며 소스 코드, SVG 자산이나 지침 블록을 복사하지 않았습니다. Python·장면 테스트는
브라우저 애니메이션 및 GitHub 삽입과 별개입니다. 실행하지 않은 검사는 미검증 상태로 유지합니다.

<a id="archify-consolidation"></a>
## Archify 통합

외부 `tt-a1i/archify` 3.2.0의 explainer 계약을
`d6059331abbddb49bca380ff46dca8ce33158b04`에서 검증한 대로 사용합니다. 런타임을 vendoring하지 않습니다. 결론 우선
배치, 내장 다이어그램, 영역 안에 들어가는 이미지와 finalize 관문을 유지합니다. 근거·검토 범위와
장면 PNG 변환을 조정하고, 자동 업데이트와 별도의 한국어 문장 다듬기 단계는 제외합니다.
호환성과 알려진 한계는 [기존 Archify 산출물](../../html/references/feedback-studio.md#selected-archify-branch)을 확인합니다.
유지한 [변경 출처 기록](../../../../tk-ask-repo/references/change-provenance.md)과 [교육 출처 기록](../../../../tk-writing/references/teaching-provenance.md)은
이전 설계 출처를 기록합니다. 이는 출처 기록이며 현재 런타임 지침이 아닙니다.

<a id="archify-only-document-routing-2026-10-28"></a>
## Archify 전용 문서 경로 선택(2026-10-28)

새로 확인한 원본은 여전히 `tt-a1i/archify@d6059331abbddb49bca380ff46dca8ce33158b04`
(3.2.0)입니다. 기존 문서 경로를 제거하기 전에 릴리즈 manifest, SKILL.md, explainer 작성·viewer-runtime
계약, explainer 렌더러와 CLI·패키징 테스트를
확인했습니다. 기본 안내 단계, 노드·경로 탐색, 출처 결합과 오프라인 finalize
관문을 유지합니다. 설명과 연구 출력 모두에 `tk-writing`의 공통 렌더러·장면 도우미를
사용합니다. 자동 설치, vendoring한 런타임과 사용자 정의 스크립트 주입은 제외합니다. 임의의
매개변수 기반 시뮬레이션은 이 버전의 explainer 문법에 포함되지 않습니다. 정적 그림이 이를 구현한다고
주장하지 말고 요청된 동작을 미충족 상태로 보존합니다. 특수
QA·갤러리·prototype·질문 인터페이스와 기존 사용자 산출물은 각 담당자를 유지합니다.
이전의 공통 셸 출처 기록은 이력이며, 새 설명·보고서 렌더링 경로가 아닙니다.


<a id="specialized-html-appearance-2026-10-28"></a>
## 특수 HTML 외관(2026-10-28)

`tt-a1i/archify@d6059331abbddb49bca380ff46dca8ce33158b04`의
`archify/explainer/reader.css`를 렌더러 및 CLI·패키징 테스트와 함께 검토했습니다.
각 QA, 블라인드 비교, prototype과 질문 인터페이스의 자체 구조와
상호작용·저장 계약을 유지합니다. 공통 테마에 중립적인 표면, 타이포그래피 위계, 은은한
카드 입체감, 제한된 간격과 접근성 있는 선택 컨트롤을 조정하여 적용합니다.
문서 탐색, upstream 코드 복사, 외부 글꼴과 런타임 교체는 제외합니다.
모든 블라인드 후보에 동일한 스타일을 적용합니다. 이는 시각적 조정이며,
특수 인터페이스가 archify를 사용하거나 사용성이 독립적으로 입증되었다는 주장이 아닙니다.

<a id="destination-specific-summary-images-2026-10-29"></a>
## 목적지별 요약 이미지(2026-10-29)

새로 확인한 upstream `tt-a1i/archify@d6059331abbddb49bca380ff46dca8ce33158b04`는
그대로입니다. explainer 작성, 산출물 선택과 CLI 전달·finalize 테스트를 검토했습니다.
명시적인 페이지에는 explainer 페이지 계약을 유지합니다. 단일 PR·이슈 인포그래픽을
요청하면 페이지 런타임을 제외합니다. 목적지별 PNG 분기는 제공된 긴 페이지와 간결한 이미지 간
사례에 근거한 TigerKit 고유의 수정이며, upstream PNG 기능이라는 주장이
아닙니다. 기존 비활성 SVG·캡처 도우미, 근거 결합과 변경
검토를 조정합니다. 새 의존성, 발행 권한과 두 번째 설명 셸은 제외합니다.

<a id="explanation-selection-and-four-principles-2026-10-30"></a>
## 설명 선택과 네 원칙(2026-10-30)

2026-10-30에 GitHub commit API로 최신 기본 브랜치 HEAD를 확정한 뒤,
증류 전에 아래의 고정 파일을 확인했습니다. 이 출처는 원칙에 참고하며
런타임 의존성이 아닙니다. 선택 참조와 평가 프롬프트는 독립적으로
작성했습니다. 원본 지침 블록, 렌더러 코드, 템플릿, 이미지나 글꼴은 포함하지 않습니다.
검토한 원본과 라이선스는 아래 표에서 확인할 수 있습니다.

| Upstream과 고정 revision | 확인한 구현과 설계 근거 | 출력을 정의하는 동작: 유지 또는 명시적 대체 | 유지·조정·제외 |
| --- | --- | --- | --- |
| [JimLiu/baoyu-skills](https://github.com/JimLiu/baoyu-skills/tree/1567581c26ec29f4216c6e6835415bf30343b0e3), `1567581c26ec29f4216c6e6835415bf30343b0e3`, MIT | `skills/baoyu-infographic/SKILL.md`(배치·스타일, 학습 목표와 백엔드 경계), 해당 스킬의 `references/analysis-framework.md`, `docs/testing.md`, 루트 `LICENSE`를 확인했습니다. | AI 생성 래스터, 구조 이후 배치×스타일·종횡비 확인, 생성 전 전체 프롬프트 보존, 코드로 그린 대체물과 텍스트 오버레이 금지를 유지합니다. 런타임 네이티브 래스터 경로를 통해 이를 유지합니다. | 정보 구조와 시각 스타일의 분리를 유지합니다. 출처에 충실한 순서를 현재 설명 근거와 렌더러에 맞게 조정합니다. 제공자 탐색은 이용 가능한 네이티브 이미지 도구에 맞게 조정합니다. 프롬프트·확인·텍스트 수정 계약은 유지합니다. 공급업체 전용 백엔드 경로 선택, EXTEND 설정, 할당량, 고정 기본 조합과 원문 그대로의 산문만 허용하는 제약은 제외합니다(정확한 데이터는 계속 보존합니다). |
| [anthropics/skills canvas-design](https://github.com/anthropics/skills/tree/ca45fc496a3436251f191354091d557da31c15b5/skills/canvas-design), `ca45fc496a3436251f191354091d557da31c15b5`, Apache-2.0 | `skills/canvas-design/SKILL.md`(철학, 위계와 영역 안에 들어가는 읽기 쉬운 텍스트), 패키지 `THIRD_PARTY_NOTICES.txt`, eval·NOTICE 탐색을 위한 저장소 트리를 확인했습니다. | 필수 텍스트가 있는 시각적 PNG/PDF 산출물로 디자인 철학을 표현합니다. 명시적으로 선택한 삽화 래스터 또는 정밀한 정적 시각 자료로 대체합니다. HTML에서 원칙만 조정한 것은 다른 출력이며, upstream의 정식 실행이 아닙니다. | 의도적인 공간 위계를 유지합니다. 필요한 설명 텍스트를 삭제하지 않고 짧은 디자인 의도로 조정합니다. 설명의 선행 요건을 삭제하지 않고 시각 산출물 경로를 조정합니다. 철학 문서 할당량, 장인정신 수사, 필수 글꼴 다운로드와 번들 글꼴은 제외합니다. |
| [OrRon/EpicInfographics](https://github.com/OrRon/EpicInfographics/tree/bf97e589df21302aacb24d9c7631393e81b9a015), `bf97e589df21302aacb24d9c7631393e81b9a015`, MIT | `skills/epic-infographics/SKILL.md`, 해당 스킬의 `references/composition.md`, `docs/PLAN.md`(구성과 수동 평가의 근거), 루트 `LICENSE`와 트리를 확인했습니다. | 독립형 HTML/CSS/SVG를 PNG로 렌더링하고 확인하며, 검사·렌더링·검토를 반복합니다. 정밀한 요약 PNG·캡처 경로로 유지합니다. AI 일러스트레이션은 명시적으로 다른 선택적 표현이며, 원래 렌더러가 아닙니다. | 의미 있는 초점 대상과 읽기 경로를 유지합니다. 적합한 경우에만 출처가 결합된 중심 장면을 조정합니다. 미니멀리즘의 전면 금지, 독자 대상 우월성 주장, 면적·유형 비율, Google Fonts, 원본 렌더러 구현(기존의 확인된 PNG 캡처로 대체합니다), 설치와 선택적 움직임 장치는 제외합니다. |
| [excalidraw/excalidraw](https://github.com/excalidraw/excalidraw/tree/e7b534668a60add7f725531f3c9abf32508c7b4e), `e7b534668a60add7f725531f3c9abf32508c7b4e`, MIT | `README.md`(손그림 편집기와 SVG 내보내기), `packages/element/src/renderElement.ts`(RoughJS canvas 그리기), `packages/excalidraw/tests/export.test.tsx`(배율, 메타데이터와 변환된 이미지 내보내기), 루트 `LICENSE`를 확인했습니다. | PNG/SVG 내보내기가 있는 편집 가능한 손그림 canvas입니다. 명시적인 독립 SVG 스케치 또는 래스터 일러스트레이션을 통해 대체 출력 선택지를 유지합니다. 실제 도구가 없으면 어느 쪽도 편집 가능한 Excalidraw canvas·내보내기가 아닙니다. | 친근한 스케치 표현을 유지합니다. 장면 기하 구조·라벨 검사 아래 독립적인 비활성 SVG로 조정합니다. RoughJS·편집기 코드, 내보내기 메타데이터, 협업, 런타임, 자산과 충실도 주장은 제외합니다. 이 표현은 Excalidraw와 대비되는 것이며, Excalidraw로 제작한 것이 아닙니다. |

평가의 한계: baoyu의 테스트 문서는 라이브러리·CLI 범위를 설명하며, 인포그래픽
이해가 입증되었다는 내용은 아닙니다. Epic의 계획은 수동 brief·렌더링 평가를 설명합니다. 고정된 트리에서
별도로 명명된 자동 평가·테스트 파일은 찾지 못했습니다. 확인한 트리에서 canvas-design 전용 평가나
NOTICE 파일도 찾지 못했습니다. Excalidraw 내보내기 테스트는 읽었지만 실행하지 않았으며,
독립적으로 작성한 스케치의 품질을 입증하지 않습니다. upstream
런타임이나 비교 효과는 어느 것도 재현하지 않았습니다. 승인된 로컬 선호 근거는
평가자 한 명과 주제 하나에 관한 것입니다. baoyu/canvas 표현은 정식 스킬
실행이 아니라 조정본이었으며, 두 예시는 내장 이미지 생성을 사용했습니다. 순위를 일반화하거나
선택한 모든 출력에 이미지 생성이 불필요하다고 주장하지 않습니다.

법적·자산 경계: 위의 루트 라이선스 세 개는 MIT입니다. canvas-design 자체 라이선스는
Apache-2.0이며 `Copyright 2026 Anthropic, PBC.`를 포함합니다. 번들 글꼴에는 별도의 OFL 고지가 있습니다.
여기서는 번들 글꼴, 스크린샷, 그림이나 제삼자 이미지를 재배포하지 않습니다. 향후 자산
재사용 시 저장소 라이선스가 모든 자산을 포괄한다고 가정하지 말고 실제 자산의 조건과 필수
출처 표시를 독립적으로 확인해야 합니다. 기존 패키지 고지는 그대로 유지합니다.
네 원칙의 설명은 선택적으로 독립 조정한 것이며, 원본 파일을 복사한 것이 아닙니다.


<a id="technique-specific-forms-and-versus-previews-2026-10-30"></a>
## 기법 고유 형식과 일대일 비교 미리보기(2026-10-30)

`tt-a1i/archify@e3920894b0f30db7d5fc7d7d4ece57b304c17015`를 새로 확인했습니다
(stable 메타데이터는 여전히 3.2.0입니다). `archify/references/explainer-authoring.md`,
`archify/explainer/inline.mjs`, `test/explainer-inline.test.mjs`와
`test/explainer-validation.test.mjs`를 확인했습니다. 작성과 검증은 의도적으로 raw HTML과
취소선을 거부합니다. 패널 구조는 explainer 계약의 일부입니다. 선택된 archify 분기에서는 결론 우선
보드, 내장 다이어그램과 finalize를 유지합니다. 명시적인 기법 형식이
독립적으로 작성한 오프라인 HTML을 사용할 수 있도록 경로 선택을 조정합니다. upstream 코드, 사용자 정의 패치,
새 의존성과 upstream 런타임 효과 주장은 제외합니다. 이번 요청에 제공된 15가지 표현 사례는
보조 사례 근거이며, 독립적으로 재현한 모델 평가가 아닙니다.
범위가 정해진 이 결정은 `tk-explain`의 이전 범용 배치 규칙을 대체합니다. 연구
페이지는 archify를 유지합니다. 공통 출처·작성자·정적 검사·정확성 의무는 두 분기 모두에 유지합니다.
블라인드 비교 미리보기는 표준 sandbox iframe을 사용하는 TigerKit 고유 코드입니다.
upstream 렌더러를 복사하지 않고 기존 중립 문구·fingerprint 계약을 재사용합니다.


<a id="output-identity-ordered-selection-and-reveal-follow-up-2026-10-30"></a>
## 출력 정체성, 순차 선택과 공개 후속 절차(2026-10-30)

새로 확인한 원본 HEAD는 여전히 위에 고정한 baoyu `1567581c`, canvas-design `ca45fc49`와 Epic
`bf97e589` 행과 일치합니다. 이전 Excalidraw 내보내기 근거도 고정된 상태로 유지합니다.
baoyu의 전체 `skills/baoyu-infographic/SKILL.md`, `references/base-prompt.md`와 분석
프레임워크, canvas-design의 출력·철학 지침과 Epic의 PNG 제작
절차를 다시 읽었습니다. 출력을 정의하는 열은 생략할 수 없습니다. 해당 동작을 유지하거나
대체 경로와 그 한계를 명시합니다. 해당 열 밖의 부수적인 장치만 제외합니다.

baoyu의 생성 래스터, 도구 호출 전 프롬프트, 정확한 데이터, 확인과 텍스트 재생성
경계를 유지합니다. Step 4를 사용자의 단계별 기법→형식→이미지 스타일·종횡비 흐름에 맞게 조정합니다.
배치를 추론하고 스타일 선택지와 함께 보여주며, 이미 명시되거나 위임된 축은 건너뜁니다.
공급업체 백엔드 경로 선택·설정만 제외합니다. 네이티브 이미지 도구 사용을 보존하며, 도구가 없으면 정직하게 실패로 처리합니다.
새 프롬프트 틀은 독립적으로 작성한 근거 제약을 사용하면서 사양·지침·콘텐츠·라벨 구조를
따릅니다. 기존 MIT 출처 표시는 `THIRD_PARTY_NOTICES.txt`에 유지합니다.
Canvas와 Epic이 모두 AI 이미지 생성기인 것은 아닙니다. 모든 원본에 래스터 백엔드가 있었다고
주장하지 말고 문서화된 시각·정적 산출물 정체성을 보존합니다. 독립
SVG는 공개된 별도 표현으로 유지하며, Excalidraw 통합 주장으로 취급하지 않습니다.

전체를 보여주는 카탈로그, 고정 ID의 축 이동과 범위가 정해진 선호 순서는
제공된 직접 선택 시험을 조정한 것이며, upstream 학습 스타일 주장이 아닙니다. 평가자 한 명과 후보 19개의
단일 PR 토너먼트로는 빠진 기법별 정체성이나 일반적인 순위를
확보할 수 없습니다. 선호 보존에는 여전히 정확히 동의받은 외부 담당자가 필요합니다.

<a id="recommend-first-and-feedback-selection-2026-11-02"></a>
## 추천 제작과 피드백 뒤 선택(2026-11-02)

이번 사용자 피드백은 위 2026-10-30의 전체 카탈로그 우선·선택 대기 결정을 요청된 산출물의
미지정 기법에 한해 대체합니다. 기법·표현·형식을 위임하지 않은 일반 설명의 기본 대화와
`tk-research`의 요청 전용 HTML 분기는 유지합니다. 사용자의 추가 명확화에 따라 선택을 `알아서`
하도록 맡긴 경우에는 파일을 제작하며, 대화만 진행을 선택지나 대체 완료로 두지 않습니다.
인자 없는 명시 호출은 설명 대상만 한 번 확인하고 나머지 표현 선택은 위임으로 처리합니다.
이미 합의한 대상으로 재개할 때는 그 확인을 반복하지 않습니다.
대화 뒤 HTML을 요청하는 사례만으로 모든 설명을 HTML로 바꿀 근거는 확보되지 않았습니다.

- **keep:** 전체 카탈로그와 고정 ID, 요청 전용 08·23·30, 기법·형식 호환성, 명시된 형식,
  래스터의 스타일·종횡비·프롬프트 보존, 근거·작성자·렌더러·정적 검사·해당 정확성 확인,
  명시적 비교 최대 5개와 폭넓은 탐색 최대 15개를 유지합니다.
- **adapt:** 기법 미지정 산출물은 적합한 추천안 하나와 호환 기본 형식으로 먼저 제작하고,
  전달 때 선택 이유와 다른 대안 두 개를 비질문 한 줄로 밝힙니다. 불만족·방식 변경 피드백 뒤에는
  서로 다른 후보 세 개로 선택을 받습니다. 전체 카탈로그는 목록을 요청한 경우에만 보여 줍니다.
  대화에서 HTML로 전환해도 유효한 같은 근거를 재사용하며 해당 제작·검사를 생략하지 않습니다.
  추천으로 선택한 실시간 상호작용에도 기존 독립 정확성 리뷰 조건을 적용합니다.
- **omit:** 일반 대화의 HTML 기본값 전환, 원인·구조 질문만으로 HTML을 함께 만드는 동작,
  기법 선택 생략을 검사 면제로 해석하는 동작, 새 런타임과 상시 평가 모음은 도입하지 않습니다.

최신 upstream은 [`JimLiu/baoyu-skills@0a27d7d40e79cfe42334e2e9130a1e41a499ca54`](https://github.com/JimLiu/baoyu-skills/tree/0a27d7d40e79cfe42334e2e9130a1e41a499ca54)의
`skills/baoyu-infographic/SKILL.md`(정보 구조·시각 스타일 분리, 네이티브 질문 도구, 래스터 확인)와
`docs/testing.md`, [`tt-a1i/archify@a4065941f12be7967436261d9934784e381d423c`](https://github.com/tt-a1i/archify/tree/a4065941f12be7967436261d9934784e381d423c)의
`archify/references/explainer-authoring.md`(근거·형태별 표현과 전달 계약)를 읽었습니다. Baoyu의 생성 전
스타일·종횡비 확인을 HTML의 기법 확인으로 확대하지 않습니다. Archify의 선택된 분기와 기존 버전·검사
계약을 유지하며, 추천으로 선택한 고유 기법 HTML도 동일한 공통 검사 계약을 사용합니다. 두 upstream의
런타임·테스트는 이번에 실행하지 않았고, 검사나 구현 코드를 복사하거나 렌더러를 업그레이드하지 않습니다.

사용자가 제공한 소수 사례는 흐름 부담과 선택 선호의 근거입니다. 단계의 무게가 참조·검사 누락을
유발했다는 가설과 새 흐름의 일반적인 효과는 검증되지 않았습니다. 유지보수 중의 좁은 전진 확인은
해당 실행의 실행 소유 근거에 남기며 전체 호스트·주제에 대한 효과로 일반화하지 않습니다.

## 원본 결론 보존과 페이지 구성 (2026-11-03)

사용자가 제공한 결함 회고와 TigerKit `647c6d76`을 대조했습니다. `keep`: 대화 기본값, 명시적 기법과 요청 전용 기법, 독립적인 HTML 렌더러 계약을 유지합니다. `adapt`: 런타임 확인 계층, 범위가 명시된 부재 주장, 속성별 현재/변경 후 비교와 영상 인계의 위험·권고 순서 대조입니다. `omit`: 확인하지 않은 운영값·담당 주체, 같은 사실의 반복과 기법 이름을 화면 제목으로 쓰는 구성입니다.
[Archify `a4065941f12be7967436261d9934784e381d423c`](https://github.com/tt-a1i/archify/tree/a4065941f12be7967436261d9934784e381d423c)의 `archify/explainer/render.mjs`에서 image 블록은 img/figcaption으로, dialog는 다이어그램용으로 렌더됨을 확인했습니다. 이미지 확대 기능을 새로 vendoring하지 않고 읽을 수 있는 전체 폭 이미지·원본 링크를 사용합니다. 이 확인은 브라우저 실행이나 외부 renderer 업데이트가 아닙니다.

## 기술 스택 맵의 표현 원칙 (2026-11-03)

[caru-ini/stack-diagram@9e90a3b286baa6eef9700ca01abb80dbf0ad1514](https://github.com/caru-ini/stack-diagram/tree/9e90a3b286baa6eef9700ca01abb80dbf0ad1514)의
`skills/stack-diagram/SKILL.md`, `references/geometry.md`, `tsx.md`, `scripts/build.py`, `fetch_icons.py`,
`render_png.py`와 `assets/template.html`을 확인했습니다. 코드·문서는 MIT이고 글꼴·로고는 별도 조건입니다.
원본 코드·문구·템플릿·에셋은 복사하지 않고 `tk-explain`의 선택형 기법으로 독립적으로 작성했습니다.

- `keep`: 기존 근거·출력 형식·정밀 PNG 도우미·정확성 검토와 일반 설명의 Archify 분기를 유지합니다.
- `adapt`: 로고·역할 카드, 확인된 그룹, 전체 카드 경계에 맞춘 선 배치와 최종 이미지 읽기를 `S 기술 스택 맵`에 한정합니다. 기본 전달물은 PNG 하나이며, 불명확한 로고는 이름으로 표시하고 제품 목록에서 연결을 추측하지 않습니다.
- `omit`: 외부 스킬 설치·실행 연동, 로고 자동 검색 체인·번들 글꼴·자동 배치 보장·새 렌더러·React 출력·갤러리 발행·두 방식의 상시 비교는 도입하지 않습니다.

같은 세 입력에서 양쪽 HTML 후보를 만들고 fresh 출력의 18개 로컬 빌드를 확인했으나 실제 브라우저
캡처와 시각 A/B는 미실행입니다. 사용자는 기술 스택 표시와 이미지 출력에 쓸 만하다고 평가한 뒤
`tk-explain` 내부 증류를 요청했습니다. 이는 이 용도의 선택적 지원 근거이며 일반적인 정확성·가독성
우월성이나 다른 독자의 선호를 입증하지 않습니다. PNG 런타임의 현재 환경 검증은 여전히 `unverified`입니다.

### 렌더링과 배치 재검토 (2026-11-08)

[caru-ini/stack-diagram@1ed53e3e9525364ae5d82e0430f2bb3f7ef4c838](https://github.com/caru-ini/stack-diagram/tree/1ed53e3e9525364ae5d82e0430f2bb3f7ef4c838)을
위 증류 기준과 비교했습니다. 추가된 두 커밋은 GCP·Azure 공식 아이콘과 vendor별 적용 범위를
다룹니다. `geometry.md`, `tsx.md`, `build.py`, `render_png.py`는 바뀌지 않았습니다.
원본도 에이전트가 좌표와 경로를 작성하며, build는 자산 내장, PNG 도우미는 HTML 캡처를 수행합니다.
로고 manifest는 출처 기록이지 모든 다운로드의 공식성·라이선스 검증이나 오프라인 캐시 보장이 아닙니다.

- `keep`: `S`의 PNG 기본값, 명시적 HTML의 같은 PNG 내장, 공식성 미확인 시 텍스트 대체,
  기존 렌더러·승인·독립 검토 계약을 유지합니다.
- `adapt`: 자산 바이트와 실행 환경 고정, 실제 카드 경계와 로고 누락 상태의 좌표 재검사,
  목적지 표시 너비의 글자 검사를 이 기법에 보강합니다. 원본 코드·템플릿·글꼴·로고는 복사하지 않습니다.
- `omit`: 자동 검색·설치·발행, 새 renderer·전용 스킬과 검증되지 않은 자동 배치 보장은 계속 제외합니다.

동일한 세 입력으로 독립 제작한 로고 없는 HTML 여섯 개를 같은 headless Chromium에서 각각 두 번
캡처했습니다. 1200×800 PNG와 600px 표시를 직접 확인했으며, 각 고정 원본의 반복 PNG 해시는
일치했습니다. 다른 카드를 지나는 선은 계측되지 않았지만 축소 시 글자 크기와 선의 식별성은
별도 시각 검사 대상입니다.

이후 승인받은 제품 로고 일곱 종을 원본 `fetch_icons.py`로 받아 양쪽에 같은 파일을 제공했습니다.
로고를 넣은 HTML 여섯 개도 같은 환경에서 각각 두 번 렌더링해 해시 일치와 연결선·이미지를
확인했습니다. 양쪽의 로고 표시 열두 곳씩은 같은 SVG 원본 바이트와 종횡비를 보존했습니다.
이 표본에서 증류본은 큰 이름·역할 카드와 분리된 연결 경로로 축소 가독성을 확보했으며,
원본 템플릿·글꼴·도우미를 실행 의존성으로 추가해야만 얻을 수 있는 렌더링 이점은 확인하지 못했습니다.
따라서 현재 `S`에는 증류본의 제작·검사 지침 보강을 선택하고 새 선택형 실행 경로는 추가하지 않습니다.

원본 Python PNG 도우미는 Playwright 모듈 부재로 실행하지 못했습니다. 이 비교는 공통 브라우저의
HTML 렌더링 근거이지 원본 고유 파이프라인의 성공·동등성 근거가 아닙니다. 로고 공급처의 기록과
표시 모양 검사는 모든 브랜드의 최신 공식 자산·사용 조건을 보증하지 않습니다. 새 배치 생성의
재현성, 사람의 블라인드 선호와 다중 클라우드 전용 아이콘의 이점도 아직 `Unverifiable`입니다.
이 제한된 세 사례를 원본 전체의 우열로 일반화하지 않으며, 후속 upstream 변경에서는 로고
수집·배치 규칙·렌더링 도우미의 실제 변경을 다시 비교합니다.

<a id="discussion-audience-and-current-finalize-2026-11-04"></a>
## 논의 상대와 이번 실행의 완료 근거

2026-11-04 사용자 회고의 문서 과잉 상세화·담당 추정·작업 중복 사례를 조건부 독자 기준으로
반영했습니다. `keep`: 설명의 근거·한정 조건과 명시적으로 요청한 구현 상세입니다.
`adapt`: 논의 문서에는 작업·고려사항·담당을 중심으로 쓰고, 미확정 권한은 제안·확인 필요로 표시합니다.
`omit`: 모든 문서에 적용하는 고정 패널 수와 개인 memory·자동 스킬 복제입니다.

`tt-a1i/archify@a4065941f12be7967436261d9934784e381d423c`의 `explainer/prepare.mjs`,
`bin/archify.mjs`, `bin/finalize.mjs`, `locales/ko.json`과 CLI·배치 검증 사례를 확인했습니다.
기본 validate와 showcase finalize의 품질 차이, finalize 준비 중 실패 뒤 이전 성공 요약 잔존,
한국어 workflow backend 범례의 `Agent 로직` 표시를 로컬 CLI로 재현했습니다. 원래 회고의 원고는
제공되지 않았으므로 같은 원고를 재현한 것은 아닙니다. `keep`: 원본·receipt·오프라인 finalize입니다.
`adapt`: 동일 품질의 사전 검사, 이번 stdout의 `ok`와 산출물 해시 대조, 명시적 범례입니다.
`omit`: 요약 파일 존재만으로 완료 판정·품질 기준 완화·TigerKit에 외부 렌더러 코드 복제입니다.

## 내용 형태별 HTML과 제작 전 선택 (2026-11-09)

사용자가 제공한 표와 목록 중심 출력 및 제작 전 선택 기회에 관한 피드백으로, 위 2026-10-28의
archify 전용 기본값과 2026-11-02의 미지정 HTML도 먼저 제작하는 결정을 재검토했습니다.
최신 HEAD를 고정한 `tt-a1i/archify@11b0d6031853bdae89eed57e7979aabbf0034097`의
`archify/references/explainer-authoring.md`(정보 형태별 표, 작업 목록, 도해),
`archify/explainer/validate.mjs`와 `test/explainer-validation.test.mjs`(raw HTML와 안전하지 않은 링크 거부,
참조와 비교 셀 검증)를 읽었습니다. 일반 HTML 경로와 제작 전 선택은 upstream의 요구가 아니라
사용자 교정에 따른 TigerKit 계약입니다. upstream 테스트는 읽었지만 실행하지 않았으며 렌더러 버전은 바꾸지 않습니다.

- `keep`: 지정된 형식과 기법, 선택한 archify의 원고와 finalize, 출처, 작성자 검사와 해당 독립 정확성 리뷰입니다.
- `adapt`: 결론에 관계나 흐름이 필요한 경우의 archify 기본값과 표, 목록, 사진 중심의 일반 HTML을 구분합니다.
  공통 `tk-writing`이 경로 선택, 미위임 HTML의 제작 전 제안과 일반 HTML의 작성 및 검사를 소유합니다.
- `omit`: 파일 확장자만으로 archify를 선택하는 동작, 선택을 위임했는데 다시 질문하는 동작,
  실패 뒤 조용한 렌더러 전환, 원본 구현이나 템플릿 복제와 새 실행 framework입니다.

지침의 분기 비교와 기존 공통 도우미 실행은 사용자 사고의 독립 재현이나 일반적인 모델 준수율 개선을 입증하지 않습니다.

## 이미지 제작의 독립 소유권 (2026-11-13)

`JimLiu/baoyu-skills@ca703c2d7c2c4399a1dc0cf82224f8551e05a96d`의
`baoyu-article-illustrator`, `baoyu-infographic`, `baoyu-comic`, `baoyu-image-gen` 구조와
현재 TigerKit의 래스터·설명·만화 계약을 비교했습니다. 원본은 정보 구조·스타일 분리,
완전한 프롬프트 보존과 페이지별 제작을 제공하지만 TigerKit의 설명 소유권을 정하지는 않습니다.

- `keep`: 설명 근거·F1~F9·기본 HTML 그림 한 장·정밀 PNG/SVG·최종 독립 리뷰와,
  이미지 도구 부재 시 설명 페이지의 명시적인 임시 SVG→PNG를 유지합니다.
- `adapt`: 래스터 제작 정본은 `tk-illustrate`로 옮기고 설명자는 근거·독자·언어·그림 위치·수량·확정
  선택·출력 목적지를 전달합니다. 단독 제작과 부모 위임의 질문을 구별하며 제작자의 준비·생성 상태를
  부모 결과에 보존합니다. 직접 설치 의존성을 선언하되 카탈로그는 사용하는 분기에서만 읽습니다.
- `omit`: 양쪽에 같은 프롬프트 틀을 유지하는 동작, 새 이미지 엔진·공통 실행기·선택적 의존성 스키마,
  제작자로부터 설명자로 향하는 역의존성과 인계 패키지를 이미지 완료로 보고하는 동작은 도입하지 않습니다.

스타일·레이아웃의 적용 범위와 고지는 제작 패키지가 소유합니다. 준비물·설치 검증만으로 이미지 품질,
토큰 절감이나 모든 호스트의 행동을 입증하지 않습니다. 실제 실행의 근거는 실행별 evidence에 기록하고,
A/B의 최종 채택은 사용자가 판단합니다. 아래 항목들은 이전 결정의 근거이며 현재 제작 소유권은 이 절을 따릅니다.

## 짧은 설명 페이지와 한국어 기본 경로 (2026-11-12)

수정 전에 고정한 `JimLiu/baoyu-skills@ca703c2d7c2c4399a1dc0cf82224f8551e05a96d`의
`skills/baoyu-infographic/SKILL.md`, `references/base-prompt.md`, `docs/testing.md`와
`tt-a1i/archify@7e45f36c66de1254d5ad6ba1d878f6499ea269fd`의 `archify/SKILL.md`,
`archify/references/explainer-authoring.md`, `test/explainer-validation.test.mjs`,
`test/finalize.test.mjs`를 읽었습니다. baoyu는 생성 래스터·프롬프트 보존·텍스트 덧칠 금지와
별도의 확인 정책을 두고, archify는 결론 우선 보드와 질문형 패널 제목을 권장합니다.
이 정책을 전부 TigerKit 기본값으로 복제하지 않습니다.

- `keep`: 일반 대화 파일 미제작, 명시적 기법·형식, 출처와 한정 조건, 실제 래스터 생성 정체성,
  프롬프트 보존·픽셀 확인·텍스트 재생성, 선택된 archify의 원고·finalize와 원본·receipt 보존입니다.
- `adapt`: 사용자 피드백 #3–6·#8·#10에 따라 요청된 페이지는 결론·그림 한 장·부연 2~4줄·접이식 근거로,
  여러 팀 논의는 한 줄기 문서와 소관 내 요청으로 제한합니다. 한국어는 일반 HTML 기본이며 보드는 구조 도해 중심에 한정합니다.
  명사구·주장문 제목을 upstream 질문형 권고보다 우선합니다. 실제 재생성 두 줄과 owner/source를 기록합니다.
  페이지 내부 기본 그림은 이미 선택·위임받은 구성을 재사용하고 독립 F3의 미확정 스타일 확인과 구분합니다.
  이미지 도구 부재 때 완성 프롬프트를 먼저 권장하고 SVG→PNG는 `임시 대체물, baoyu 생성본 아님`으로 함께 제공합니다.
  이는 baoyu의 래스터 전용 성공 조건을 충족하지 않는 TigerKit의 명시적 대안이며 AI 생성은 미충족으로 남습니다.
- `omit`: 후보 세 개 선택만으로 세 변형·긴 페이지 생성, 무조건 보드·질문형 제목,
  도구 부재를 성공으로 처리하는 동작, 공급업체 routing·설정·자동 설치와 원본 구현 복제입니다.

한국어 `@architecture` 선택과 선택적 영문 UI 치환은 TigerKit의 로컬 계약입니다.
이미지 삽입 전 약 1000px 리사이즈·중복 제거와 전달본 확대 후처리는 공통 소유자의 기능을 사용하며
기존 원본·receipt를 덮어쓰지 않습니다. 위 upstream 테스트는 관련 검증 사례를 읽었지만 실행하지 않았으며 `test/finalize.test.mjs`의 후반부 전체는 확인하지 않았습니다.
라이브 이미지 생성·이해도·모든 한국어 UI의 치환 효과는 `unverified`이며,
이 조사만으로 렌더러 업그레이드·브라우저 검증·그림 생성 완료를 주장하지 않습니다.
이 결정은 위 이력의 일반 단일 페이지 보드·대화형 동점 우선과 도구 부재 때 대안 없는 중단을 해당 범위에서 대체합니다.

## 코드 전이 검증 증류

MIT인 [visual-explainer 916b2121](https://github.com/nicobailon/visual-explainer/tree/916b21212eac7ed002d00ef5dd12695099775521)의 `references/machines.md`와 상태 머신 픽스처를 확인했습니다. 기존 오프라인 재생과 캡처는 유지합니다. 실제 테스트 전이와 읽어 재구성한 전이의 구분 및 실패 경로 확인을 조정해 적용합니다. upstream의 상태 순회 런타임, 테마와 외부 코드 로더는 적용에서 제외합니다.

<a id="feedback-studio-sources"></a>
## 출처와 결합 범위

archify `a4065941f12be7967436261d9934784e381d423c`의 explainer reader/render에서 Ask·단건 복사·
테마와 `.interactive` 내보내기를 확인했습니다. `keep`: 원본·receipt·Ask·인용·도해 내부 테마입니다.
`adapt`: 공통 후처리·수정 가능한 목록·버전 키·한국어 dialog와 단건 복사의 목록 담기 전환입니다.
`omit`: upstream 코드 복제·원본 변조·자동 업로드·파일 간 저장소 공유 보장입니다.
2026-11-03 사용자 결정으로 이전 단건 복사 보존 결정을 재검토했습니다.

2026-11-04에 같은 고정 revision의 `explainer/reader.js`와 `render.mjs`를 다시 확인했습니다.
`keep`: 원래 테마 버튼·선택 상태·내부 도해 갱신입니다. `adapt`: 버튼을 교체하지 않고 기본값과
독자 선택 저장만 연결합니다. `omit`: archify 토큰과 호환되지 않는 별도 테마 선택기입니다.

2026-11-11에는 `tt-a1i/archify@7e45f36c66de1254d5ad6ba1d878f6499ea269fd`의
`archify/explainer/reader.js`·`page-bundle.mjs`와 `test/explainer-browser.test.mjs`,
`nicobailon/visual-explainer@9d5f880b7e8e0a9a80c890b8e1bb6918b68481ad`의
`plugins/visual-explainer/kit/ask.js`·`reply.js`와 `eval/README.md`를 정적으로 확인했습니다.
`keep`: 인용·위치 식별과 내보내기의 상호작용 UI 제외입니다. `adapt`: generic 제목 버튼을 전역 입력 하나로
대체하고 공통 셸 이동 버튼과 목록의 배치를 분리합니다. 이는 TigerKit의 독립적인 개선이며 upstream 의무가 아닙니다.
`omit`: upstream 코드 복제, 자동 전송, HTML payload를 모든 렌더러에 강제하는 정책입니다.
upstream 테스트 실행, 배치의 런타임 효과와 접근성 개선 효과는 이 조사에서 입증하지 않았습니다.

인용 위치 복원은 archify `a6bc02e150bc12c9394433d16fb063d03a046769`의
`explainer/reader.js`에서 Ask의 선택·클릭 순서와 `.interactive` 내보내기 제외를 확인했습니다.
`keep`은 Ask dialog와 기존 내보내기입니다. `adapt`는 Ask가 열리기 직전에 선택 범위를 기록하고 저장 목록에 연결하는 동작입니다.
`omit`은 선택 처리 코드 복제입니다.
