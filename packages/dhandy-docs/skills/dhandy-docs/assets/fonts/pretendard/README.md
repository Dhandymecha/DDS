# Pretendard v1.3.9

한국어 문서에 실제 사용하는 Regular와 Bold WOFF2 원본 두 파일을 보관한다. 본문·표는 Regular, 굵은 제목·도해는 Bold를 사용한다. 원본 글꼴을 수정하거나 부분집합으로 변환하지 않았다.

- [공식 프로젝트](https://github.com/orioncactus/pretendard)
- [고정 판본 v1.3.9의 Regular](https://github.com/orioncactus/pretendard/blob/v1.3.9/packages/pretendard/dist/web/static/woff2/Pretendard-Regular.woff2)
- [고정 판본 v1.3.9의 Bold](https://github.com/orioncactus/pretendard/blob/v1.3.9/packages/pretendard/dist/web/static/woff2/Pretendard-Bold.woff2)
- [공식 라이선스 원문](https://github.com/orioncactus/pretendard/blob/v1.3.9/LICENSE)

`OFL.txt`는 저작권 표시를 포함한 SIL Open Font License 1.1 원문이다. 다운로드 주소, 크기와 SHA-256은 `source.json`에 기록한다.

HTML 빌더는 글꼴을 data URI로 넣고 같은 style 블록에 라이선스 원문을 보존한다. 결과 HTML은 CDN 접속이나 글꼴 설치 없이 열 수 있으며 PDF 변환도 같은 글꼴을 사용한다. `DDS Pretendard`는 CSS에서 원본 파일을 선택하는 별칭이다. 폰트 파일의 패밀리 이름은 Pretendard 그대로 유지한다.

Chromium 인쇄에서는 정적 두 파일이 Type0 부분집합으로 PDF에 포함되는 것을 확인했다. 가변 글꼴은 같은 원고에서 Type3 묶음으로 출력돼 배포 대상에서 제외했다. 코드 블록의 고정폭 글꼴은 기존 시스템 폰트 규칙을 따른다.
