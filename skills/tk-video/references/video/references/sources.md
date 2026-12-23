<a id="design-sources"></a>
# 설계 출처

출처 검토에서는 merge `dd53fe0b57223bbbbb8ceae0bda2ba8a26d1c29a`의 `obra/superpowers` PR #2214에서 SKILL.md, rendering-stills.md와 assembling.md를 읽었습니다.
[원래 설계](https://github.com/obra/superpowers/tree/dd53fe0b57223bbbbb8ceae0bda2ba8a26d1c29a/skills/proving-it-works-with-a-movie)는 코드 품질 문제로 릴리즈 전에 [#2335](https://github.com/obra/superpowers/pull/2335)에서 제거되었습니다.
이는 선행 사례이며, 지원하는 런타임 의존성이나 가져온 구현이 아닙니다.

유지: 시퀀스용 정지 이미지, 측정한 내레이션 유지 시간, 실제 사실에 충실한 캡처 경계와 완성본 검사입니다.
적응: 명시적 설명 모드, 결정적인 기본 미디어 검사, libass 사전 점검과 소프트 자막 대체 경로입니다.
명시적인 내레이션 선택과 독립적인 애플리케이션 판정을 보존합니다.
제외: ASR 검증, 자동 도구/모델 획득, 터미널/로그 영상, Windows 지원과 의무적인 커밋 영상 파이프라인입니다.
작성과 근거는 TigerKit 산출물 정책을 따릅니다.

TigerKit은 `1d6630284a9f14491967f2bb5f87f0a62e87571c`에서 GIF/MP4 공통 10fps 인코딩을 도입했습니다.
코드와 변경 기록에는 프레임률이 명시되어 있지만 MP4에 특화한 근거는 없습니다.
위의 원래 조립 예제는 `-r 30`을 사용하며, 공통 10fps를 요구하지 않습니다.
10fps는 GIF의 5MiB 크기 경고와 함께 GIF의 작은 용량을 위한 기본값 및 정지 이미지용으로 유지합니다.
MP4 캡처 프레임률은 원본 메타데이터 또는 공개한 타임스탬프 추정을 따르며 최대 30fps로 제한합니다.
이는 제품의 절충이며 크기를 보장하지 않습니다.


<a id="optional-presentation-effects"></a>
## 선택적 프레젠테이션 효과

2026-10-28 검토: [FFmpeg zoompan 소스](https://github.com/FFmpeg/FFmpeg/blob/c69954c34522c53234dfd43fa7a0cb3b02f39e47/libavfilter/vf_zoompan.c), 해당 필터 문서와 설치된 FFmpeg 6.1 구현,
[libass 형식 지침](https://github.com/libass/libass/wiki/ASS-File-Format-Guide), [Aegisub 그리기 태그](https://aegisub.org/docs/latest/ass_tags/)를 검토했습니다.
원래 타이밍과 고정 출력 크기를 유지하고, 입력 프레임 기반 줌 표현식, 실제 글리프 잉크 측정과 ASS 벡터 카드를 적용합니다.
가장자리 테두리를 보존하기 위해 RGB 자르기 입력과 올림한 원점을 사용합니다. 정수 자르기 위치는 여전히 움직임의 한계입니다.
사각형 상자는 libass의 `BorderStyle=4` 확장을 사용하며 디코딩한 프레임 테스트로 검증했습니다. 이식 가능한 ASS 재생 호환성은 주장하지 않습니다.
전달물은 이미 번인한 영상과 일반 SRT입니다.

제공된 네 변형 실험은 한 제작자의 선호 근거입니다. 결합된 콜아웃/줌 처리를 명시적 선택으로 적용하고 보편적인 스타일 변경은 제외합니다.
[Openscreen](https://github.com/siddharthvaddem/openscreen)은 커서를 따르는 자동 줌의 선행 사례일 뿐이며, 데스크톱 녹화기, 런타임이나 코드를 가져오지 않습니다.
원본 좌표 인계는 기존 캡처 담당자에게 유지합니다.

기존 대기/음량 정책에 대해 [Fluent Spinner](https://fluent2.microsoft.design/components/web/react/core/spinner/usage)와 [Wait UX](https://fluent2.microsoft.design/wait-ux)는 1초 임계값을 뒷받침합니다.
[Primer 로딩](https://primer.style/product/ui-patterns/loading/)은 불확정 진행 피드백을 뒷받침하지만 그 정확한 임계값을 확립하지는 않습니다.
[EBU R128](https://tech.ebu.ch/publications/r128)은 프로그램 음량 -23 LUFS를 뒷받침합니다. tk-audio 기본값 -18과 실제 청취는 유지합니다.

<a id="presentation-planning-slides-and-captions-off-2026-10-29"></a>
## 프레젠테이션 계획, 슬라이드와 자막 끄기 (2026-10-29)

현재 HEAD `31ba826726fd0d1547f2c22e041848d1d7f3f860`의 최신 [FFmpeg 필터 문서](https://github.com/FFmpeg/FFmpeg/blob/31ba826726fd0d1547f2c22e041848d1d7f3f860/doc/filters.texi)를 검사했습니다.
검사에는 subtitles/libass, zoompan의 명시적 크기/프레임률/타이밍과 설치된 FFmpeg의 인코딩/디코딩 동작이 포함되었습니다.
기존 캡처 좌표와 텍스트 효과 검사를 유지합니다. 오디오 검증을 보존하면서 자막 필터/트랙을 생략하는 방식으로 자막 끄기를 적용합니다.
새 렌더러, 도구 설치와 암묵적 효과는 제외합니다.
공유 미디어 선택/저장 계약은 TigerKit의 기존 런타임 검증 선호 계약을 확장합니다.
제공된 반복 조립 사례는 런타임 dispatcher나 새로운 상시 권한을 추가하지 않고, 상위 작업들과 직접 영상 작업 전반에서 첫 라운드에 한 번 결정해야 할 근거가 됩니다.

슬라이드 문구 기준은 TigerKit의 `tk-explain` 명료한 글쓰기/독자용 서식 계약(원본 기준 `e672abcc0fedc8b91766266c8117a21496f02cbe`)을 선택적으로 적용하여 서술어 완결성, 일관된 문체, 자막/내레이션 의미와 비교 대상 가시성을 다룹니다.
실제 프레임 검사와 청취 검사는 분리하여 유지합니다. 형제 패키지 런타임 가져오기나 전체 산문 검토 파이프라인은 제외합니다.
밝은 슬라이드와 슬라이드 내 강조는 이 워크플로의 작성 대체값이며, 보편적으로 더 나은 학습에 대한 실증적 주장이 아닙니다.
현재 요청에서 명시한 선택이 우선합니다.

<a id="answer-first-opening-and-visible-cc-issue-490"></a>
## 답을 먼저 제시하는 도입과 보이는 CC (issue 490)

[#490](https://github.com/MTGVim/tiger-kit/issues/490)에서 제공된 React/Dijkstra 뷰어 피드백은 전달한 해당 영상에 대한 구체적 수정이며, 보편적 학습 향상의 근거가 아닙니다.
위에서 검증한 revision의 외부 composer 내러티브 패턴에는 궁금증/해소 예제가 남아 있습니다.
짧은 질문 도입과 점진적 객체 움직임을 유지하고, 호출자가 수락한 질문 → 즉시 답/이유 → 풀이 예시 순서를 적용합니다.
외부 스킬 재작성, 의무적인 긴장감 구성과 새로운 전역 자막 선호는 제외합니다.

FFmpeg의 [pad 필터](https://ffmpeg.org/ffmpeg-filters.html#pad-1)와 디코딩한 회귀 프레임은 기존 UI 보존 밴드를 명시적으로 선택한 하드 애니메이션 자막까지 확장하는 것을 뒷받침합니다.
원본 픽셀, 프레임률과 타이밍을 유지하고, 추가된 높이를 공개하며, 가장 긴 큐와 여러 줄 큐를 검사합니다.
soft/off 기본값과 독립 청취는 유지합니다.

## 영상 피드백과 원고 점검 (2026-11-02)

사용자가 제공한 review-loop 묶음을 참고 구현으로 검토했습니다. 외부 코드를 복사한 구현이 아닙니다.
[Able Player](https://github.com/ableplayer/ableplayer/tree/3f174b22bd779e42db2959401f1bec003a5b2880)(MIT)의 대본 클릭 이동·현재 위치·키보드 조작과 [hyperaudio-lite](https://github.com/hyperaudio/hyperaudio-lite/tree/8747ce1d9aa607fc020239eb45c7bb3f3cc8775a)(MIT)의 대본 따라가기는 설계 참고입니다.
YouTube·Udemy는 단축키·시각 노트 경험만 참고하며 해당 서비스 코드를 포함하지 않습니다.
`keep`: 단독 MP4, 기존 자막 기본값, 사용자 선택·설치·청취·발행 경계입니다.
`adapt`: 별도 로컬 피드백 HTML, 의미 단위 자막 분할, 사용자별 renderer와 도입부 선택입니다.
`omit`: 자동 자막 분할, 작은 SVG 객체 전체를 점으로 치환하는 규칙입니다.
Manim upstream `cef045011722d285692e3381d12d4d637da56e18`의 composer와 narrative-patterns를 재확인했습니다.
질문형 서사는 명시적 선택에만 적용하며 상위에서 확정한 순서를 보존합니다.

## 설명 영상 결함 회고 재검토 (2026-11-03)

사용자가 제공한 2026-11-02 explainer-video-defects 묶음의 33개 항목, 최소 패치와 미검증 도구를 현재 소스 `647c6d76`과 대조했습니다. 바로 앞 review-loop 결정 중 `cards` 대체값과 영상 고지 validator 제외는 이 재검토가 대체합니다. 이는 사용자가 승인한 제작 계약이며 보편적 학습 효과의 증거가 아닙니다.
- `keep`: 캡처 출처·실제 타임스탬프, 명시적 renderer/자막 선택, 원본 보존, leaf symlink 거부, 설치·청취·발행 경계입니다.
- `adapt`: 상시 제목 없는 장면, 고정된 피드백 시각과 명시적 재지정, 원본/대본 대조, 문구 검색, 전달 묶음과 receipt를 소비하는 고지 게이트입니다. 첨부 고지 도구의 soft 자막 인정과 중간 공백 허용을 제거하고, 별도 주입 CLI 대신 조립기에 통합했습니다. 빈 본문 도구는 스트리밍과 명시적 짝수 crop, 가장자리·중심 측정을 함께 수행하도록 다시 작성했습니다.
- `omit`: 개인 메모리 의존, 자동 자막 분할, 보편적 학습 우위 주장, 숨겨진 카드 fallback, 자동 설치와 별도 상시 테스트 suite입니다.

[Pycairo 설치 문서](https://pycairo.readthedocs.io/en/latest/getting_started.html), [PyPI pkgconf](https://pypi.org/project/pkgconf/)와 [Homebrew ffmpeg-full](https://formulae.brew.sh/formula/ffmpeg-full)에서 cairo 헤더/pkg-config 필요, venv 스크립트 제공과 libass 의존성을 확인했습니다. macOS 실제 재설치와 사용자 입력·청취는 이 확인에 포함되지 않습니다. 학습 논문을 읽거나 재현하지 않았으므로 회고의 학습 효과 해석을 검증된 사실로 승격하지 않습니다.


## 조사·설명에서 영상으로 전달하는 근거 (2026-11-03)

[sepi2p/research-explainer-skill@00d1273289258ac0adc31fbb0f03e217bf8a5935](https://github.com/sepi2p/research-explainer-skill/tree/00d1273289258ac0adc31fbb0f03e217bf8a5935)의 `skills/research-explainer/SKILL.md`, `references/accuracy.md`, `references/experiments.md`, `scripts/rx.py`의 `claims`·`assets`·`build`·`selftest`, 프로젝트 템플릿과 루트 `LICENSE`·`THIRD_PARTY.md`를 확인했습니다. 연구 설명 본체는 MIT입니다. 함께 배포되는 ManimGL 스킬은 CC BY-NC-SA 4.0이고 글꼴·음원에는 별도 조건이 있으므로 본체 라이선스로 전체 자산을 해석하지 않습니다. 여기서는 원본 코드·지침 블록·자산을 복사하지 않고 작은 stdlib 검사기를 독립적으로 작성했습니다.

- `keep`: 중요한 주장과 구체적 출처의 연결, 데이터 에셋의 생성 근거·해시, 원고 의미 검토와 실제 영상·청취 검사를 분리하는 책임입니다.
- `adapt`: 기존 조사 근거와 원고 목록을 재사용하고 데이터 설명 영상에서만 값·단위·분모·상태를 대조합니다. 선택한 에셋은 독립적인 읽기 전용 도우미로 조립 직전 비교합니다. 조립 manifest나 TTS 엔진의 계약은 바꾸지 않습니다.
- `omit`: 전역 숫자 허용 목록과 데이터의 자동 백분율·반올림 일치를 사실 판정으로 사용하는 방식, 필수 `claims.json`, 전체 제작 런타임, 새 모델 호출·ASR·자동 재생성과 추가 승인 단계는 도입하지 않습니다.

실제 `claims` 실행은 큰 미근거 숫자와 원장 출처 필드의 누락을 실패 처리했지만 작은 미근거 숫자는 경고로 통과했습니다. 같은 숫자의 단위·지표·상태 변경과 원고에 추가한 비수치 주장은 통과했습니다. 숫자 검사는 의미 검토를 대체하지 않습니다. `assets`는 변경을 실제로 검출하며 `build`는 이 두 검사를 자동 호출하지 않습니다. 원본의 `selftest`는 별도 claims·assets 확인 뒤 Manim 렌더링을 요구하므로 전체 실행하지 않았습니다. 좁은 CLI 실험은 해시 검사·기록 실패를 확인하며, 원고 검토 지침의 일반적 검출률이나 실제 TTS·학습 효과를 입증하지 않습니다. 자동 검사와 의미 검토의 결합 효과는 후속 필드테스트에서 확인해야 합니다.

## 코드 표시와 발견형 낭독 원고 (2026-11-07)

[3Blue1Brown 공식 제작 조언](https://www.3blue1brown.com/about/)과 [미분 강의의 공식 텍스트판](https://www.3blue1brown.com/lessons/derivatives/)을 읽었습니다. 구체적인 사례에서 일반화하는 순서와 그림을 통한 추론은 유지하고, 선택한 발견형 도입에 맞추어 예상과 관찰 결과를 장면 계획에 연결합니다. 모든 강의의 정의 지연, 고정 수수께끼 구조, 특정 창작자의 말투·목소리 모방과 장식적 Manim 사용은 제외합니다. 외부 composer의 검토 revision은 `cef045011722d285692e3381d12d4d637da56e18`이며 이 지침을 복제하거나 외부 스킬을 수정하지 않습니다.


[Mayer 등의 2004년 연구](https://doi.org/10.1037/0022-0663.96.2.389)는 영어 호흡계 설명에서 대화체의 전이 과제 효과를 보고했지만 기억 검사에서는 차이가 없었습니다. 원고 문체를 분리해 검토할 근거로 조정하고, 한국어 TTS 알고리즘 강의의 효과나 특정 엔진 우열에 대한 증거로 쓰지 않습니다. 원고·길이가 다른 시범 음원의 선호는 해당 제작자의 표현 선택에만 적용합니다.

## 제거된 제작 경로

Manim — 제거됨, 사유: 신규 제작에서 제외.

## 설명 영상의 자막 표기 (2026-12-12)

[Netflix 한국어 자막 지침](https://partnerhelp.netflixstudios.com/hc/en-us/articles/216001127-Korean-Timed-Text-Style-Guide)의 2025-07-07 판 I.9·I.12와 [NIST FIPS 180-4](https://doi.org/10.6028/NIST.FIPS.180-4)의 알고리즘 표기를 확인했습니다. Explainroo `v0.6.2`(`6b618b5117dd4a2c7df13900907da2726bec4c1b`)의 `docs writing`은 화면 표기와 발음을 한 문장 안에서 구별합니다. TigerKit은 이 구분을 기존 `caption`과 낭독 원고에 적용합니다. 유지(`keep`)는 한국어 수 표현의 문맥에 따른 선택입니다. 적응(`adapt`)은 화면·실습과 함께 읽는 수치 및 공식 명칭을 자막 원문에서 먼저 확인하고 실제 전달 자막과 대조하는 절차입니다. 제외(`omit`)는 배급사 전용 규격과 낭독형을 역변환하는 치환 목록입니다.

## ExplainRoo 제작 경로 (2026-12-14)

Claude Code에서 Motionmaxxing 제작 시간이 길어 사용자가 새 영상의 기본 도구를 ExplainRoo로 변경했습니다. [현재 소스](https://github.com/vincentsch/explainroo/blob/5dbd3af80c278d3646afd0da0a4e524032cf52d8/AGENTS.md)와 npm 배포본 [0.6.2](https://github.com/vincentsch/explainroo/tree/6b618b5117dd4a2c7df13900907da2726bec4c1b)를 대조했습니다.

- 유지(`keep`)합니다. [발화가 없는 장면의 길이](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/writing.md), [시각 기반 장면 API](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/docs/scene-api.md)와 구간 렌더를 활용합니다.
- 조정(`adapt`)합니다. 한국어 음성은 tk-audio에서 준비하고 실측 시간으로 화면과 자막을 맞춥니다. Three.js 장면은 [로컬 모듈 제공 범위](https://github.com/vincentsch/explainroo/blob/6b618b5117dd4a2c7df13900907da2726bec4c1b/src/server.js)에 맞춰 구성합니다.
- 제외(`omit`)합니다. 외부 WAV를 쓸 때 내장 음성 모델 설치와 중복 합성을 생략합니다. Motionmaxxing은 기존 프로젝트와 사용자가 지정한 작업에 적용합니다.

새 3D 프로젝트는 [Three.js 애드온의 본체 참조](https://github.com/mrdoob/three.js/blob/61de141e9c36721b1a339eb497f3b9f6a9d68bdb/examples/jsm/geometries/RoundedBoxGeometry.js)와 [cannon-es의 고정 간격 계산](https://github.com/pmndrs/cannon-es/blob/dd971c4a604acdbb211955382e7a80de1f31edfb/src/world/World.ts)을 유지합니다(keep). 최신판 선택은 새 프로젝트에 적용하고 수정에는 제작 당시 버전을 재사용합니다(adapt). 렌더 중 외부 모듈 다운로드는 제외합니다(omit).

## Cinetic Studio 제작 경로 (2026-12-23)

사용자 결정으로 새 영상의 기본 도구를 ExplainRoo에서 Cinetic Studio로 바꿨습니다. [cinetic-studio 3f7836b6](https://github.com/Leonxlnx/cinetic/tree/3f7836b6b7b49f09c4b9768d8930b1ca8004164b/skills/cinetic-studio)(MIT)의 렌더러, 글자 배치, 효과와 문서를 확인했습니다. 결정과 비교 수치는 [ADR 0042](https://github.com/MTGVim/tiger-kit/blob/main/docs/adr/0042-cinetic-studio-video-backend.md)에 있습니다.

- 유지(`keep`)합니다. 시각으로 화면을 정하는 장면 함수, 프레임 노출 합성, 중단 뒤 이어 그리는 렌더 조각과 색 정보가 있는 H.264 출력을 그대로 씁니다.
- 조정(`adapt`)합니다. 장면 시각은 실측 음성에서 계산하고, 스틸·구간·병렬 렌더 명령과 한글 공백 보정은 프로젝트의 `film.py`가 맡습니다. 음성, 음악, 효과음은 tk-audio에서 만들고 자막과 합성 고지는 기존 조립기로 넣습니다.
- 제외(`omit`)합니다. Cinetic 2의 Remotion 키트, 플러그인·전역 스킬 설치, 음원 카탈로그 검색, `stage.finish`로 하는 최종 조립은 쓰지 않습니다. 3D 엔진을 공용으로 캐시하지 않습니다.

## 화면 글과 별도 자막

ExplainRoo [설정](https://github.com/vincentsch/explainroo/blob/5dbd3af80c278d3646afd0da0a4e524032cf52d8/docs/settings.md), [자막 렌더링](https://github.com/vincentsch/explainroo/blob/5dbd3af80c278d3646afd0da0a4e524032cf52d8/engine/captions.js)과 [화면 크기별 설정 검사](https://github.com/vincentsch/explainroo/blob/5dbd3af80c278d3646afd0da0a4e524032cf52d8/test/size-settings.test.js)를 대조했습니다. 명시한 자막 설정은 유지합니다(keep). 화면 비율만으로 자막을 켜는 기본값은 제외합니다(omit). TigerKit에서는 말풍선과 자막이 같은 대사를 두 번 보여 준 사례를 반영해, 화면 글이 각 발화의 내용을 제때 전달하는지 확인한 뒤 자막을 정합니다(adapt).

## 내레이션 자막의 크기와 위치

- 유지 · [Motionmaxxing의 타이포그래피 지침](https://github.com/Tejashmakwana/motionmaxxing/blob/8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c/references/type.md)은 장면 제목과 강조 문구에 적용합니다.
- 적용 · [YouTube 쇼츠의 시각 가이드](https://support.google.com/youtube/answer/16215842?hl=ko)와 [Netflix 한국어 자막 지침](https://partnerhelp.netflixstudios.com/hc/en-us/articles/216001127-Korean-Timed-Text-Style-Guide)을 참고해 버튼을 피하고 자막을 두 줄 이내로 제한합니다. [해상도별 수치](assembly.md#caption-splitting)는 TigerKit의 제작 기본값입니다.
- 제외 · Netflix 납품용 글자 수 제한의 일괄 적용과 글자 수만으로 발화 시점을 추정하는 방식은 제외합니다.
