<a id="모션영상"></a>
# 영상 제작 경로

- 새 설명, 소개, 캐릭터 애니메이션에는 [Cinetic Studio](motion/cinetic.md)를 기본으로 사용합니다. 3D가 필요한 장면은 [그 영상의 프로젝트 안에서](motion/cinetic.md#cinetic-3d) 만듭니다. [기획 단계](motion/workflow.md#video-planning-frontier)에서 구도와 연출을 주제와 시청자에 맞게 정합니다.
- 실제 조작을 증명하는 데모는 원본을 캡처합니다. 제공 영상과 녹화의 편집·조립은 [공통 입력](video/references/assembly.md#inputs-and-timing), 선택한 [관찰 캡처](video/references/frame-inputs.md) 또는 [연속 영상](video/references/assembly.md#continuous-rendered-video) 하나, [자막·효과](video/references/assembly.md#optional-captions-callouts-and-zoom), [품질](video/references/assembly.md#quality-and-recovery)을 따릅니다. 최종 MP4에는 [썸네일과 미리보기](video/references/assembly.md#영상-미리보기-이미지)를 넣으며 [공유 압축](video/references/assembly.md#compressed-video-delivery)도 이 단계에서 합니다. 그 결과물로 [피드백 플레이어](video/references/assembly.md#feedback-player)를 만듭니다. 자막을 나누거나 배치할 때는 [자막 분할](video/references/assembly.md#caption-splitting)을, 합성 음성이 있으면 [합성 고지](video/references/assembly.md#tts-disclosure-gate)를, 피드백을 반영해 다시 조립할 때는 [새 판](video/references/assembly.md#feedback-revision-loop)을 읽습니다. 새로 그리는 구간에만 모션 제작 절차를 적용합니다.
- 현재 요청에서 지정한 도구를 우선합니다. 기존 프로젝트를 수정할 때는 원래 제작 도구와 입력을 재사용합니다. `film.py`와 `vendor/cinetic-studio/`가 있으면 [Cinetic Studio](motion/cinetic.md) 프로젝트입니다. Motionmaxxing 프로젝트의 수정이나 명시적 요청에는 [기존 제작 절차](motion/motionmaxxing.md)를 적용합니다. 새 영상의 저장 선호는 [미디어 설정](media-preferences.md)에서 확인합니다. `cards`는 정지 카드 설명에 적용합니다.
- `video.json`과 `scenes.js`가 있으면 지원을 끝낸 ExplainRoo 프로젝트입니다. 완성된 MP4는 그대로 쓰고 원본은 지우지 않습니다. 내용을 고쳐야 하면 Cinetic Studio로 새로 만드는 범위를 알리고 진행합니다. 새 영상에 ExplainRoo를 지정하면 지원이 끝났음을 알리고 Cinetic Studio로 만듭니다.
- 편집 가능한 타임라인을 지정하면 해당 경로의 실제 지원 범위와 전달 형식을 확인합니다. [Open Artifacts Motion](https://open-artifacts.ai/docs/types/motion/)은 타임라인 편집을 요청한 경우에 검토합니다.

[준비 상태](external-production.md)를 확인한 뒤 실행 도구, 대표 장면과 전달물을 안내합니다. 지정한 경로가 막히면 확인한 원인과 가능한 변경을 알리고, 기존 승인과 위임 범위 안에서 대안을 선택합니다.
