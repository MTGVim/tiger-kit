# ComfyUI 모델 구성

ComfyUI에서 쓸 모델을 고르거나, 새 모델을 추가하거나, 기존 구성을 바꿀 때 읽습니다. 제출과 취소, 결과를 받는 방법은 [ComfyUI HTTP 절차](comfyui-http.md)를 따릅니다.

제공 모델은 커스텀 노드 없이 ComfyUI 0.46.0(macOS)과 0.50.0(Windows, NVIDIA)에서 생성을 확인했습니다. `moss-pixel`은 0.50.0(Windows, NVIDIA)에서만 확인했습니다.

## 모델 하나를 이루는 파일

모델마다 설명 파일 하나를 둡니다. 제공 모델은 [comfyui-models](../comfyui-models/moss-4step.json) 폴더에, 사용자가 추가한 모델은 `${XDG_CONFIG_HOME:-~/.config}/tigerkit/comfyui-models/<ID>.json`에 있습니다. 새 모델을 추가할 때 실행기를 고치지 않습니다.

| 항목 | 내용 |
|---|---|
| `id`, `name`, `use` | 호출할 때 쓰는 이름, 표시 이름, 어울리는 그림입니다. |
| `license` | 모델과 결과물에 적용되는 조건입니다. |
| `min_comfyui` | 필요하거나 확인한 최소 ComfyUI 버전입니다. |
| `size` | 기본값, 최솟값, 최댓값과 배수입니다. |
| `timeout_seconds` | 실행을 시작한 뒤 포기할 때까지의 시간입니다. |
| `inputs` | 프롬프트, 시드, 너비, 높이를 넣을 노드 번호와 입력 이름입니다. |
| `output` | 최종 그림이 나오는 `PreviewImage` 노드 번호입니다. |
| `files` | 저장 폴더, 파일 이름, 크기, SHA-256, 받는 곳입니다. |
| `workflow` | API 형식의 워크플로입니다. |

장치에서 측정한 시간과 메모리는 TigerKit에 적지 않습니다. 다른 장치에서 잰 값으로 실행 가능 여부를 판단하지 않습니다.

## 제공 모델

설정할 때 용도와 용량을 보여 주고 사용자가 고른 것만 설치합니다. 특별한 요구가 없으면 `moss-4step`과 `anima-evolved`를 추천합니다.

| ID | 용도 | 파일 합계 | 최소 버전 | 라이선스 |
|---|---|---:|---|---|
| `moss-4step` | 삽화, 설명 그림, 실사풍. 애니메이션풍에서는 마지막 선택지 | 14.9GB | 0.42.0 | 모델 Apache-2.0 |
| `moss-pixel` | [픽셀아트](pixel-art.md) | 10.8GB. `moss-4step`이 있으면 5.0GB 추가 | 0.50.0에서 확인 | 모델 Apache-2.0 |
| `z-image` | 실사 사진풍 선택지. 맛보기에서 고르거나 지정할 때 사용 | 10.9GB | 0.46.0에서 확인 | 모델 Apache-2.0 |
| `anima-evolved` | 애니메이션풍 기본값, 커뮤니티가 키운 2.9B 판 | 7.3GB | 0.46.0에서 확인 | 모델은 비상업용, 결과물은 상업적 사용 가능 |
| `anima-aesthetic` | 애니메이션풍, 더 작은 공식 2B 판 | 5.8GB | 0.46.0에서 확인 | 위와 같음 |

Anima 두 모델은 텍스트 인코더와 VAE를 함께 씁니다. 둘 다 설치하면 11.6GB입니다. Anima의 공식 안내는 비상업 조건이 모델에만 적용되고 생성한 그림에는 적용되지 않는다고 설명합니다. 모델을 유료 서비스에 넣는 경우에는 별도 라이선스를 확인합니다.

### `moss-4step`

공식 SFT 본체에 커뮤니티가 만든 4-step LoRA를 연결합니다. 둘을 합친 GGUF 파일은 순정 ComfyUI에서 열리지 않으므로 이 구성에 넣지 않습니다.

