<a id="tts-sources-and-distillation"></a>
# TTS 출처와 증류

다음 Qwen3-TTS·ppaso 출처와 청취 판단은 이전 실험 기록입니다. 두 모델은 현재 설치·생성 선택지에서 퇴역했습니다. 기존 모델 캐시, 가중치와 합성 결과는 보존합니다. 당시 CLI와 manifest는 TigerKit Git 이력에서 확인할 수 있습니다.

- TigerKit `68b14419cdef1ac9c2c93766c3926f0a192e2098`에서 당시 Qwen CLI의 모델 고정, 캐시, 오프라인 로딩, WAV 디코딩과 무음 검사 계약을 추출했습니다.
- [Qwen CustomVoice MLX 5bit](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-0.6B-CustomVoice-5bit/tree/ea57eb1094e142071162f79568581c9315dfd2e7):
  당시 Apple Silicon 권장 경로였습니다. 작은 파일의 SHA256은 고정된 바이트에서 계산했고 큰 weight 해시는 공식 LFS 메타데이터에서 가져왔습니다. `049ef77fe8816b536193c0c25f9a214d17921282`의 명시적 8bit 호환성과 공식 PyTorch 버전을 고정했습니다.
- [ppaso](https://huggingface.co/akamotaco/ppaso-tts-v1/tree/53d09664c4f636a5fb6f2ebe3ec22cd83ee249b9):
  당시 ONNX CPU 한국어 합성에서 모델·런타임·lexicon 바이트와 Apache·MIT·BSD 고지를 보존했습니다.
- [Supertonic 3 보관 모델](https://huggingface.co/supertone-oss-archive/supertonic-3/tree/aafc6e32416a594460b32413efc49d7fe4ce6d46)
  및 [공식 Python 도우미/예시](https://github.com/supertone-oss-archive/supertonic/tree/1e9799e964ea4c0dad7cde993b65c3c813a7b373/py):
  CPUExecutionProvider, 한국어/F1 기본과 opt-in F2, native chunk 분할, 8단계와 speed 1.05를 유지합니다. 고정된 오프라인 로딩을 적용하고 디코딩한 각 chunk를 자른 후 연결합니다. 이 revision의 도우미, 예시, requirements, 모델 카드와 두 라이선스를 검사합니다. 모델/런타임 SHA256 값과 플랫폼 wheel 메타데이터는 `supertonic3-files.json`에 있습니다. OpenRAIL-M Attachment A(e) 고지는 선택 전 사용자 안내와 receipt 필드로 유지합니다. 후속 영상은 tk-video의 고지 게이트가 소비하며 실제 프레임 확인은 별도로 남깁니다. 코드 upstream은 보관 처리되었으며 개발/지원이 종료되었습니다. SDK/서버, 자동 다운로드, 복제와 다른 언어는 제외합니다. TTS 패키지에 영상 validator를 중복 구현하지 않습니다. 소스 검사와 adapter 테스트는 음향 품질을 입증하지 않습니다. Native smoke와 사람의 청취를 별도로 보고합니다.
- 제공된 2026-10-21/22 사용자 실험은 청취자 1명과 문장당 샘플 1개를 바탕으로 Qwen5bit와 ppaso를 선택했습니다. 이는 지원 정책의 참고이며 보편적인 품질 순위가 아닙니다. 청취 실험에서 모델 revision을 확인하지 못했습니다.
- [NeMo 한국어 기수와 단위 명사 정규화](https://github.com/NVIDIA/NeMo-text-processing/blob/ddadfb2a38d2bc6b8cc6232c4f915eb60f500688/nemo_text_processing/text_normalization/ko/taggers/cardinal.py#L277-L374)
  및 [기수 fixture](https://github.com/NVIDIA/NeMo-text-processing/blob/ddadfb2a38d2bc6b8cc6232c4f915eb60f500688/tests/nemo_text_processing/ko/data_text_normalization/test_cases_cardinal.txt):
  맥락에 따른 수량/개별 숫자/단위 명사 구별을 직접 작성하는 낭독 원고 준비에 적용합니다. 소스 literal과 원시 벤치마크 입력을 유지합니다. 고정된 0/구분자 규칙을 복사하지 않습니다.
- 동일 revision의 NeMo [측정값 구현](https://github.com/NVIDIA/NeMo-text-processing/blob/ddadfb2a38d2bc6b8cc6232c4f915eb60f500688/nemo_text_processing/text_normalization/ko/taggers/measure.py)
  및 [측정값 fixture](https://github.com/NVIDIA/NeMo-text-processing/blob/ddadfb2a38d2bc6b8cc6232c4f915eb60f500688/tests/nemo_text_processing/ko/data_text_normalization/test_cases_measure.txt):
  숫자/단위의 분리 해석을 적용합니다. [단위 lexicon](https://github.com/NVIDIA/NeMo-text-processing/blob/ddadfb2a38d2bc6b8cc6232c4f915eb60f500688/nemo_text_processing/text_normalization/ko/data/measure/unit.tsv)에는 `ms`와 `GB`가 없습니다. 해당 예시의 지원을 추론하지 않습니다. 외부 normalizer, WFST 런타임, Cloud 호출, SSML과 전역 치환 규칙은 제외합니다. 소스/주석/fixture는 검증된 2026-10-23 main revision에서 읽었습니다. Upstream 테스트와 음향 A/B는 실행하지 않았습니다.

최장 입력/동일 캐시 smoke와 실제/기대 런타임 진단을 유지합니다. 자동 ASR, 모델/엔진 fallback, 테스트하지 않은 짧은 발화 재시도 규칙과 새 블라인드 갤러리 스킬은 제외합니다. 대상 하드웨어에서의 실제 모델 합성/청취는 mocked adapter 테스트, 소스/고정 검사와 런타임 부재 진단과 별도로 보고해야 합니다.

## Supertonic 3 화자 선택(2026-12-05)

공식 보관 revision `aafc6e32416a594460b32413efc49d7fe4ce6d46`의 [F2.json](https://huggingface.co/supertone-oss-archive/supertonic-3/blob/aafc6e32416a594460b32413efc49d7fe4ce6d46/voice_styles/F2.json)를 기존 F1 캐시에 선택적으로 추가합니다. 사용자는 영상 내레이션에서 F1보다 F2를 선택했습니다. 사용자는 F1이 더 부드럽고 F2는 빠르게 말하는 구간에서도 딕션이 더 잘 들렸다고 판단했습니다. 추가 세 대본의 파일별 합성 시간은 2.00–2.58초였습니다. 이 측정은 빠른 속도 자체를 검증한 별도 실험은 아닙니다.

사용자는 GPT-SoVITS 현재 출력을 실용 수준에 못 미친다고 판단했고 음성 복제는 필요하지 않다고 했습니다. Fish 1.5 참조 없는 출력은 나쁘지 않다고 했지만, 단일 공통 대본의 75.775초와 F1의 3.777초 차이 때문에 채택 비교에서 제외했습니다. Qwen3 CustomVoice MLX 9개와 Base를 검토했으나 개별 청취 평가는 기록하지 않습니다. Fish 1.5 무참조·참조 MPS, GPT-SoVITS v2Pro MPS와 Supertonic 3 ONNX 10개 화자를 확인했습니다. Fish S1 mini는 공식 접근이 HTTP 403으로 차단되어 실행하지 않았습니다. 기록은 사용자 판단과 단일 실측을 보존하며 개인 음성, 원본 WAV, 홈 경로와 민감 정보를 포함하지 않습니다.


<a id="setup-transparency-2026-10-29"></a>
## 설정 투명성(2026-10-29)

TigerKit `e672abcc0fedc8b91766266c8117a21496f02cbe`에서 ppaso의 핵심 의존성 다섯 개와 wheel 해시, 당시 `list_options.py` 탐색 동작을 검사했습니다. macOS arm64와 Python 3.12에서 venv와 모델을 합쳐 약 406MB였다는 사용자 제공 관찰값이 남아 있습니다. 이 값은 퇴역한 구성의 기록입니다.

## 문장 속도와 고지 소비 (2026-11-03)

사용자 제공 결함 묶음의 문장 속도 수치(중앙값 1.03배, 짧은 문장 3.6초/0.92배, atempo 하한 0.88)는 제작 경험에서 온 조정 출발값입니다. `keep`: 고정 adapter speed, 원본 WAV와 청취 대기를 유지합니다. `adapt`: 실제 낭독형 입력, 문장별 측정·상한 감속·재측정과 부모 alias 허용을 적용합니다. `omit`: 숫자 읽기 추측, 엔진 속도 변경과 12% 상한을 넘기는 자동 반복입니다. 첨부본을 그대로 배포하지 않고 실제 CLI의 안전한 새 출력과 남은 빠른 문장 보고를 구현합니다.
고정 모델 revision `aafc6e32416a594460b32413efc49d7fe4ce6d46`의 LICENSE와 README를 다시 읽어 Attachment A(e)의 명시적 기계 생성 고지 요구를 확인했습니다. 위치·전 구간은 해당 조항의 직접 요구라고 주장하지 않으며 tk-video가 정한 누락 방지 계약입니다. TTS는 선택 전 안내와 receipt를 유지하고 영상 픽셀 검사는 소비자가 담당합니다.

## 산출물의 Supertonic 3 기본 화자

2026-12-11에 같은 revision의 [M1–M5 스타일](https://huggingface.co/supertone-oss-archive/supertonic-3/tree/aafc6e32416a594460b32413efc49d7fe4ce6d46/voice_styles)을 확인했습니다. 각 바이트를 공개 blob 크기와 Git OID에 대조하고 SHA-256을 manifest에 고정했습니다. 스타일 파일의 출처 확인과 발음·음질 확인은 별개입니다.

[공식 모델 revision](https://huggingface.co/supertone-oss-archive/supertonic-3/tree/aafc6e32416a594460b32413efc49d7fe4ce6d46)과 [공식 코드 revision](https://github.com/supertone-oss-archive/supertonic/tree/1e9799e964ea4c0dad7cde993b65c3c813a7b373)을 유지합니다. 위 청취 평가와 사용자 결정에 따라 tk-tts의 산출물 기본값에 F2를 적용합니다. 모델·런타임 pin과 adapter 직접 호출의 F1 기본값을 유지하고 자동 다운로드와 자동 대체는 도입하지 않습니다.
