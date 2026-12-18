# 축별 점진 감사의 설계 근거

[축별 점진 감사](progressive.md) 절차를 유지보수할 때만 읽습니다.

<a id="design-provenance"></a>
## 설계 근거

- keep · [improve](https://github.com/shadcn/improve/tree/cac56e1ebd3c279aa9153616cfeac7b174ab90f9)의 소스 보존과 독립적으로 이해할 수 있는 근거를 유지합니다.
- adapt · improve의 우선순위 보고를 한 라운드의 신규 결과와 전체 검사의 누적 결과로 나눕니다. [bug-hunt](https://github.com/danpeg/bug-hunt/tree/5614e19e2bb13fd289105af3b45ced9a3a0f7e99)의 역할 분리와 [bug-hunter](https://github.com/codexstar69/bug-hunter/tree/b412f9885e3ec074625a88c862c3f5b6724ec3b4)의 검토 범위·판정 분리를 중단 후 재개할 수 있는 두 표 판정에 적용합니다.
- omit · 제공자별 실행 설정, 자동 수정과 후보가 없을 때의 무결함 선언은 제외합니다.
