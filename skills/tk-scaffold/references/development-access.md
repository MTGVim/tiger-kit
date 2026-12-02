# 개발 서버 접근

개발 서버 접근이나 공유가 요청 범위일 때 적용합니다. localhost를 기본으로 바인딩 주소·포트·실행 소유권과 기존 서비스 충돌을 확인합니다. 임의 서비스 중단, 포트 재설정과 공개 설정 변경은 해당 범위의 승인 후 수행합니다.

승인된 다른 기기의 비공개 접근이 필요하면 [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve)를 검토합니다. 대상 tailnet, 접근 규칙, HTTPS/DNS 요구, 실제 명령 옵션, 현재 요금제와 주소를 확인합니다. [Tailscale Funnel](https://tailscale.com/docs/features/tailscale-funnel)은 공개 범위·대상·기간·되돌리기 방법이 명시적으로 승인된 경우에만 사용합니다. 권한이 사용자에게 있으면 [tk-wizard](../../tk-wizard/SKILL.md)의 설정 흐름을 따릅니다.

실제 요청된 기기와 네트워크에서 접속과 기대 동작을 확인합니다. 비공개 공유에서는 허용 기기와 비허용 접근의 차이를 확인합니다. 로컬 실행 성공만으로 원격 접근이 검증됐다고 보고하지 않습니다. 종료 시 새로 만든 실행·공유 자원만 기존 상태와 대조해 정리합니다.
