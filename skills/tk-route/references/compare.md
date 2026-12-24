# 모델 비교

## 조사와 데이터

`/tk-route compare`는 최신 공개 데이터를 조사하고 날짜별 독립 HTML을 작업공간에 만듭니다. 사용자가 개인 라이브러리 등록을 명시하면 Open Artifacts Page에 등록합니다. 공유 대상이나 계정·인증·유료 사용을 바꾸려면 해당 범위의 승인을 확인합니다.

- OpenAI, Anthropic, Google의 현재 주력·일반·경량 모델을 조사합니다. Codex, Claude Code, Antigravity의 공개 공식 모델·요금제 문서에서 모델과 추론 설정을 제공하는 요금제를 확인합니다. 무료 요금제, 개인 유료 요금제, 기업 전용과 출시·체험판 조건은 문서에 나온 범위대로 표시합니다. 개인 로그인, CLI 모델 조회, 계정 선택 목록 대신 공개 공식 문서만 사용합니다.
- 공식 문서에서 적어도 한 요금제가 제공하는 모델과 추론 설정을 비교합니다. 모델과 추론 설정이 각각 공개된 경우 두 출처가 같은 호스트와 모델을 다루는지 확인합니다. API 키 전용 설정은 차트와 표에서 빼고 사유와 출처를 남깁니다. 구독 제공 여부가 미확인인 설정은 사유와 출처를 기록합니다. API 모델 ID, 추론 설정과 표준 요금은 API 공식 문서에서 따로 확인합니다.
- [Artificial Analysis 모델 비교](https://artificialanalysis.ai/models/) 또는 이미 승인해 사용할 수 있는 [공식 Data API](https://artificialanalysis.ai/data-api/docs/reference)에서 원본 값을 확인합니다. 벤치마크는 같은 Intelligence Index 버전, 공개된 모델 변형과 effort, 표준 제공 조건으로 맞춥니다. 타사 제공 경로와 Flex·할증 수치는 별도 조건으로 기록하고 비교점에서 제외합니다.
- 가로축은 Artificial Analysis가 공개한 작업당 가중평균 비용입니다. 전체 평가 비용, 토큰 단가와 구독 한도 소모량은 각각의 단위로 구분합니다. 시간도 해당 벤치마크의 작업당 공개 분 단위 값을 사용합니다. 가격은 공식 표준 텍스트 입력·출력 요금을 USD/100만 토큰으로 기록합니다.
- 각 조사에 실제 조회 시각과 지수 버전을 기록합니다. 원문이 밝힌 행별 측정일이 있으면 함께 기록합니다. 원문에 적힌 모델 이름과 effort를 사용합니다. 출처에서 정확히 Medium 또는 High로 확인된 행은 각각 `medium`, `high`로 기록합니다. 원문에 설정명이 없으면 `unspecified`로 기록합니다. 수치가 없으면 `null`을 사용하고 측정 조건이나 배제 이유는 `coverage`에 남깁니다. 모든 핵심 수치가 누락되면 그 원인을 보고합니다.

`research.json`은 다음 필드를 사용합니다. URL은 인증 정보가 없는 실제 HTTPS 원본을 기록합니다.

| 위치 | 필드 |
| --- | --- |
| 루트 | `collected_at`은 `+09:00`이 포함된 ISO 8601 시각, 고정 `scope: "subscriptions"`, `benchmark`, `providers`, `models`, `coverage` |
| `benchmark` | `name`, `version`, `source`, 고정 `metric: "cost_per_task"`, 원본에서 조회일의 현행 버전임을 확인한 경우 `current: true` (구버전은 `false`, 미확인은 생략). 공식 공개일을 확인하면 `versionDate`(YYYY-MM-DD)와 `versionDateSource`, 월만 확인하면 `versionPeriod`(YYYY-MM)와 `versionPeriodSource`를 기록합니다. 공개 시점을 확인할 수 없으면 날짜 필드를 생략하고 `coverage`에 적습니다. |
| `providers[]` | `id`는 `openai`, `anthropic`, `google`을 각각 한 번 사용. `name`, `bench`, `pricing`, `effort`, `host`, `hostSource`. 요금제 문서가 모델 목록과 다르면 `plansSource` |
| `models[]` | `provider`, 정확한 `id`, 표시명 `name`, 입력·출력 순서의 `pricing` 배열, `hostStatus`는 `listed`, `not-listed`, `unverified` 중 하나, 공식 목록과 지수에서 확인한 `lifecycle` (`latest`, `previous`, `deprecated`, `unverified`), 모델 ID에서 식별하기 어려운 계열은 `family`, `rows` |
| `rows[]` | 실제 비교 순서의 `effort`, `score`, `cost`, `minutes`. 공급사 공통 벤치마크 URL과 다르면 `source`. 확인 가능한 날에 한해 `measuredOn`을 `YYYY-MM-DD`로 기록. 표시할 행에는 `subscription`의 `plans` 배열과 공식 `source`를 기록. 공식 호스트 추론 설정의 출처가 다르면 `effortSource`에 함께 기록. 제외할 행에는 `subscriptionExclusion`의 `reason`과 공식 `source`를 기록 |
| `coverage[]` | 재확인, 재사용, 누락 또는 제외 이유 `text`와 근거 `url`. 수치 수집 도우미는 해당 수치 키를 `fields`에 넣고 재확인은 `reused: false`, 재사용은 `reused: true`로 기록합니다. |

[공통 후보와 선정 규칙](selection.md#recommendation-perspectives)에 따라 최신 버전 한 개씩 조사합니다. 해당 계열이 모델 ID에서 하이픈으로 분리되는 이름인지 확인합니다. 각 후보의 `rows[]`에 AA-Omniscience v1.1 정답률(0~100) `accuracy`, 출처 `accuracySource`, 확인한 기준일 `knowledgeDate`(YYYY-MM-DD), 같은 호스트의 AA Coding Agent Index 점수 `coding`, 작업당 USD `codingCost`, 출처 `codingSource`를 기록합니다. 미측정 수치는 null로 두고 지식 기준일의 종류, 코딩 지수 버전과 측정 조건, 누락 사유는 `coverage`에 밝힙니다. 다른 effort 점수를 가져오지 않습니다.

Top 후보 영역의 기본 기준점은 조사 당시 [추천식으로 계산한 Standard](selection.md#recommendation-calculator)입니다. 같은 공급사에서 추가 비용과 지식 정답률 차이, 직전 파레토 후보 대비 차이를 검토합니다. Standard를 계산할 수 없거나 필터로 숨기면 남은 후보를 임시 기준으로 표시합니다. `compare`와 `recommend` 모두 Google 모델의 비교 역할을 `candidateRole: "standard"` 또는 `"top"`으로 기록합니다. 이 역할은 비교 화면에서 사용합니다. 추천은 지수의 측정값으로 계산합니다.

차트의 점 상세와 Top 후보 원자료 표에서 해당 설정을 제공하는 요금제를 원본 링크와 함께 표시합니다. 요금제 문서의 무료 사용, 구독 가격, 한도와 작업당 API 비용은 각각의 조건으로 읽습니다.

<a id="recommendation-evidence"></a>
## 추천 자료와 계산 전 검사

`recommend`는 기본적으로 세 회사의 공개 구독 자료를 조사합니다. 명시적으로 범위를 좁힌 경우에만 해당 회사로 제한합니다. `research.json`은 `scope: "recommendation"`으로 작성합니다. 추천표에는 자료와 출처를 연결합니다. 사용자가 비교 HTML이나 개인 Page도 요청하면 [검증본을 재사용하거나 생성합니다](#comparison-build-reuse). [연결 확인](recommendation.md#configured-hosts) 결과는 채팅에서만 표시합니다. 사용자 계정 상태와 설정값은 등록할 HTML이나 공개 부속 자료에 넣지 않습니다.

계산 전에 다음 네 항목을 확인합니다.

1. `collected_at`에 오늘의 KST 조회 시각을 넣습니다.
2. 원본에서 현행 지수임을 확인해 `benchmark.current: true`로 기록합니다.
3. 원본에 표시된 지수 버전을 `benchmark.version`에 넣습니다. 공식 공개일과 공개월은 확인한 경우에 기록합니다.
4. 공식 호스트 목록과 지수에서 계열별 최신 모델을 확인해 `lifecycle: latest`로 기록합니다.

반복 조회는 공개 요약으로 지수 버전과 모델 목록을 확인한 뒤 모델·effort별 수치는 공개 페이지의 내장 데이터에서 읽습니다. 현재 공식 구독 목록과 모델 상태를 확인한 스냅샷을 준비합니다. 도우미가 채울 `score`, `cost`, `minutes`는 `null`로 두고, 지수의 모델 주소가 모델 ID의 점을 `-`로 바꾼 값과도 다르면 `benchmarkSlug`에 공개 모델 페이지의 slug를 넣습니다. 도우미는 지수 버전이 현행과 같으면 비어 있는 `benchmark.current`를 `true`로 채웁니다.

~~~bash
python3 <tk-route>/scripts/refresh_research.py <bundle>/today.json > <bundle>/research.json
python3 <tk-route>/scripts/recommend_models.py <bundle>/research.json --check
~~~

기존 자료가 있으면 첫 명령에 `--reuse <기존-research.json>`을 추가합니다. 지수 버전, 공급사·모델·effort 목록과 각 설정의 구독 제공 여부가 이번에 확인한 자료와 같을 때, 원본에서 읽지 못한 수치만 승계합니다. 조건이 달라지면 오늘 확인한 스냅샷으로 수집합니다. 이미 승인한 공식 Data API나 공개 모델 페이지에서 수치를 직접 확인한 경우 스냅샷에 출처와 함께 기록할 수 있습니다. API 토큰은 자료에 넣지 않습니다.

기존 자료의 모델·effort 목록, 공식 구독 범위와 요금이 오늘 확인한 내용과 같으면 `refresh_research.py <기존-research.json> --recheck --confirmed-on <오늘-KST-YYYY-MM-DD>`로 새 스냅샷을 출력합니다. `coverage`에는 호출자가 확인한 공식 자료와 날짜를 기록합니다. 도우미는 현행 지수를 별도로 확인하고 공개 페이지의 수치를 갱신합니다. 코딩 실험과 커뮤니티 근거는 이번 추천의 조건으로 따로 확인합니다.

`--check`는 전제와 모델별 상태를 한 번에 표시합니다. 범위를 좁혔으면 계산과 검사에 같은 `--provider`를 사용합니다. 보류된 후보는 사유를 표시하고, 확인한 후보만 [추천 계산](selection.md#recommendation-calculator)에 사용합니다.

Visual을 비교할 때 공급사의 공식 모델 목록과 구독 범위에서 확인한 최상위와 차상위 모델에 각각 `visualRank` 1과 2를 기록합니다. 같은 계열은 최신 버전 하나만 넣습니다. 모델 상태의 공식 출처는 `coverage`에 기록합니다. 순위 근거는 `coverage`에 출처와 함께 남깁니다. 확인한 모델이 하나뿐이면 그 모델만 표시합니다. 각 모델의 공식 출시일 `releaseDate`(YYYY-MM-DD)와 공식 발표 URL `releaseSource`를 함께 기록합니다. 출시일이 불명확하면 두 필드를 모두 생략합니다. 벤치마크 게시일이나 `knowledgeDate`로 채우지 않습니다. 순위가 없는 이전 자료는 Sol·Astra, Opus·Fable, Carbon·Neon 계열을 사용하므로 현재의 상위 모델과 일치하는지 확인한 후에만 제안합니다.

비교 화면의 Top 분석에 쓰는 코딩 기준과 추천의 종합 지수 기준은 각각 화면과 추천 결과에 표시합니다. 적용 후보는 최신성과 같은 호스트·버전·effort 조건을 따로 검사합니다. 코딩 벤치의 호스트, 버전과 현재 상태, 확인된 측정일, 작업당 시간과 성공당 비용이 확인되면 근거와 함께 기록합니다. 비교에 필요한 측정이 없으면 해당 값을 비워 두고 이유를 남깁니다. 확인 가능한 코딩 실험과 커뮤니티 결과도 조건과 한계를 기록합니다.

<a id="comparison-build-reuse"></a>
## 검증본 재사용

비교 HTML을 만드는 경우 기존 빌드가 있으면 아래 렌더 명령에 `--reuse-from <이전-build>`를 추가하고 그 문서가 가리키는 편집용 템플릿을 사용합니다. `research.json`, 템플릿, 생성 도구와 추천 하한이 같고 이전 산출물이 브라우저 검사를 통과했다면 그 HTML의 경로를 반환합니다. 새로 빌드한 결과는 브라우저와 화면을 확인하고 검사기의 기본 화면 너비를 모두 사용한 `check.json`을 빌드와 함께 보존합니다.

~~~bash
python3 <tk-explain>/references/html/scripts/check_page.py <build>/studio.html --browser --require-feedback-studio --evidence <build>/captures --details <build>/check.json
~~~

## 생성과 전달

1. 설치된 [산출물 경로 계약](../../tk-artifacts/references/artifact-paths.md)과 [준비](../../tk-artifacts/references/library.md#open-artifacts-준비와-복구)와 [Page 등록](../../tk-artifacts/references/library.md#등록-및-전달)을 읽습니다. 시작 시 출처를 캡처하고 `data` 유형에서 KST 날짜·시각이 들어간 고유한 slug로 새 묶음을 확보합니다. 생성 작업 경로는 [worktree 상태 경로](../../tk-ask-repo/references/repository/references/worktree-state.md)를 사용합니다.
2. 새 묶음에 검증할 `research.json`과 [모델 비교 템플릿](../assets/model-comparison.html)의 사본 `template.html`을 둡니다. 설치된 `tk-route`와 `tk-explain`의 경로를 확인하고, 아래 명령으로 아직 생성되지 않은 작업 경로에 HTML을 만듭니다. 생성기는 데이터 형식을 검증한 뒤 `build_page.py`로 보고서를 만들고 `deliver_page.py`로 Feedback Studio와 플로팅 테마를 적용합니다.

   ~~~bash
   python3 <tk-route>/scripts/render_comparison.py <bundle>/research.json <bundle>/template.html <tk-explain>/references/html/scripts <run-dir>/build
   ~~~

3. [브라우저 검증](../../tk-verify/references/browser/workflow.md)으로 데스크톱·모바일과 밝은·어두운 화면을 열어 봅니다. High 테두리, 겹친 점의 상세, 포인터·터치·키보드, 필터 적용 후 파레토 경계와 저비용·고지능 영역의 기준값·해당 설정 목록을 확인합니다. 파레토 표시를 끄면 같은 모델의 effort 연결선이 나타납니다. 모델의 점을 선택하면 같은 모델의 표시된 effort를 링으로 강조합니다. 지능축은 화면에 남은 점의 범위에 맞춥니다. 저비용·고지능 영역이 비면 각 기준을 하나씩 충족한 설정 중 다른 기준에 가장 가까운 설정을 최대 두 개 표시합니다. 넓고 좁은 화면에서 산점도 위에 회사 토글과 모델 버튼이 보이는지 확인합니다. 회사 토글은 소속 모델이 모두 켜져 있으면 전부 끄고, 전부 꺼져 있거나 일부만 켜져 있으면 전부 켭니다. 일부만 켜진 회사는 부분 선택 상태로 표시합니다. `Medium · High`를 켜면 산점도에 Medium과 High 측정점만 표시하고, 끄면 선택한 모델의 모든 effort를 다시 표시합니다. 모델 버튼을 누르면 산점도와 Top 후보 원자료 표에서 해당 모델을 숨기거나 다시 표시합니다. 모델을 숨겨도 버튼이 남으며, 도형이 윤곽선으로 바뀌고 `aria-pressed`가 `false`가 됩니다. 선택한 측정값은 넓은 화면에서 차트 오른쪽 상세에, 좁은 화면에서 차트 위 요약과 아래 상세에 표시합니다. 공급자는 색 계열로 구분하고, 같은 공급사에서 모델의 최고 지능 측정값이 높아지는 순으로 원·삼각형·사각형·오각형을 표시합니다. 필터를 바꿔도 도형은 유지하고, 최고점이 같은 모델에는 같은 도형을 씁니다. 같은 모델의 색과 도형은 점, 모델 버튼, 저비용·고지능 목록에 일관되게 적용합니다. effort 연결선에도 모델 색을 적용합니다. 표 정렬과 [수치 비교표](../../tk-explain/references/html/references/html-components.md#comparison-table)의 열별 색, 출처, 플로팅 조작부의 비겹침을 확인합니다. 오프라인에서 HTML을 열고 피드백을 작성해 복사합니다. 승인받은 수정은 데이터나 편집 가능한 템플릿에 반영한 뒤 같은 명령으로 재생성합니다.
4. 빌드에서 검증된 `studio.html`을 앞서 확보한 작업공간 묶음에 두고 전달합니다. 개인 라이브러리 등록을 요청받았으면 이를 진입 파일로, `source.html`을 내보낼 공개 원본으로 지정합니다. 원고와 JSON, 편집 가능한 템플릿은 묶음에 보존합니다. 등록했으면 개인 Page의 실제 열람 URL을 열어 최신 내용과 조작을 확인한 뒤 전달합니다. 등록이나 Page 확인이 막히면 로컬 원본·전달본과 실패 원인을 안내합니다.

벤치마크의 지수와 비용 정의는 [Artificial Analysis 방법론](https://artificialanalysis.ai/methodology/intelligence-benchmarking)을 따릅니다. 데이터 이용 범위는 [Data API 안내](https://artificialanalysis.ai/data-api)에서 확인합니다.
