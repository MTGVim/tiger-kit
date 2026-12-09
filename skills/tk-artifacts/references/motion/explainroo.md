# Explainroo 설명 모션

설명 모션의 첫 후보는 공식 Explainroo `v0.6.2`입니다. 설치본의 실제 진입점과 버전을 확인한 뒤 `check`, `still` 또는 `sheet`, `render`, `verify`를 해당 버전의 제작 지침에 따라 사용합니다. 이 버전의 고정 commit은 `6b618b5117dd4a2c7df13900907da2726bec4c1b`입니다. 필요한 런타임과 설치 승인은 [외부 제작 도구](../../../tk-doctor/references/external-production.md)를 따릅니다. [공식 스킬](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/skills/explainroo/SKILL.md)

## 녹음 입력과 한국어

지원 언어의 제공 음성이나 tk-tts 검증 WAV를 프로젝트의 `assets/`에 두고 `video.json`에 다음 값을 지정합니다.

```json
"voice": { "provider": "recording", "src": "assets/narration.wav" }
```

장면별 WAV는 `src`에 `assets/narration/`을 지정하고 장면 ID와 같은 이름의 파일을 둡니다. 전체 녹음은 `script.md`의 발화에 맞추어 장면별로 나뉘며 `lead`와 `hold`가 장면 간 여백을 더합니다. 녹음 입력도 언어 설정, 단어 타이밍과 발화 검사 조건을 따릅니다. [공식 녹음 입력](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/voices.md#L58-L92)

공식 `v0.6.2` 프로젝트 파서는 `language: "ko"`를 거부합니다. 이 제한은 `recording` provider를 선택해도 적용됩니다. 한국어 내레이션 요청에서는 설치본을 바꾸거나 다른 언어 코드로 검사를 우회하지 않고, 현재 승인 범위에서 한국어 WAV와 별도 자막을 결합할 수 있는 제작 경로를 사용합니다. 프로젝트 소스 변경, 설치 및 인증에는 해당 작업의 별도 권한이 필요합니다. [공식 언어 목록](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/languages.md) · [프로젝트 파서](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/src/project.js)

## 최종 출력

선택한 장면·원고·편집 원본을 보존합니다. 렌더 MP4를 [연속 영상 조립](../video/references/assembly.md#continuous-rendered-video)으로 검사합니다. 영상에 자막이 이미 입혀졌다면 필수 합성 음성 고지만 추가합니다. 자막을 별도로 만들 때는 자막 없는 MP4에 native 자막을 표시하는 피드백 HTML과 libass hard 자막 MP4를 준비합니다. 시청에 사용할 실제 최종 MP4의 음성을 기준 WAV와 대조하고, 사용한 엔진·화자·타이밍과 검사 결과를 기록합니다. [채택 결정과 근거](https://github.com/MTGVim/tiger-kit/blob/main/docs/adr/0029-motion-backend-explainroo.md)
