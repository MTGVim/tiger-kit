# 영상과 모션에 쓰는 한글 글꼴

브라우저 피드백 HTML의 자막은 시스템 글꼴로 표시합니다. libass가 MP4에 입히는 자막과 Cinetic Studio 장면의 글자에는 패키지의 Pretendard Regular 1.3.9 OTF를 사용합니다. ExplainRoo는 영상 제작용 WOFF2를 사용합니다. 두 파일은 [공식 v1.3.9 릴리스](https://github.com/orioncactus/pretendard/releases/tag/v1.3.9)의 [공식 npm 배포](https://www.npmjs.com/package/pretendard/v/1.3.9)에서 가져왔습니다. [OFL 및 저작권 고지](../../../THIRD_PARTY_NOTICES.txt)는 영상 스킬에 포함합니다. 사용자 지정 글꼴이나 제작 백엔드의 고정 프로필은 해당 경로에서 적용하고 실제 글리프를 확인합니다.

## 렌더링 전 확인

1. 실제 자막, 제목, 숫자, 문장부호, 기호 전체를 선택한 글꼴 파일과 대조합니다. HTML에서 문구가 바뀌는 요소가 있으면 가능한 문구도 포함합니다. 이모지·한자·특수 기호가 들어가면 해당 문자와 실제 대체 글꼴의 표시 결과를 확인합니다.
2. 피드백 HTML에서는 대상 브라우저가 선택한 시스템 글꼴을 확인합니다. 영상 조립에는 실제 글꼴 파일과 굵기를 확인합니다.
3. 가장 긴 자막과 한·영 혼용 표본을 실제 렌더러로 출력합니다. 의도한 글꼴, 줄바꿈, 잘림, 최종 화면 크기에서의 가독성을 확인합니다. 글꼴·줄바꿈·잘림의 사전 검사와 인코딩 결과 검사는 [품질과 복구](assembly.md#quality-and-recovery)와 [자막 분할](assembly.md#caption-splitting)을 따릅니다.

## 영상과 글꼴 파일의 배포

자막·제목·썸네일을 픽셀로 렌더링한 영상이나 이미지는 완성된 그래픽으로 배포합니다. 글꼴 배포에 SIL Open Font License 1.1을 허용합니다. HTML·ZIP 또는 프로젝트의 `fonts/`, `assets/fonts/`를 외부에 공유하기 전에 해당 글꼴 파일의 재배포가 허용되는지 확인합니다. 재배포가 허용된 파일에는 실제 배포본의 저작권 고지와 라이선스를 보존합니다. 일부 글자만 남기는 등 글꼴을 수정해 배포한다면 해당 라이선스의 Reserved Font Name 조건을 확인하고 필요한 경우 이름을 바꿉니다. [SIL OFL FAQ](https://openfontlicense.org/ofl-faq/)
