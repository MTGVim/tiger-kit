---
name: tk-tts
description: "[user/auto] 텍스트를 실제 음성 파일로 합성하거나 TTS 엔진·화자를 비교할 때 사용합니다. 영상·게임 등 외부 제작 스킬에서도 호출할 수 있습니다."
disable-model-invocation: false
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

# 음성 합성

원고·언어·엔진·화자·출력 위치를 받아 실제 음성 파일과 검증 결과를 반환합니다. 영상 기획·조립·발행은 호출자 책임입니다.

[음성 합성 워크플로](../tk-artifacts/references/tts/workflow.md)를 읽고 실행합니다. scripts/와 references/는 해당 워크플로 디렉터리 기준입니다. 기존 엔진별 전용 venv·캐시·설치 승인·합성 receipt·청취 검사 계약을 유지합니다. 실제 파일 생성과 접근이 가능한 호스트 내장 도구도 로컬 엔진과 함께 선택지로 제공합니다. 이미 확정한 엔진·화자·권한을 재사용하며 새 질문·승인 라운드를 만들지 않습니다.
