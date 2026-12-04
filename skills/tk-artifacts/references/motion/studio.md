# 모션 피드백 플레이어 계약

선택한 explainer의 render.mjs로 렌더한 MP4를 원본으로 사용합니다. 장면 구현 방식은 explainer가 선택합니다. [영상 조립의 피드백 플레이어](../video/references/assembly.md#feedback-player)를 재사용해 같은 폴더에 <stem>.player.html을 만듭니다.

```bash
python3 <video-module>/scripts/make_feedback_player.py --video <stem>.mp4 --writing-root <tk-doctor>/references/writing
```

MP4와 HTML을 함께 전달합니다. 플레이어는 영상 재생·탐색, 시각 및 영역 기반 피드백, 공유용 MP4 다운로드를 제공합니다. 영상은 상대 경로로 참조하며 다운로드는 원본 MP4 바이트를 그대로 제공합니다. 브라우저에서 다시 인코딩하거나 장면 원본을 저장하지 않습니다.

실제 브라우저에서 재생, 탐색, 피드백 기록·복사, 다운로드와 모바일 조작을 검사합니다. 내려받은 MP4의 SHA-256을 원본과 대조합니다. 영상 자체의 길이·해상도·음향·동기화도 검사합니다. 실패하거나 미검증인 기능을 완료로 보고하지 않습니다.

미리보기 영상 영역은 원본 비율을 유지하고 재생 막대 높이는 별도로 실측합니다. iframe을 사용하는 경우 높이는 `너비 × VIDEO.h / VIDEO.w + 실측 재생 막대 높이`로 정하며 창 높이를 넘으면 너비를 줄입니다. iframe 전체를 16:9로 고정하지 않습니다. 1440·900·400px 폭에서 영상과 조작 영역을 확인합니다.
