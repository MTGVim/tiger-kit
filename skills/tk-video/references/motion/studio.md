# 모션 피드백 플레이어 계약

선택한 백엔드에서 렌더한 MP4는 조립 입력으로 사용합니다. [영상 조립의 animation 경로](../video/references/assembly.md#continuous-rendered-video)로 최종 MP4를 만들고, 합성 음성이 있으면 고지된 조립 출력만 전달합니다. [자막 선택 기준](../media-preferences.md#caption-choice)에 따라 별도 자막을 생략하면 같은 MP4로 재생하고 다운로드합니다. 이때 `--captions`, `--caption-style`, `--native-captions`, `--download-video`를 생략합니다.

영상에 자막을 입힐 때는 피드백 HTML 재생용 자막 없는 MP4와 자막을 입힌 libass MP4를 함께 제공합니다. HTML에는 자막 없는 MP4와 hard 자막용 SRT를 연결합니다. `overlay-rounded` 자막은 hard 자막 조립 영수증을 `--caption-style`에 지정합니다. 띠 자막이나 브라우저 자막 트랙이 필요하면 `--native-captions`를 사용합니다. 다운로드는 `--download-video`로 hard 자막 MP4에 연결합니다. 영상에 이미 자막이 입혀졌으면 그 영상을 연결하고 native 트랙을 생략합니다. 명시적 soft/off 선택은 해당 조립 출력을 사용합니다. [영상 조립의 피드백 플레이어](../video/references/assembly.md#피드백-플레이어)는 최종 MP4를 사용해 같은 폴더에 `<stem>.player.html`을 만듭니다.

```bash
python3 <video-module>/scripts/make_feedback_player.py --video <clean.mp4> --download-video <hard.mp4> --captions <hard.srt> --caption-style <hard-receipt.json> --title "<영상 제목>" --writing-root <tk-explain>/references/html
```

압축한 공유용 MP4와 자막을 HTML에 내장하고 원본은 작업 묶음에 보관합니다. SRT가 없으면 `--captions`를 생략하고, SRT가 있으면 실제 전달할 최종 MP4와 그 자막을 연결합니다. 플레이어는 자막 켜기·끄기, 영상 재생·탐색, 시각 및 영역 기반 피드백, 공유용 MP4 다운로드를 제공합니다. 공용 템플릿의 header에서 테마 전환 왼쪽 다운로드 아이콘을 사용합니다. 재생 속도는 열 때마다 1×로 시작하며 단축키 안내는 배속 옆 `?` 버튼 또는 `?` 키로 펼칩니다. 위치 찍기는 피드백 저장 버튼 왼쪽에 둡니다. 다운로드에는 HTML에 내장한 공유용 MP4 바이트를 그대로 제공합니다. 브라우저에서 다시 인코딩하거나 장면 원본을 저장하지 않습니다.

별도 자막을 넣었으면 MP4와 플레이어에서 같은 구절의 줄바꿈과 상자 위치를 대조합니다. 버전 2 영수증에는 영상 비율에 따른 여백과 실측 줄바꿈이 들어 있습니다. 이전 영수증은 당시 배치를 유지합니다. 작은 플레이어에서는 재생 막대를 피해 자막이 더 올라갈 수 있습니다.

재생과 종료는 [재생 검사 도우미](../../../tk-explain/references/html/references/html-output.md#media-check)로 확인합니다. 내장하기 전 공유용 MP4를 함께 넘겨 내려받은 파일의 바이트도 대조합니다. 탐색, 피드백 기록·복사와 모바일 조작은 실제 브라우저에서 검사합니다. 영상은 재생 버튼을 누른 뒤에 불러오므로 직접 작성한 검사에서도 영상 영역을 먼저 클릭합니다. 개인 라이브러리 등록을 요청받았다면 Open Artifacts의 실제 등록 리비전에서도 첫 자막과 재생 종료를 확인합니다. 비교 페이지는 두 영상의 위치가 처음부터 같은 시각으로 이동하는지 확인합니다. 다른 영상에서 배속을 바꾼 뒤 새 플레이어가 1×로 시작하는지, 단축키 안내 토글과 영역 선택이 동작하는지 확인합니다. 영상 자체의 길이·해상도·음향·동기화도 검사합니다. 실패하거나 미검증인 기능을 완료로 보고하지 않습니다.

미리보기 영상 영역은 원본 비율을 유지하고 재생 막대 높이는 별도로 실측합니다. iframe을 사용하는 경우 높이는 `너비 × 원본 영상 높이 / 원본 영상 너비 + 실측 재생 막대 높이`로 정하며 창 높이를 넘으면 너비를 줄입니다. iframe 전체를 16:9로 고정하지 않습니다. 1440·900·400px 폭에서 영상과 조작 영역을 확인합니다.
