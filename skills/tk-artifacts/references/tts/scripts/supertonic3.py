#!/usr/bin/env python3
"""Report the replacement for the retired Supertonic maintenance command."""

import sys


if __name__ == "__main__":
    sys.exit(
        "이 Supertonic 유지보수 명령은 종료됐습니다. "
        "설치 상태는 tiger-audio doctor --json으로 확인하고, 합성은 /tk-audio를 사용하세요."
    )
