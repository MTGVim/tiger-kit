# 외부 도구 준비와 기록

작업을 맡은 스킬이 요청에 맞는 도구와 설치 상태를 확인합니다. 쓸 수 있는 설치본이 있으면 바로 작업합니다. 새 버전은 별도 점검 요청에서 확인합니다. 미설치 도구가 요청에 잘 맞으면 어떤 기능을 얻을 수 있는지 알리고, 설치할지 현재 사용할 수 있는 방법을 택할지 사용자에게 묻습니다. 설치 범위를 정할 때 [외부 도구 검토와 승인](workflow.md#review-and-approval)을 적용합니다.

`/tk-update third-party` 요청에서는 읽기 전용으로 실제 설치 경로와 아래 기록을 대조합니다. 요청에서 정한 범위의 도구만 공식 출처와 비교하고 현재 버전, 확인된 후보, 담당 스킬과 확인할 수 없는 항목을 전달합니다. 이후 사용자가 갱신을 요청하면 담당 스킬이 정확한 출처·버전과 적용 범위를 확인하고 검증합니다. 작업 중 의존 도구 하나가 필요한 요청도 이 절차에서 해당 도구만 확인합니다.

## 설치 기록

검증한 설치 또는 갱신 이후 도구 ID, 설치 방식, 인증 정보가 없는 공식 HTTPS URL, 실제 설치 경로와 버전 또는 커밋을 기록합니다. 검증한 Git 트리나 파일 지문이 있으면 함께 기록합니다. 기존 설치가 있으면 패키지 관리자, 설치 파일이나 Git 기록에서 출처와 버전을 확인하고 승인한 범위에서 기록을 채웁니다. 확인되지 않은 값은 보고에 남깁니다. 기본 기록은 `~/.config/tiger-kit/external-tools.json`이며 같은 도구의 마지막 검증 결과를 저장합니다. 프로젝트별 캐시 링크 기록은 캐시에 둡니다.

```sh
python3 -B "$TK_SKILL_VET/scripts/external_tool_record.py" list
python3 -B "$TK_SKILL_VET/scripts/external_tool_record.py" put \
  --tool "$TOOL" --method "$METHOD" --source "$URL" --version "$VERSION" \
  --path "$INSTALLED_PATH"
```

공식 실행 도구와 모델은 패키지 관리자나 해당 도구의 설치 경로를 사용합니다. Baoyu와 Motionmaxxing 같은 프로젝트 외부 스킬은 [프로젝트 캐시와 링크](external-skill-cache.md)를 사용합니다. Open Artifacts는 [TigerKit 산출물 라이브러리 절차](../../tk-artifacts/references/library.md)를 따릅니다.
