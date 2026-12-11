# 영상과 모션에 쓰는 한글 글꼴

TigerKit의 브라우저 네이티브 자막과 libass 자막은 Pretendard Regular 1.3.9를 기본으로 사용합니다. 브라우저용 WOFF2는 생성한 피드백 HTML에 포함하고, libass용 OTF는 조립 시 패키지 안에서 불러옵니다. 파일은 [공식 v1.3.9 릴리스](https://github.com/orioncactus/pretendard/releases/tag/v1.3.9)의 [공식 npm 배포](https://www.npmjs.com/package/pretendard/v/1.3.9)에서 가져왔습니다. 두 파일의 [OFL 및 저작권 고지](../../../../tk-explain/references/html/assets/pretendard-ofl.md)를 보존합니다. 사용자 지정 글꼴이나 제작 백엔드의 고정 프로필은 해당 경로에서 적용하고 실제 글리프를 확인합니다.

## 렌더링 전 확인

1. 실제 자막, 제목, 숫자, 문장부호, 기호 전체를 선택한 글꼴 파일과 대조합니다. HTML에서 문구가 바뀌는 요소가 있으면 가능한 문구도 포함합니다. 이모지·한자·특수 기호가 들어가면 해당 문자와 실제 대체 글꼴의 표시 결과를 확인합니다.
2. HTML과 영상 조립에 사용할 실제 글꼴 파일과 굵기를 확인합니다. 이동 가능한 HTML에 글꼴을 포함하거나 자막 렌더링에 프로젝트 로컬 글꼴을 쓰는 경우, 다른 환경에서도 같은 파일을 선택하는지 확인합니다.
3. 가장 긴 자막과 한·영 혼용 표본을 실제 렌더러로 출력합니다. 의도한 글꼴, 줄바꿈, 잘림, 최종 화면 크기에서의 가독성을 확인합니다. 영상 조립의 사전 점검과 인코딩 결과 검사는 [영상 조립](assembly.md)을 따릅니다.

## 영상과 글꼴 파일의 배포

자막·제목·썸네일을 픽셀로 렌더링한 영상이나 이미지는 완성된 그래픽으로 배포합니다. 글꼴 배포에 SIL Open Font License 1.1을 허용합니다. HTML·ZIP 또는 프로젝트의 `assets/fonts/`를 외부에 공유하기 전에 해당 글꼴 파일의 재배포가 허용되는지 확인합니다. 재배포가 허용된 파일에는 실제 배포본의 저작권 고지와 라이선스를 보존합니다. 일부 글자만 남기는 등 글꼴을 수정해 배포한다면 해당 라이선스의 Reserved Font Name 조건을 확인하고 필요한 경우 이름을 바꿉니다. [SIL OFL FAQ](https://openfontlicense.org/ofl-faq/)

## 고정 자막 프로필의 예

Stickman B6의 9:16 한국어 시험에서 Noto Sans KR Black은 대본의 한글 93자를 모두 지원했습니다. 당시 공식 런타임은 잠긴 프로필만 받아 새 이름의 한국어 프로필을 거부했습니다. 이 경로에서 글꼴을 바꾸려면 별도의 지원 프로필을 구현하고 글자 지원, 배치, 실제 렌더링을 공식 절차로 다시 검증합니다. 다른 백엔드에서도 글꼴을 고르기 전에 허용하는 자막 프로필을 확인합니다. [B6 공식 자막 프로필 가이드](https://github.com/kaomei/stickman-video-director/blob/c39778a8cb77a30fe83b57db23711d1ba4850ab8/skills/directing-stickman-videos/references/b6-dynamic-meme.md)
