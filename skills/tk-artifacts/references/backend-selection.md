# 제작 백엔드 선택

제작 방식이 정해지지 않았거나 사용자가 특정 백엔드를 지정했을 때 이 참조를 읽습니다. 요청 내용과 이미 제공된 입력을 기준으로 후보를 고릅니다. 실행, 설치, 비용, 외부 전송과 발행은 각 작업 흐름에서 승인된 범위로 수행합니다.

## 먼저 구분할 것

| 필요한 결과 | 맡는 역할 |
| --- | --- |
| 주제 분석, 정보 구조, 콘티와 프롬프트 | LLM 또는 제작 스킬이 내용을 설계합니다. 픽셀 결과가 필요하면 아래 이미지 생성 단계를 이어서 수행합니다. |
| 새 래스터 이미지 | 이미지 생성 도구와 실제 모델이 PNG 같은 픽셀 이미지를 만듭니다. 선택한 스킬이 생성 기능을 직접 제공하는지, 별도 이미지 도구를 호출해야 하는지 확인합니다. |
| 정확하고 수정 가능한 도형·라벨 | SVG, HTML, canvas 또는 다른 로컬 렌더러가 도형과 글자를 결정적으로 그려 편집 가능한 결과를 만듭니다. 이미지 모델은 래스터 픽셀을 생성합니다. |
| 기존 이미지·영상의 피사체 분리 | 분할 도구가 원본 입력에서 마스크나 분리된 피사체를 만듭니다. 요청된 원본 미디어를 입력으로 준비하고 현재 분할 기능을 확인합니다. |

래스터 이미지가 필요하면 코드 렌더링으로 만들 수 있는지 먼저 구분합니다. 새 픽셀 삽화의 생성이 필요한 경우에만 실제 이미지 생성 도구를 확인합니다. 정밀한 관계·수치·편집성이 필요하면 로컬 렌더러를 검토합니다. 새 래스터 삽화가 필요한 제작에는 이미지 생성 도구를, 기존 미디어의 피사체 분리에는 요청된 원본 입력과 분할 기능을 사용합니다.

## 목적별 기준

아래 링크는 각 프로젝트의 공식 저장소입니다. 사용 시점의 공식 문서와 현재 설치본을 대조해 기능과 실행 가능성을 확인합니다.

제작 목적 → 해당 목적의 백엔드 → 필요한 경우 이미지 생성 도구 순으로 선택합니다. Code-only는 코딩 에이전트와 렌더러가 그림을 직접 제작하는 경로, Image generation은 이미지 모델이 그림을 생성하는 경로, Hybrid는 생성 이미지나 기존 소재를 코드 기반 레이아웃과 결합하는 경로입니다.

### 이미지·만화·슬라이드

