# ADR 0034 · Windows에서는 WSL로 TigerKit 실행

## 결정

2026년 12월 13일부터 TigerKit은 macOS와 Linux를 공식 실행 환경으로 지원합니다. Windows에서는 Ubuntu 같은 WSL 배포판 안에서 에이전트와 TigerKit을 설치하고 실행합니다. 네이티브 Windows는 공식 지원과 검증 범위에서 제외합니다.

## 이유

일상 갱신을 맡는 [tk-update](../../skills/tk-update/SKILL.md)는 Bash로 실행합니다. 네이티브 Windows를 공식 지원하려면 PowerShell에서도 설치·갱신·별칭 경로를 제공하고 따로 검증해야 합니다. WSL에서는 Linux와 같은 설치 절차와 Bash 갱신 명령을 사용할 수 있습니다. [ADR 0032](0032-separate-installation-from-agent-setup.md)의 설치·동기화 결정에 실행 환경 기준을 보완합니다.

## Windows에서 사용

1. Ubuntu 같은 WSL 배포판 안에 Bash, Node.js와 사용하는 에이전트 CLI를 준비합니다.
2. T3 Code Windows 앱에서는 **Settings → Sharing & access**에서 해당 배포판을 선택하고 프로젝트와 에이전트를 WSL에서 실행합니다. [T3 Code WSL 설정](https://t3.codes/docs/install#windows-subsystem-for-linux)
3. WSL 터미널에서 [TigerKit 설치 안내](../../README.md#설치)를 따릅니다. T3 Code 내장 터미널을 Git Bash로 지정하는 설정은 새 터미널에 적용됩니다. 에이전트의 실행 환경을 WSL로 옮기려면 2단계의 배포판 선택을 사용합니다. [T3 Code 터미널 설정](https://t3.codes/docs/terminal#choose-a-shell)

🤖 본 ADR은 AI가 작성했습니다.
