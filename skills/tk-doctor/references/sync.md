# 전체 동기화

`tk-doctor sync [--full] [-f]`는 현재 전역 설치를 갱신합니다. 명시적 호출은 기본 단계의 승인이고 --full은 사용자 소유 sync.d 실행 승인입니다. 부분 설치나 프로젝트 설치를 전역 설치로 확대하지 않습니다.

패키지 루트에서 `python3 scripts/sync.py [--full] [-f]`를 실행합니다. 셸 래퍼는 실제 설치 경로를 지정한 한 줄 호출이면 충분합니다. 최신 설치기 계약은 [planner CLI](planner-cli.md)를 따릅니다. 원격 HEAD가 마지막 성공값과 같으면 TigerKit 재설치를 생략하며 -f는 강제 재설치합니다. 기존 전역 컬렉션에서 TigerKit 출처로 확인된 스킬을 대상으로 --copy -y를 사용합니다.

순서: TigerKit 재설치 → npx skills update -g → gh extension upgrade --all 및 출처·핀 점검 → 공통 지침 갱신 → route-mode 실효값 재적용 → 기존 의존성 check → --full일 때 sync.d 실행. 단계별 성공·실패·건너뜀을 집계하고 ~/.config/tiger-kit/sync-history.jsonl에 기록합니다. gh 확장 기준은 tk-pr-media/references/gh-attach.md 및 tk-pr-open/references/split-to-stack.md에서 읽으며 불일치는 자동 수정하지 않습니다. 공통 도구는 TigerKit 스킬이 이름을 들어 요구하는 도구로 한정합니다.

sync.d는 사용자 소유의 실행 가능한 일반 파일만 이름순으로 실행합니다. 코드 그래프·세션 기록 등 개인 환경 도구는 여기에 둡니다. 링크나 비소유 파일은 실행하지 않습니다. 사용자 스크립트의 원시 출력·비밀은 기록에 저장하지 않습니다. route-mode의 자동 적용이 입증되지 않은 호스트는 건너뛰고 미검증으로 표시합니다.