| 카테고리 | 백엔드 | 제작 방식과 범위 |
| --- | --- | --- |
| 인포그래픽 | [baoyu-infographic](https://github.com/JimLiu/baoyu-skills/tree/main/skills/baoyu-infographic) | Image generation. 정보 구조와 스타일을 조합하여 래스터 인포그래픽을 제작합니다. |
| 인포그래픽·설명 삽화·교육 만화 | [Ian Xiaohei Illustrations](https://github.com/helloianneo/ian-xiaohei-illustrations) | Image generation. 개념과 관계를 손그림 도해 또는 만화 장면으로 설명합니다. 입력 언어·비율·도구 요구를 확인합니다. |
| 카드뉴스 | [baoyu-xhs-images](https://github.com/JimLiu/baoyu-skills/tree/main/skills/baoyu-xhs-images) | Image generation. 내용과 스타일·레이아웃을 조합한 연속 이미지 카드를 제작합니다. |
| 카드뉴스 | [Ian XHS Carousel](https://github.com/helloianneo/ian-xhs-carousel) | Code-only / Hybrid. HTML/CSS/Canvas/SVG, Playwright와 Pillow로 1080×1440 PNG 카드와 전체 미리보기를 제작합니다. 승인된 기존·생성 이미지를 소재로 사용할 수 있습니다. |
| 교육·지식 만화 | [baoyu-comic](https://github.com/JimLiu/baoyu-skills/tree/main/skills/baoyu-comic) | Image generation. 페이지별 콘티와 인물·장면 연속성, 생성·검사를 유지합니다. |
| 본문 삽화 | [baoyu-article-illustrator](https://github.com/JimLiu/baoyu-skills/tree/main/skills/baoyu-article-illustrator) | Image generation. 글의 구조와 삽화 위치를 분석하고 필요한 그림을 제작합니다. |
| 본문 삽화 | [Ian Xiaohei Scenes](https://github.com/helloianneo/ian-xiaohei-scenes) | Image generation. 실물 소품과 캐릭터 행동을 담은 16:9 PNG입니다. 표준 모드는 한국어 본문 삽화로 시험했으며 긴 이야기 모드는 실행 검증이 남아 있습니다. |
| 표지 | [baoyu-cover-image](https://github.com/JimLiu/baoyu-skills/tree/main/skills/baoyu-cover-image) | Image generation. 글의 주제와 분위기에 맞는 표지 이미지입니다. |
| 다이어그램 | [baoyu-diagram](https://github.com/JimLiu/baoyu-skills/tree/main/skills/baoyu-diagram) | Code-only. 흐름도·시퀀스·구조·개념·클래스 다이어그램을 SVG로 작성하고 필요한 테마별 SVG·PNG를 렌더링합니다. |
| 이미지 슬라이드 | [baoyu-slide-deck](https://github.com/JimLiu/baoyu-skills/tree/main/skills/baoyu-slide-deck) | Image generation. 읽기와 공유를 위한 페이지별 슬라이드 이미지입니다. 편집형 PPTX와 구분합니다. |
| 손그림 이미지 슬라이드 | [Ian Handdrawn PPT](https://github.com/helloianneo/ian-handdrawn-ppt) | Image generation. 페이지별 완성 PNG, 전체 이미지 시트와 구성안입니다. 한국어 16:9 발표용 5장을 검증했습니다. |
| 아이콘 | [BIAsia/voxel-icon](https://github.com/BIAsia/voxel-icon) | 일관된 작은 voxel 아이콘 자산입니다. |
| 마스코트 | [s1dashu/ip-as-logo-skill](https://github.com/s1dashu/ip-as-logo-skill) | 정사각형 캐릭터 표식입니다. 실제 생성 모델 요구와 검수 계약을 확인합니다. |
| 포스터 | [mono-color](https://github.com/yanliudesign/mono-color-skill) | 단색 연출이 맞거나 사용자가 지정했을 때 검토합니다. |
| 포스터 | [regional-culture-poster](https://github.com/dacnay816y62-hub/regional-culture-poster) | 지역 문화 연출입니다. 프롬프트와 디자인 지침을 맡으며 실제 래스터에는 이미지 도구가 필요합니다. |

### 모션·영상

| 카테고리 | 백엔드 | 제작 범위 |
| --- | --- | --- |
| 설명 모션·영상 편집 | [Barty-Bart/motion-graphics](https://github.com/Barty-Bart/motion-graphics) | 요청에 맞는 설치 스킬과 공개 형식을 확인합니다. |
| 캐릭터 애니메이션 | [Stickman Video Director](https://github.com/kaomei/stickman-video-director) Code Engine | 공개 스타일과 실제 에셋·렌더러·이미지 모델 요구를 확인합니다. |
| 편집 가능한 타임라인 모션 | [Open Artifacts · Motion](https://open-artifacts.ai/docs/types/motion/) | 현재 설치된 Motion 타입과 공식 제작 지침에서 타임라인 편집, 장면 입력, 필요한 렌더·출력 조건을 확인합니다. |

#### Stickman Video Director의 이미지 경로

`Code Engine` 스타일마다 이미지 요구가 다르므로, 실제 이미지 도구와 승인된 소재를 각 스타일의 실행 경로에 대조해 선택합니다. 래스터 생성 도구의 실제 지원 여부는 [tk-image-gen](../../tk-image-gen/SKILL.md) 계약을 따릅니다. 다음 기준은 [설치된 B1–B9 스타일 문서](https://github.com/kaomei/stickman-video-director/tree/c39778a8cb77a30fe83b57db23711d1ba4850ab8/skills/directing-stickman-videos)와 현재 설치본을 대조한 것입니다.

| 스타일 | 이미지 생성 도구와 제공 이미지가 없을 때 | 이미지·그림 경로 |
| --- | --- | --- |
| B1 Minimal Line Art | 가능 | 코드로 이야기별 선화와 전신 포즈를 작성할 수 있습니다. 설명에 필요한 화면 캡처나 라이선스가 있는 아이콘은 선택적으로 보탭니다. |
| B2 Colorful Hand-Drawn | 가능 | 새 레이어 그림은 편집 가능한 코드로 직접 작성하거나 실제 사용 가능한 이미지 도구로 만들 수 있습니다. 이미지 도구는 선택 사항입니다. |
| B3 Retro TV | 가능 | 선언형 렌더러가 수치 좌표의 도형·경로와 오브젝트 연결선을 처리하며, 로컬 PNG/JPEG 레이어도 받습니다. 이미지 생성 없이 장면을 코드로 작성할 수 있습니다. |
| B4 Survival Thriller | 기본 경로에서 제외 | 새 이야기의 독창적인 그림을 이미지 도구로 생성하거나 승인된 소재로 제공해야 합니다. 설치된 레퍼런스는 화풍 기준으로 사용하고 공유 렌더러는 제공된 이야기 그림을 처리합니다. |
| B5 Avatar Explainer | 단순한 오리지널 진행자는 가능 | 간단한 진행자, 무대, 소품과 도해는 코드로 그릴 수 있습니다. 사실적이거나 복잡한 새 진행자 이미지는 실제 이미지 도구 또는 승인된 제공 래스터가 필요합니다. 진행자 이미지와 코드 무대·소품은 별도 입력입니다. |
| B6 Dynamic Meme Animation | 이 Mac의 기본 경로는 호환 소재가 있을 때 | 이 Mac의 기본 흐름은 이미지 생성 모델 없이도 호환되는 인물·장면·소품 소재가 준비된 경우 B6를 선택할 수 있습니다. 전용 코드 합성 경로와 소재 호환성을 확인하고, 현재 이야기와 맞으며 사용이 허가된 소재만 재사용합니다. |
| B7 Pixel Theater | 가능; 이미지 생성은 원래 사용하지 않음 | 픽셀 격자에 코드로 장면·인물·소품을 그립니다. 제공된 도형 도우미는 임의 이야기를 완성하는 범용 렌더러가 아니므로 프로젝트별 제작 코드가 필요합니다. |
| B8 Greek Mythology | 기본 경로에서 제외 | 새 이야기의 원화와 키포즈 레퍼런스가 필요하며, 이미지 도구로 새로 만들거나 승인된 이미지로 제공해야 합니다. 설치본의 샘플은 스타일 기준이지 새 이야기의 그림이 아닙니다. 전용 코드 렌더러는 이 입력 요건과 별개입니다. |
| B9 Whiteboard Animation | 가능; 이미지 생성은 원래 사용하지 않음 | 이야기별 편집 가능한 선과 그리기 순서를 코드로 작성하는 프로젝트 전용 렌더러가 필요합니다. 설치본은 스타일 기준과 검토 자료를 제공합니다. |

이미지 경로, 로컬 렌더러와 스타일 검수를 각각 확인합니다. B1–B4는 공용 매니페스트 렌더러를, B5·B6·B8은 각각 전용 실행 경로를 사용하며, B7·B9는 이야기별 렌더링 코드를 마련해야 합니다. 빗물 정원 비교에서는 B1/B2/B3/B5/B7/B9 모두 이미지·영상 생성과 원격 미디어 추론 호출 없이 30초 MP4를 출력했습니다. B5는 원본 기하 진행자를 사용했습니다. 이 실행은 해당 조건에서 제작 경로가 동작함을 보여 주며 스타일 품질 승인을 대신하지 않습니다. B7 고유 스타일 승인과 실제 청취는 미확인이고, B1의 기준 효과 판정과 B3의 사건별 기준 효과 승인은 대기 중입니다.

### Baoyu 선별 채택

위 Baoyu 제작 스킬 7개를 외부 백엔드 채택 목록으로 관리합니다. 전체 저장소 설치는 기본 대상이 아닙니다. `baoyu-image-gen`은 실제 모델이 아니라 이미지 API·CLI 호출 도구로, 기존 호스트 이미지 도구가 충분하면 생략하고 필요한 경우에만 별도 검토합니다. 압축·변환·추출·번역·발행 등 나머지 스킬은 기본 제작 설치 대상에 포함하지 않습니다. 설치 절차는 [외부 제작 도구](../../tk-doctor/references/external-production.md)를 따릅니다.

Baoyu 제작 스킬 중 diagram은 SVG 코드 기반이고 나머지 6개는 공식 래스터 생성 흐름입니다. 코드 렌더링으로 임의 대체하지 않습니다. 현재 채택 목록은 모든 신규 경로의 실제 제작 검증을 뜻하지 않습니다. 신규 백엔드의 설치·기능·라이선스와 결과물 검증은 사용 시 확인합니다. BB-Video와 remybroun/infographic은 오픈테스트 후보이며 이 목록의 정식 채택 대상에는 포함하지 않습니다.

`voxel-icon`과 `ip-as-logo`는 `tk-artifacts` 이미지 제작 흐름 안에서 아이콘이나 마스코트 디자인에 사용합니다. 페이지 간 장면과 인물의 연속성이 핵심인 교육 만화에는 Baoyu 만화 흐름을 우선 검토합니다.

일반 포스터 요청에는 Baoyu 스타일 색인을 먼저 확인합니다. 단색이나 지역 문화 연출을 위한 특화 도구는 토큰 사용량을 고려해, 표의 조건에 맞는 비주류 대안으로 제시합니다.

이미지 슬라이드 백엔드를 선택할 때는 전달 형식을 먼저 확인합니다. 편집 가능한 PPTX 또는 HTML 발표 자료가 필요하면 각각 해당 형식을 제공하는 경로를 검토합니다. PNG 발표 자료는 선택한 백엔드의 공식 스타일 참조와 페이지별 생성 프롬프트를 사용하고, 실제 원본 크기, 화면 문구, 페이지 순서와 스타일 일관성을 확인합니다.

## 선택과 질문

1. 요청과 이미 제공된 입력에서 목적, 최종 산출물, 필요한 편집성, 비율, 기존 이미지·영상의 유무를 확인합니다. 기존 산출물과 이미 위임된 선택을 재사용합니다.
2. 사용자가 백엔드나 도구를 정확히 지정했으면 요청 범위에 맞는지 확인하고 그 선택을 따릅니다. 사용할 수 없거나 필요한 기능이 없으면 그 한계를 알리고, 대체 선택은 이미 위임받은 범위에서만 고릅니다.
3. 선택이 위임됐거나 목적상 한 경로가 분명하면 바로 진행합니다. 선택이 필요하면 아래 설치본 확인을 추천 전에 실행하고 목적·입력과 기능 적합성을 근거로 최대 세 후보를 추천합니다. 후보마다 제작 스킬과 실제 백엔드, 사용자가 보게 될 대표 장면이나 결과 구성, 최종 산출물을 함께 적습니다. TigerKit 채택 여부와 현재 실행 가능 여부를 각각 표시합니다. 현재 확인한 후보가 더 있으면 추천 세 개와 네 번째 `모두 보여주기` 선택지를 제시합니다. 사용자가 `모두 보여주기`를 고르면 최신 공식 문서와 설치본으로 확인한 나머지 적용 가능 후보도 같은 형식으로 제시하고 기능·입력 요건을 덧붙입니다. 확장 목록에는 평가가 끝난 경로만 표시하고, 직접 지정된 보관·평가 대기 경로는 현재 상태를 따로 알립니다.
4. 질문은 결과, 입력, 비율, 외부 전송 또는 비용을 바꾸는 미해결 중요 결정에 한정합니다. 이미 답한 취향과 위임한 축을 유지합니다.

형식이나 제작 경로에 대한 질문이 이미 필요한 경우, 요청에 맞고 현재 사용 가능한 Open Artifacts 네이티브 타입을 같은 후보군에 넣을 수 있습니다. 공식 타입 문서와 설치본의 `open-artifacts types list` 또는 공식 도구의 `Artifact` 타입 조회로 제공 여부와 조건을 확인합니다. 선택지에는 형식과 출처 스킬 또는 백엔드를 함께 쓰고, 기존 세 개 추천과 `모두 보여주기` 기준을 적용합니다. 예를 들어 `편집 가능한 타임라인 모션 (Open Artifacts · Motion)`을 motion-graphics나 Stickman과 함께 비교합니다.

사용자가 네이티브 후보를 선택하면 해당 타입의 공식 제작·저장 계약으로 작업하고 그 타입의 URL을 전달합니다. 선택이 위임됐거나 기존 경로가 지정됐으면 해당 제작 흐름을 따릅니다. 설치나 외부 공유는 별도 승인 범위를 따릅니다.

모션 후보를 추천할 때는 [TigerKit 채택과 재검토 조건](https://github.com/MTGVim/tiger-kit/blob/main/docs/adr/0025-motion-backend-selection.md)도 대조합니다.

## 현재 설치본 확인과 설치 경계

사용 시점에 공식 저장소의 현재 공개 문서와 선택한 설치본의 실제 버전 또는 commit, 호출 경로, 입력·출력, 필요한 도구·모델을 읽고 대조합니다. 선택한 스킬과 이미지 도구의 역할을 각각 확인하고, 비용과 사용자 입력의 외부 전송 경로도 공식 문서와 현재 도구 계약으로 확인합니다.

선택한 설치본이 없거나 공식 문서와 비교해 오래되어 필요한 기능을 확인할 수 없으면 해당 경로를 `검토·설치 승인 필요`로 표시합니다. [외부 제작 도구의 설치 확인과 권한](../../tk-doctor/references/external-production.md)의 절차를 읽고, [외부 스킬 정적 검토](../../tk-doctor/references/vet/workflow.md)에서 실제 검토 대상을 고정해 읽기 전용으로 검토한 뒤, 검토 근거와 정확한 범위로 별도 설치·업데이트 승인을 받습니다. 승인 후 공식 설치 절차로 갱신하고 필요한 기능을 확인합니다. 외부 저장소는 TigerKit의 번들 의존성이 아니며 별도 설치 절차를 따릅니다.
