# korean-tech-writing

한국어 기술 문서(블로그 글, 책 원고)를 작성하고 교정할 때 적용하는 공통 지침을 제공하는 Agent Skill 모음이다.
문체 지침(`korean-tech-writing`)과 AsciiDoc 마크업 규칙(`korean-asciidoc`) 두 스킬로 나뉜다.
아래 저장소들에서 각각 관리하던 글쓰기 지침의 공통분모를 추출했다.

어조(경어체/문어체), 외래어 관례, 마크업 세부 규칙처럼 저장소마다 다른 항목은
각 저장소의 `CLAUDE.md`가 우선하고, 이 스킬은 그 사실을 명시한다.

AsciiDoc 공통 마크업 규칙(한글 조사와 이중 백틱, 코드 블록, 앵커 등)은
별도 스킬 `korean-asciidoc`으로 분리했다. `.adoc` 파일을 다룰 때 문체 스킬과 함께 트리거된다.

## Claude Code에서 사용하기

이 저장소는 Claude Code 플러그인이자 마켓플레이스다. Claude Code 안에서 두 명령이면 설치된다.

```
/plugin marketplace add benelog/korean-tech-writing
/plugin install korean-tech-writing@korean-tech-writing
```

설치하면 스킬이 `korean-tech-writing:korean-tech-writing`과 `korean-tech-writing:korean-asciidoc`
두 이름으로 등록된다. 문체 스킬은 "고쳐줘", "다듬어줘", "교정해줘" 같은 요청이나
`.adoc`·`.md` 원고 편집 시, korean-asciidoc 스킬은 `.adoc` 파일을 다룰 때 자동으로 트리거된다.

### 검사 스크립트

문체 스킬에는 금지·주의 표현과 표기 오류 후보를 찾는 스크립트가 들어 있다.
Python 3만 있으면 되고 다른 의존성은 없다. 결과는 교정 후보 목록이지 판정이 아니다.

```bash
python3 skills/korean-tech-writing/scripts/lint.py book/                  # 금지 + 검토 (기본)
python3 skills/korean-tech-writing/scripts/lint.py --level 금지 book/       # 외래어 오표기·조사 호응처럼 거의 예외 없이 고치는 것만
python3 skills/korean-tech-writing/scripts/lint.py --level 참고 book/       # "~에 대한" 같은 흔한 번역투까지
python3 skills/korean-tech-writing/scripts/lint.py --only 은유동사 book/     # 유형·규칙 id로 좁히기
python3 skills/korean-tech-writing/scripts/lint.py --summary book/          # 규칙별 건수
```

코드 블록, 주석, 인용 블록, 인라인 코드, URL은 건너뛴다. `.adoc` 파일에서는 한글 조사가 바로 붙어
렌더링이 깨지는 단일 백틱·강조 마크업(`` `usage`는 ``, `*벡터*를`)도 잡는다.
금지 등급이 하나라도 있으면 종료 코드 1을 돌려주므로 CI나 git hook에 붙일 수 있다.

저장소마다 다른 결정은 원고 저장소 루트의 `.korean-lint`에 등록한다. 출력의 `[등급/유형:규칙 id]`에 나온 id를 사용한다.

```
# 이 저장소는 '메소드'로 통일했다 (2026-12-05)
disable = 메소드, 어노테이션
# 프로젝트 지침의 의도적 예외: 이 문구와 겹치는 후보는 보고하지 않는다
allow = 조립 지점, 사실상 표준
```

한 줄만 예외로 두려면 바로 앞 줄에 `// korean-lint: ignore 규칙id`(Markdown은 `<!-- korean-lint: ignore -->`)를 추가한다.
`// korean-lint: off`와 `// korean-lint: on` 사이 구간은 통째로 건너뛴다.

### 로컬에서 테스트하기 (git push 전)

```bash
# 플러그인 구조 검증
claude plugin validate ./

# 이 디렉터리를 플러그인으로 로드해서 실행
claude --plugin-dir ./
```

플러그인 파일을 고친 뒤에는 세션 안에서 `/reload-plugins`로 다시 로드할 수 있다.

검사 스크립트를 고쳤으면 회귀 테스트를 돌린다. references의 표기 표와 `→` 예시 쌍이
lint 규칙과 어긋나는지도 함께 검사한다. GitHub Actions에서도 push마다 같은 테스트가 돈다.

```bash
python3 -m unittest discover tests
```

## Codex에서 사용하기

OpenAI Codex CLI는 [Agent Skills 표준](https://developers.openai.com/codex/skills)을 지원하므로
이 저장소의 `SKILL.md`를 수정 없이 그대로 사용할 수 있다.
Codex는 다음 위치에서 스킬을 자동 발견한다(codex-cli 0.146.0 바이너리 기준으로 확인).

- 전역: `~/.codex/skills/` (정확히는 `$CODEX_HOME/skills/`)
- 저장소 수준: `<저장소 루트>/.codex/skills/` (저장소마다 커밋해서 팀과 공유 가능)

설치나 복사는 심볼릭 링크로 한다. 

전역 설치 예:

```bash
git clone git@github.com:benelog/korean-tech-writing.git ~/source/benelog/korean-tech-writing
mkdir -p ~/.codex/skills
ln -s ~/source/benelog/korean-tech-writing/skills/korean-tech-writing ~/.codex/skills/korean-tech-writing
ln -s ~/source/benelog/korean-tech-writing/skills/korean-asciidoc ~/.codex/skills/korean-asciidoc
```

특정 저장소에서만 사용하려면 그 저장소의 `.codex/skills/` 아래에서 심볼릭 링크로 연결한다.

```bash
mkdir -p .codex/skills
ln -s ~/source/benelog/korean-tech-writing/skills/korean-tech-writing .codex/skills/korean-tech-writing
ln -s ~/source/benelog/korean-tech-writing/skills/korean-asciidoc .codex/skills/korean-asciidoc
```

사용 방법:

- **자동 트리거**: 프롬프트가 스킬 description과 맞으면 Codex가 알아서 로드한다.
- **명시적 호출**: 세션에서 `$korean-tech-writing`을 입력하거나 `/skills`로 목록을 확인한다.
- 스킬이 보이지 않으면 Codex를 재시작한다.

Codex 버전에 따라 탐색 경로가 다를 수 있다(일부 문서는 `.agents/skills/`를 안내한다).
스킬이 발견되지 않으면 두 경로에 모두 링크를 두거나 `codex --version`을 확인한다.
