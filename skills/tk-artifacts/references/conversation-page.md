# 대화 내역 공유용 Page

사용자 발화는 오른쪽에, AI 발화는 왼쪽에 두고 주제가 바뀌는 곳에 구분선을 둡니다. 요청한 공유 범위에 맞춰 대상 턴을 고르고, 원문 발화와 편집자가 추가한 설명을 구분합니다.

## 결과에 영향을 준 내용

초안을 만들기 전에 원본 세션과 최종 산출물에서 결과에 영향을 준 항목을 확인합니다. 해당 항목은 대화에서 다룬 순서대로 남깁니다.

- **계획과 기준**은 제작 범위, 전달 형식, 확인하기로 한 조건과 결과 해석에 필요한 수치·단위를 포함합니다.
- **선택과 승인**은 질문, 실제 선택지와 추천 이유, 사용자 답변을 함께 남깁니다. 답변이 `1a 2b`처럼 기호로만 되어 있으면 각 기호가 가리키는 선택지를 같은 구간에 둡니다.
- **수정과 결과**는 무엇을 지적했고 무엇으로 바꿨는지 이어 보여 줍니다. 공유 대상에 대본이 포함되면 수정 예시와 함께 최종 대본 전체를 싣습니다. 제작 계획에는 예정했던 검증을, 결과에는 실제 확인한 범위를 적습니다.

등록 직전에 이 항목을 원본 세션과 최종 산출물에 다시 대조하고, 빠진 항목이 있으면 공유 범위 안에서 채웁니다.

원래 화면이 로컬 주소에서만 열리면 랜딩 직후 화면을 캡처해 HTML에 내장할 수 있습니다. 캡처를 펼치는 조작에는 화면 이미지가 열린다는 뜻을 표시합니다.

## 본문 조립과 등록

설치된 `tk-explain`의 HTML 도우미를 사용합니다. 입력 JSON은 `title`, `subtitle`, `sections`를 갖습니다. 각 절에 `id`, `title`, `messages`를 두고, 메시지마다 `role`(`ai` 또는 `user`), `timestamp`(ISO 8601), `time`(표시 시각), 검토한 `html` 본문을 적습니다. 대화에서 가져온 평문은 HTML로 해석되지 않도록 이스케이프합니다. 화면 캡처를 붙일 메시지에는 `screenshot`에 이미지 대체 텍스트를 적고 `--screenshot`에 실제 파일을 전달합니다.

```sh
python3 "$html_tools/scripts/build_conversation.py" conversation.json chat --screenshot landing.webp
python3 "$html_tools/scripts/build_page.py" chat/manuscript.md report.html --figures chat/figures --extra-css "$html_tools/assets/conversation.css"
python3 "$html_tools/scripts/deliver_page.py" report.html conversation.html --owner-skill tk-explain --source-path chat/manuscript.md
```

`html_tools`에는 설치된 `tk-explain/references/html`의 절대 경로를 지정합니다. 대화 순서, 좌우 배치, 작은 화면의 줄바꿈과 캡처 열기를 확인합니다. 다운로드한 HTML을 네트워크 없이 열어 대화와 캡처가 남아 있고 피드백 기능이 빠졌는지 확인한 뒤 [Page 등록 절차](library.md#등록-및-전달)를 적용합니다.
