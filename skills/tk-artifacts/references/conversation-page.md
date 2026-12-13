# 대화 내역 공유용 Page

사용자 발화는 오른쪽에, AI 발화는 왼쪽에 두고 주제가 바뀌는 곳에 구분선을 둡니다. 무엇을 정했는지 알 수 있도록 선택지와 이유, 그에 대한 답을 함께 남깁니다. 대본 피드백은 짚은 표현과 바뀐 대사를 이어 보여 줍니다. 요청한 공유 범위에 맞춰 대상 턴을 고르고, 원문 발화와 편집자가 추가한 설명을 구분합니다.

원래 화면이 로컬 주소에서만 열리면 랜딩 직후 화면을 캡처해 HTML에 내장할 수 있습니다. 캡처를 펼치는 조작에는 화면 이미지가 열린다는 뜻을 표시합니다.

## 본문 조립과 등록

설치된 `tk-explain`의 HTML 도우미를 사용합니다. 입력 JSON은 `title`, `subtitle`, `sections`를 갖습니다. 각 절에 `id`, `title`, `messages`를 두고, 메시지마다 `role`(`ai` 또는 `user`), `timestamp`(ISO 8601), `time`(표시 시각), 검토한 `html` 본문을 적습니다. 대화에서 가져온 평문은 HTML로 해석되지 않도록 이스케이프합니다. 화면 캡처를 붙일 메시지에는 `screenshot`에 이미지 대체 텍스트를 적고 `--screenshot`에 실제 파일을 전달합니다.

```sh
python3 "$html_tools/scripts/build_conversation.py" conversation.json chat --screenshot landing.webp
python3 "$html_tools/scripts/build_page.py" chat/manuscript.md report.html --figures chat/figures --extra-css "$html_tools/assets/conversation.css"
python3 "$html_tools/scripts/deliver_page.py" report.html conversation.html --owner-skill tk-explain --source-path chat/manuscript.md
```

`html_tools`에는 설치된 `tk-explain/references/html`의 절대 경로를 지정합니다. 대화 순서, 좌우 배치, 작은 화면의 줄바꿈과 캡처 열기를 확인합니다. 다운로드한 HTML을 네트워크 없이 열어 대화와 캡처가 남아 있고 피드백 기능이 빠졌는지 확인한 뒤 [Page 등록 절차](library.md#등록-및-전달)를 적용합니다.
