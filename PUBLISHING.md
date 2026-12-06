# GitHub에 올리기

파일별 공개 범위를 확인한 후 GitHub에서 빈 저장소를 만들고, 이 디렉터리에서 실행합니다. 계정 이름은 `YOUR_GITHUB_ACCOUNT`를 교체합니다.

```sh
git status --short
git add --all
git diff --cached --stat
git diff --cached --check
git commit -m "Prepare comment-lab portfolio release"
git remote add origin https://github.com/YOUR_GITHUB_ACCOUNT/comment-lab.git
git push -u origin main
```

Push 전에 스테이지에 인증정보, 데이터, 로그, 생성된 미디어, 사전 계산 임베딩, 원본 Git 참조가 포함되지 않았는지 확인합니다. 커밋 작성자 이메일을 공개하려면 그 표시 범위도 확인합니다.
