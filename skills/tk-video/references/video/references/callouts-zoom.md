<a id="callouts-and-zoom"></a>
# 콜아웃, 강조와 확대

manifest에 `callouts`나 `highlights`를 쓸 때 [자막 기준](assembly.md#optional-captions-callouts-and-zoom)과 함께 읽습니다. 대상에 외곽선을 그리거나 화면을 확대할 때, 확대 없이 자막이 가리지 않을 영역만 지정할 때도 해당합니다.

```json
{
  "caption_style": "overlay-rounded",
  "callouts": [{"start_ms": 1000, "end_ms": 4000, "x": 620, "y": 340, "text": "Revenue, margin and orders", "size": 24}],
  "highlights": [{"start_ms": 1000, "end_ms": 4000, "rects": [{"x": 120, "y": 320, "w": 420, "h": 120}], "zoom": true, "margin": 32, "max_scale": 2}]
}
```

모든 좌표는 짝수 padding, zoom이나 자막 band 적용 전의 동일 크기 원본 캡처 frame 안의 픽셀입니다. 기록기의 viewport `cue_targets`는 실제 screenshot 배율, crop 원점과 frame 치수로 변환합니다. 이 매핑과 캡처 전용 출처를 보존합니다. 관찰한 beat 시간을 재사용하고 scroll/레이아웃 변경 후 좌표를 갱신합니다. 기하 구조가 바뀌면 구간을 나눕니다. 오래된 사각형은 움직이는 대상을 보호할 수 없습니다. `rects`는 이미 캡처한 강조 영역을 설명합니다. 조립은 UI 상태를 만들어 내거나 사라짐 badge를 그리지 않습니다. 필요한 이미지 내 출처 tag를 보호 사각형에 포함하거나 자막에 출처 label을 유지합니다.

- `callouts`: 원본 frame의 왼쪽 위 `x/y`, 일반 `text`, 관찰 구간과 선택적 명목 `size`(기본값은 원본 높이의 2.5%, 최소 12px)입니다. 얇은 테두리, 왼쪽 강조선, 어두운 텍스트와 옅은 그림자가 있는 흰 카드를 render합니다. 실제 libass 글리프 경계로 줄바꿈과 padding을 결정하며 추가 이미지 library는 필요하지 않습니다. 너무 큰 카드, 누락 글리프, 겹치는 카드나 활성 대상을 가리는 카드는 실패하며 작성 수정이 필요합니다.
- `highlights`: 순서가 있고 겹치지 않는 구간입니다. 각 `rects`는 줌 대상인 동시에 기본적으로 외곽선 강조 대상입니다. `outline`(기본 true), `outline_color`(RRGGBB, 기본 `FFCC00`), `outline_width`(기본 4px), `outline_radius`(기본 8px), `outline_padding`(기본 4px)으로 지정합니다. 박스는 확대 전에 원본 좌표계에서 그리며 각 highlight의 ASS 구간 시작/끝에 맞춰 종료됩니다. 색은 대상 화면의 기존 강조색과 혼동되지 않게 고릅니다. `outline: false`면 박스 없이 확대만 합니다. 동시 group은 하나의 `rects` 목록에 결합합니다. `zoom` 기본값은 true이며 false는 확대하지 않고 대상을 자막으로부터 보호합니다. 모든 사각형과 구간에 겹치는 모든 callout의 합집합에 `margin`(기본값 32px, 정수 crop을 위해 내부적으로 최소 2px)을 더하고 출력 종횡비에 맞춘 뒤 원본 범위로 제한합니다. 배율은 영역 맞춤과 `max_scale`(기본값 2, 허용 1-10)로 제한됩니다. 고정 크기 `zoompan`은 입력 frame 번호/출력 fps를 사용하며 양 끝에 500ms smoothstep을 적용합니다. 1초 미만 구간은 각 전환에 길이의 절반을 사용합니다. 원본 타이밍을 늘이지 않습니다. 정수 crop에도 약간의 움직임 떨림이 생길 수 있습니다. 원점을 범위 제한하고 올림 처리한 RGB crop은 최종 4:2:0 인코딩 전에 원본 가장자리에 맞닿은 테두리를 보존합니다.

Filter 순서는 fps/짝수 padding, callout, 고정 canvas zoom, 선택적 band, 자막 순입니다. 카드는 UI와 함께 확대되지만 자막 크기는 유지됩니다. 가변 크기 `scale` 뒤의 `crop`은 filter를 재초기화하고 시간/frame counter를 재설정할 수 있습니다. Animation zoom에 사용하지 않습니다.

각 callout의 중간 frame과 각 zoom의 전환/중간 frame을 확인합니다. **각 highlight마다 중간 시점의 디코딩된 프레임 시트를 확인해 외곽선이 정확한 대상 전체를 감싸는지 검사합니다.** 구간 시작/끝 직전·직후에도 인접 highlight의 박스가 새어 나오지 않는지 확인하고, 실패하면 결과를 완료로 취급하지 않습니다. 카드 상하 padding 차이는 글자 크기의 최대 20%인지 비교합니다. libass가 없으면 필수 텍스트 효과와 그에 의존하는 zoom을 차단합니다. 의존성 설치나 완료 주장 권한을 부여하지 않습니다.
