# ADR 0031 · 제작과 Open Artifacts 등록 분리

## 결정

tk-writing은 채팅 설명, tk-explain은 HTML 설명과 도감, tk-video는 영상 제작을 담당합니다. 두 제작 스킬은 명시 호출과 의도가 분명한 모델 호출을 지원합니다. tk-artifacts는 최종 파일을 Open Artifacts에서 등록·조회·전달하며 제작 스킬을 설치 의존성으로 요구하지 않습니다. 기존 로컬 묶음, 등록 ID, 재등록·복구와 영상 다운로드 대조는 유지합니다.

UI 시제품은 tk-brainstorm, 비교 기록과 갤러리는 tk-research, 이미지·만화는 tk-image-gen, 음성 합성은 tk-tts, 작업 경로는 tk-ask-repo, 보호 입력은 tk-wizard가 소유합니다. 공용 HTML 제작 자산은 tk-explain 한 곳에서 배포합니다.

## 검토한 출처

기준 TigerKit main은 `c3a28d33a8c019c591b18da0d89b2c6649d3e508`입니다. 유지(KEEP)는 현재 승인·복구·근거 계약을, 조정(ADAPT)은 아래 행동을 뜻합니다. 외부 런타임·세션 장부와 고정 응답 형식은 제외(OMIT)합니다.

- [dspv/skills 0950d1f1](https://github.com/dspv/skills/tree/0950d1f1387779531c4ce8a57e11cfc0af0fe3bb), Apache-2.0, 11월 30일과 [catchup fe66d9bf](https://github.com/wilbeibi/catchup/tree/fe66d9bf56da28374134b33f48eff751a73fb10b), MIT, 12월 7일에서 같은 후보의 현재 근거와 실제 실패 로그를 대조하는 방식을 적용합니다. Caprock과 기록 파서는 제외합니다.
- [i-have-adhd 658a9d0f](https://github.com/ayghri/i-have-adhd/tree/658a9d0ff51e087300d864d8fa3569426337f997), MIT, 12월 10일의 부분 성공 평가에서 확인한 원인 단정 회귀를 반영합니다. 부분 완료에서는 쓸 수 있는 결과와 확인이 남은 원인을 함께 전달합니다. 지속 모드와 시간 추정은 제외합니다.
- MIT인 [mattpocock/skills 26fa27ad](https://github.com/mattpocock/skills/tree/26fa27ad68141638ee4bc87a99b37dbca79a13da), [dsebban/skills e66c3474](https://github.com/dsebban/skills/tree/e66c347427dd11d197a6430e9dd1cd639238b702), [MarvelCollin/agent-skills af64645c](https://github.com/MarvelCollin/agent-skills/tree/af64645c0f2b416d41cace5ecd35565929c9c6af)에서 익숙한 말로 배경을 보충하고, 실제 입력을 추적하며, 막힌 관계를 다른 예시로 설명하는 방식을 통합합니다. 학습 장부, 정해진 분량, 퀴즈와 병렬 호출은 제외합니다.
- [DreambigOu/ELI5 a766623b](https://github.com/DreambigOu/ELI5/tree/a766623b062331fdde53467001379b4ddf3acc2f)와 [mblode/agent-skills 6e591042](https://github.com/mblode/agent-skills/tree/6e591042c56b80dab013822d4d17f4cb0d143dcc)의 MIT 사례에서 독자별 정보 순서와 기술 리터럴 보존을 확인합니다. 사례만 적용하고 고정 비유와 별도 평가 실행기는 제외합니다.
- [visual-explainer 916b2121](https://github.com/nicobailon/visual-explainer/tree/916b21212eac7ed002d00ef5dd12695099775521), MIT는 코드를 읽어 그린 전이와 실제 테스트한 전이의 출처를 구분하는 기준만 반영합니다. [Explainroo 0.6.2](https://github.com/vincentsch/explainroo/tree/v0.6.2), MIT의 에이전트 문서는 `explainroo docs`로 조회합니다. 한국어 음성은 기존 별도 조립을 보존합니다. [ADR 0029](0029-motion-backend-explainroo.md) · [ADR 0023](0023-open-artifacts-page-backend.md)

🤖 본 ADR은 AI가 작성했습니다.
