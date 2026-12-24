# ADR 0023 · 새 산출물의 기본 열람을 Open Artifacts로 전환

## 상태

승인됨 · 2026-12-06

## 배경

TigerKit은 `191962ef`에서 자체 정적 목록을 독립 산출물의 기본 진입점으로 채택했습니다. 자체 라이브러리 유지보수는 번거롭고 당장 생산성 향상에 기여하지 않으며, 오픈소스가 제공하는 기능과 유지보수의 이점을 충분히 누리기 어려웠습니다. 일상적으로 쓰는 SWE 작업 흐름의 개인 맞춤 개선은 효과를 느끼기 쉽지만, 자체 라이브러리의 유지비에는 같은 효과가 없었습니다.

Open Artifacts 0.25.0 로컬 실험에서 기본 Page는 기존 HTML, MP4 플레이어와 Lab 갤러리를 열었습니다. 상대 경로 부속 파일, MP4 재생·배속 및 원본과 해시가 같은 다운로드를 확인했습니다. 목록으로 돌아가면 검색어와 유형 필터가 초기화됐습니다. Orca 네이티브 채팅은 데몬이 해당 Codex 세션 저장 경로를 사용했을 때 새 턴을 시작했고, 턴에서 공식 조회를 호출해 댓글 원문을 받았습니다. 이 관찰은 열람 백엔드 결정의 근거이며 댓글 수신 계약을 바꾸지 않습니다. [Page](https://open-artifacts.ai/docs/types/page/) · [Wake](https://open-artifacts.ai/docs/integrating/wake/)

## 결정

신규 로컬 묶음의 기본 열람 목록을 Open Artifacts로 정합니다. 이 결정은 `191962ef`의 기본 목록 선택을 대체합니다. [ADR 0022](0022-home-worktree-state.md)의 TigerKit 원본·Lab 보관 위치와 [ADR 0020](0020-keep-studio-renderer-independent.md)의 제작·피드백 렌더러 독립성은 이어집니다.

기존 등록 진입점은 원본 관리용 manifest를 기록하고, 명시한 파일을 기본 Page로 등록합니다. OA 목록이 같은 묶음에 기존 ID를 반환하면 재사용합니다. 정적 목록은 기존 링크와 로컬 ZIP·휴지통 관리, OA 등록에 실패했을 때의 열람에 사용합니다. 기존 항목은 일괄 이관하지 않습니다. [등록](../../skills/tk-artifacts/references/library.md#등록-및-전달)과 [관리](../../skills/tk-artifacts/references/library-management.md#관리-및-피드백)

현재 사용 가능한 네이티브 타입은 제작 방식에 대한 미결 질문이 있을 때 다른 백엔드와 함께 후보로 제시할 수 있습니다. 사용자가 고른 타입은 공식 제작·저장 경로로 유지합니다. [제작 백엔드 선택](../../skills/tk-video/references/backend-selection.md)

## 결과

새 결과의 검색과 열람을 위해 TigerKit의 정적 목록을 매번 다시 만들 필요가 없습니다. Page는 로컬 묶음의 열람 사본이므로 기존 피드백 기능과 원본 관리에 대한 작업은 각각 원래 도구에서 처리합니다. 등록이 불가능한 환경에서도 로컬 파일과 관리 기록을 사용할 수 있습니다.
