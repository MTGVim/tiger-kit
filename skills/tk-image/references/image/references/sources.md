<a id="illustration-sources"></a>
# 출처와 조정

2026-12-09에 [JimLiu/baoyu-skills](https://github.com/JimLiu/baoyu-skills/tree/bf1ff076e25f8da4a339eb1c8cf03361fea5ea4c)를 `bf1ff076e25f8da4a339eb1c8cf03361fea5ea4c`로 고정해 `skills/baoyu-infographic/SKILL.md`의 제작 계약을 확인했습니다. 사용 시 실제 설치본의 호출과 래스터 결과를 검증합니다.

Baoyu의 인포그래픽·본문 삽화·카드뉴스·표지·다이어그램·이미지 생성 진입점에서 옵션, 참조 입력, 생성 및 출력 계약을 확인했습니다. 카탈로그의 이전 채택 출처는 `ca703c2d7c2c4399a1dc0cf82224f8551e05a96d`입니다.

| 판단 | TigerKit 적용 |
| --- | --- |
| `keep` | 출처와 라벨의 정확성, 실제 참조 전달, 직접 제작의 완전한 프롬프트, 실제 출력 검사와 실패한 후보만 복구하는 조건을 유지합니다. |
| `adapt` | 선택한 버전에서 결과를 바꾸는 옵션을 확인해 제안하고 사용자가 요청한 표현을 설치된 백엔드나 모델의 입력으로 전달합니다. 외부 백엔드의 제작과 출력 구조를 적용하고 부족한 기능만 보완합니다. 직접 제작 및 차단 시의 외부 인계에 TigerKit 계약을 적용합니다. |
| `omit` | 원본의 옵션 목록을 복제하거나 이미 결정한 조합을 다시 묻는 절차는 생략합니다. 설치와 모델 전환에는 기존 승인 경계를 적용합니다. |

MIT 고지는 [제3자 고지](../../../THIRD_PARTY_NOTICES.txt)에 유지합니다.

## 선택형 로컬 폴백과 분리 식질(2026-11-15)

고정된 baoyu upstream revision `ca703c2d7c2c4399a1dc0cf82224f8551e05a96d`의 네이티브 도구 우선과 그림 속 문자 덧칠 금지를 다시 확인했습니다. 기존 자동 인계는 도구 부재 시 [MOSS 4-step 또는 준비물만 전달의 선택](../../local-image-fallback.md)으로 `adapt`합니다. 사용자의 명시적 요청과 실제 로컬 문자 오류 관찰에 따라, 선택한 폴백에서는 글자·말풍선 없는 그림에 **그림 밖 별도 텍스트 조판**을 허용합니다. 생성된 그림 속 문자 덧칠, 무승인 설치와 자동 엔진 전환의 금지는 `keep`합니다. 네이티브 도구의 기존 방식과 필수 참조·비율 계약은 유지합니다. 현재 모델·런타임의 고정 파일은 공통 참조에, 이전 ComfyUI 비교의 출처는 [고정 출처](#local-fallback-sources)에 한 번 기록하며, 로컬 비교의 품질을 새 설치 프로필이나 다른 장치의 보장으로 확대하지 않습니다.

<a id="local-fallback-sources"></a>
## 이전 ComfyUI 비교의 고정 출처(2026-11-15)

이전 ComfyUI 비교에서 병합 경량판은 가중치 용량이 35.3% 작았고, 두 과제 모두 PNG 생성 시간과 프로세스 피크 메모리가 늘었습니다. 현재 직접 실행 경로는 서버 없이 로컬에서 생성하려는 선택에 따릅니다. 이전 구성의 모델 명세와 다음 출처는 ComfyUI 비교를 재현할 때 사용합니다.

2026-11-15 다음 고정 출처를 확인했습니다.

- [Comfy-Org/MOSS-Image@2929efe3cdd506c0a430bcfca70a9a8d805cc095](https://huggingface.co/Comfy-Org/MOSS-Image/tree/2929efe3cdd506c0a430bcfca70a9a8d805cc095): SFT·text encoder·VAE의 경로와 파일 메타데이터를 `keep`합니다. [공식 workflow@79b02f4a79e233c07ec4923e39f40be27448549d](https://github.com/Comfy-Org/workflow_templates/blob/79b02f4a79e233c07ec4923e39f40be27448549d/templates/image_moss_image_t2i.json)는 조합 확인 출처이며 설치된 runtime과의 호환성 보증은 아닙니다.
- [akhaliq/MOSS-Image-SFT-4-steps@2ded95c37a029360245926fe72e475e30039bbfb](https://huggingface.co/akhaliq/MOSS-Image-SFT-4-steps/tree/2ded95c37a029360245926fe72e475e30039bbfb): Euler-native LoRA·4-step/CFG1 계약을 `adapt`합니다. 공식 SFT 본체와 커뮤니티 증류 LoRA를 구분하고 속도·텍스트 정확성 홍보를 보장으로 가져오지 않습니다.
- [ComfyUI@eee59185ff4f43ae2d9ad122b245619d27d9daad](https://github.com/Comfy-Org/ComfyUI/tree/eee59185ff4f43ae2d9ad122b245619d27d9daad): 공식 런타임/설치 확인 출처입니다. 사용자 환경의 호환 revision과 플랫폼 의존성은 개별 설치 계획에서 확정합니다.
- `tk-retro`로 확인한 로컬 비교에서는 원생 한글 오류가 의미를 바꾸기도 했고, 정확한 원고를 별도 조판하면 그림과 문자 검수를 분리할 수 있었습니다. 이 관찰은 사용자 요청으로 `adapt`한 폴백 계약이며 모든 장치/주제의 품질 우월성을 입증하지 않습니다. 자동 모델 전환·무승인 설치·생성된 그림 속 문자 덧칠은 `omit`합니다.