| 폴더 | 파일 | 바이트 | 출처 |
|---|---|---:|---|
| `diffusion_models` | `moss_image_sft_int8_convrot.safetensors` | 5,413,698,958 | [Comfy-Org/MOSS-Image](https://huggingface.co/Comfy-Org/MOSS-Image/tree/2929efe3cdd506c0a430bcfca70a9a8d805cc095) |
| `loras` | `moss_image_sft_4step.safetensors` (원본 이름 `lora.safetensors`) | 1,189,176,752 | [akhaliq/MOSS-Image-SFT-4-steps](https://huggingface.co/akhaliq/MOSS-Image-SFT-4-steps/tree/2ded95c37a029360245926fe72e475e30039bbfb) |
| `text_encoders` | `moss_te_heretic_te_int8_convrot.safetensors` | 7,950,860,656 | [pottokao/MOSS-Image-Text-Encoder-Heretic](https://huggingface.co/pottokao/MOSS-Image-Text-Encoder-Heretic/tree/9f4a2b4034a87b04a9d51904fd8084edfa11cf29) |
| `vae` | `flux2-vae.safetensors` | 336,211,292 | [Comfy-Org/MOSS-Image](https://huggingface.co/Comfy-Org/MOSS-Image/tree/2929efe3cdd506c0a430bcfca70a9a8d805cc095) |

SHA-256은 [설명 파일](../comfyui-models/moss-4step.json)에 있습니다. 텍스트 인코더는 Heretic 계열입니다. 공식 인코더는 아직 이 구성으로 시험하지 않았습니다.

실행 값은 4스텝, CFG 1, `euler`, `simple`, LoRA 강도 1입니다. `CLIPLoader`의 `type`은 `moss_image`, 빈 그림을 만드는 노드는 `EmptyFlux2LatentImage`입니다. 768×768과 1024×1024에서 생성을 확인했습니다.

<a id="moss-pixel"></a>
### `moss-pixel`

`moss-4step`에서 LoRA와 텍스트 인코더만 작은 파일로 바꿨습니다. 본체와 VAE는 같은 파일을 함께 씁니다.

| 폴더 | 파일 | 바이트 | 출처 |
|---|---|---:|---|
| `loras` | `moss_image_sft_4step_v2.0_rank1.safetensors` | 9,377,240 | [PotatoForge/moss-image-sft-mini-turbo-loras](https://huggingface.co/PotatoForge/moss-image-sft-mini-turbo-loras/tree/da8e516645a99a55f1e9714f750a05d2a68772d4) |
| `text_encoders` | `Qwen3.5-9B-Uncensored-MOSS-TE-int-compact.safetensors` | 5,003,624,740 | [NekoPatsu/Qwen3.5-9B-TextEncoder](https://huggingface.co/NekoPatsu/Qwen3.5-9B-TextEncoder/tree/fe856daf092b295255ff9ad53d5981d96adede37) |

두 파일도 Apache-2.0이고 로그인 없이 받습니다. SHA-256은 [설명 파일](../comfyui-models/moss-pixel.json)에 있습니다. 텍스트 인코더는 검열을 뺀 커뮤니티 판입니다. 실행 값은 `moss-4step`과 같고 1024×1024에서 픽셀아트 생성을 확인했습니다. 프롬프트, 뒤처리와 약점은 [픽셀아트](pixel-art.md)에 있습니다.

### `z-image`

| 폴더 | 파일 | 바이트 | 출처 |
|---|---|---:|---|
| `diffusion_models` | `z_image_turbo_int8_convrot.safetensors` | 6,201,001,296 | [Comfy-Org/z_image_turbo](https://huggingface.co/Comfy-Org/z_image_turbo/tree/6fc90a3b1b653e935a0d175e260736de25b84df5) |
| `text_encoders` | `qwen3_4b_abliterated_hswq_convrot_int8.safetensors` | 4,370,806,387 | [ussoewwin/qwen3_4b_8b_abliterated_fp16_convrot_int8](https://huggingface.co/ussoewwin/qwen3_4b_8b_abliterated_fp16_convrot_int8/tree/3742f1bb1320f17f19049f16eb5056bf73a65cb7) |
| `vae` | `ultrafluxVAEImproved_v10.safetensors` (원본 이름 `diffusion_pytorch_model.safetensors`) | 335,306,212 | [Owen777/UltraFlux-v1](https://huggingface.co/Owen777/UltraFlux-v1/tree/ca451fff6c7d6a8f51bf682a81ff3640fdd5117b/vae) |

SHA-256은 [설명 파일](../comfyui-models/z-image.json)에 있습니다. 텍스트 인코더와 VAE는 커뮤니티 판입니다. 공식 인코더와 VAE는 이 구성으로 시험하지 않았습니다.

실행 값은 8스텝, CFG 1, `res_multistep`, `simple`이고 `ModelSamplingAuraFlow`의 `shift`는 3입니다. `CLIPLoader`의 `type`은 `lumina2`, 빈 그림을 만드는 노드는 `EmptySD3LatentImage`입니다. 1024×1024에서 생성을 확인했습니다.

### `anima-aesthetic`

| 폴더 | 파일 | 바이트 | 출처 |
|---|---|---:|---|
| `diffusion_models` | `anima-aesthetic-v1.1.safetensors` | 4,182,230,656 | [circlestone-labs/Anima](https://huggingface.co/circlestone-labs/Anima/tree/1bb9a04f43992ebb2ad28bcdb79bf14fc6ddf101/split_files) |
| `loras` | `anima-turbo-lora-v0.2.safetensors` | 148,902,616 | [Anima Turbo LoRA](https://civitai.com/models/2560840?modelVersionId=2979642) |
| `text_encoders` | `qwen_3_06b_base.safetensors` | 1,192,135,096 | 본체와 같은 저장소 |
| `vae` | `qwen_image_vae.safetensors` | 253,806,246 | 본체와 같은 저장소 |

SHA-256은 [설명 파일](../comfyui-models/anima-aesthetic.json)에 있습니다.

실행 값은 8스텝, CFG 1, `euler`, `simple`, LoRA 강도 1입니다. `CLIPLoader`의 `type`은 `stable_diffusion`, 빈 그림을 만드는 노드는 `EmptyLatentImage`입니다. 1024×1024에서 생성을 확인했습니다. LoRA 없이 쓰려면 스텝과 CFG를 공식 안내에 맞춰 다시 정합니다.

### `anima-evolved`

LoRA 없이 본체 파일만 바꿔 씁니다. 실행 값은 10스텝, CFG 1, `er_sde`, `simple`입니다. 텍스트 인코더와 VAE는 `anima-aesthetic`과 같습니다. 본체의 출처와 SHA-256은 [설명 파일](../comfyui-models/anima-evolved.json)에 있습니다. Anima 제작사의 공식 모델이 아니라 [silvermoong의 파생 모델](https://huggingface.co/silvermoong/SilvermoonMix-Anima-Evolved/tree/7ac2b0cf3234725c393081a8dbcabcbf324a0227)입니다.

## 새 모델을 추가하는 순서

1. **출처와 조건을 확인합니다.** 공식 저장소, revision, 파일 크기와 라이선스를 적습니다. 모델과 결과물의 상업적 사용 조건을 따로 확인합니다.
2. **순정 노드로 되는지 먼저 봅니다.** 필요한 커스텀 노드가 있으면 [외부 도구 준비](../../tk-skill-vet/references/external-tools.md)에 따라 검토하고 설치 승인을 받습니다. 사용자가 직접 고친 노드에 기대는 구성은 개인 설정에만 둡니다.
3. **파일을 받고 해시를 대조합니다.** 서버가 있는 컴퓨터에 저장합니다. 파일을 넣은 뒤 `GET /object_info/<노드 이름>`의 선택 목록에 이름이 나오는지 확인합니다.
4. **ComfyUI 화면에서 한 장을 만듭니다.** 원하는 그림이 나오면 API 형식으로 내보냅니다. 화면에서 저장하는 일반 워크플로 파일은 구조가 달라 `POST /prompt`에 보낼 수 없습니다.
5. **워크플로를 정리합니다.** 출력은 `PreviewImage` 하나로 줄이고 업스케일처럼 필요 없는 단계를 뺍니다. 제공 모델의 설명 파일을 복사해 새 `id`와 입력·출력 위치를 적습니다. `models`로 읽히는지 확인합니다.
6. **API로 같은 그림을 만듭니다.** 같은 시드와 설정으로 화면의 결과와 비교합니다. 다르면 스텝, CFG, 샘플러, 스케줄러와 LoRA 강도부터 대조합니다.
7. **실패하는 경우도 확인합니다.** 없는 파일 이름, 대기 중 취소, 실행 중 취소를 한 번씩 시험합니다.
8. **시간과 메모리를 잽니다.** 모델을 처음 올리는 첫 장과 이어서 만드는 다음 장을 따로 재고, 가장 큰 크기에서 최고 메모리를 봅니다. 여유가 없으면 `size`의 최댓값을 줄입니다.

그림이 나왔다는 사실만으로 제공 모델에 넣지 않습니다. 여러 주제와 시드에서 기존 구성과 비교하고, 사용자가 고른 뒤 추가합니다.

## 문제를 찾는 순서

| 증상 | 먼저 볼 것 |
|---|---|
| 모델이 선택 목록에 없음 | 저장 폴더와 파일 이름을 봅니다. 링크로 연결했다면 원본이 있는지도 확인합니다. |
| 모델 형식을 알 수 없다는 오류 | ComfyUI 버전이 모델의 최소 버전 이상인지, 순정 노드가 읽는 형식인지 확인합니다. |
| 텍스트 인코더의 `visual` 가중치가 없다는 경고 | `moss-4step`은 글만 읽는 인코더를 쓰므로 이 경고가 나와도 정상적으로 생성됐습니다. |
| 화면에서는 되는데 API에서 거절됨 | API 형식으로 내보냈는지, `node_errors`의 노드와 입력 이름이 맞는지 봅니다. |
| 메모리가 부족하거나 스왑이 크게 늘어남 | 다른 프로세스가 모델을 잡고 있는지 봅니다. 크기를 줄여 다시 시험하고, 모델은 사용자와 정해 바꿉니다. |

## 버전 갱신

ComfyUI와 제공 모델은 `backends.json`에 등록해 [공통 갱신 규칙](../../tk-skill-vet/references/external-tools.md#new-versions)에 따라 `tk-update` 실행 시 새 버전을 확인합니다. 실제 서버의 갱신은 사용자가 요청할 때만 합니다. 갱신한 뒤에는 제공 모델마다 한 장을 만들어 보고, [ComfyUI HTTP 절차](comfyui-http.md)의 제출, 취소와 결과 형식이 그대로인지 확인합니다.
