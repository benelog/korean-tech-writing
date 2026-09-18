#!/usr/bin/env python3
"""한국어 기술 원고에서 금지·주의 표현과 표기 오류 후보를 찾는다.

references/banned-expressions.md 와 references/orthography.md 의 규칙 가운데
정규식으로 잡을 수 있는 것만 검사한다. 결과는 교정 후보 목록이지 판정이 아니다.
'검토' 등급은 문맥에 따라 허용되는 용법이 섞여 있으므로 사람이 한 건씩 판단한다.

사용법:
    python3 lint.py 파일_또는_디렉터리 [...]
    python3 lint.py --summary book/        # 유형별 건수만
    python3 lint.py --level 금지 book/     # 금지 등급만

코드 블록(AsciiDoc ----/...., Markdown ```/~~~), 인라인 코드, URL, AsciiDoc 주석은 검사하지 않는다.
종료 코드: 금지 등급이 하나라도 있으면 1, 아니면 0.
"""

import argparse
import os
import re
import sys
from collections import Counter

# (등급, 유형, 정규식, 설명)
# 등급 '금지': 거의 예외 없이 고친다. 등급 '검토': 문맥을 보고 판단한다.
RULES = [
    # 줄표
    ("금지", "줄표", r"—", "본문 줄표는 괄호·두 문장·콜론으로"),
    # 외래어 오표기 (orthography.md 표의 오른쪽 열)
    ("금지", "외래어", r"어플리케이션", "애플리케이션"),
    ("금지", "외래어", r"컬럼", "칼럼"),
    ("금지", "외래어", r"(?<![가-힣])쉘", "셸"),
    ("금지", "외래어", r"캐쉬", "캐시"),
    ("금지", "외래어", r"쓰레드", "스레드"),
    ("금지", "외래어", r"컨솔", "콘솔"),
    ("금지", "외래어", r"메소드", "메서드"),
    ("금지", "외래어", r"어노테이션|어너테이션", "애너테이션"),
    ("금지", "외래어", r"디렉토리", "디렉터리"),
    ("금지", "외래어", r"스케쥴", "스케줄"),
    ("금지", "외래어", r"메세지", "메시지"),
    ("금지", "외래어", r"시퀸스", "시퀀스"),
    ("금지", "외래어", r"컨텐츠", "콘텐츠"),
    ("금지", "외래어", r"리플랙션", "리플렉션"),
    ("금지", "외래어", r"솔류션", "솔루션"),
    ("금지", "외래어", r"포멧|포맷터", "포맷, 포매터"),
    ("금지", "외래어", r"그래이들", "그레이들"),
    ("금지", "외래어", r"라이센스", "라이선스"),
    ("금지", "외래어", r"써킷", "서킷"),
    ("금지", "외래어", r"인프라스트럭쳐", "인프라스트럭처"),
    ("금지", "외래어", r"라이프싸이클", "라이프사이클"),
    ("금지", "외래어", r"직열화", "직렬화"),
    ("금지", "외래어", r"엔코딩", "인코딩"),
    ("금지", "외래어", r"(?<![가-힣])다커", "도커"),
    ("금지", "외래어", r"태스크릿", "태스클릿"),
    ("금지", "외래어", r"비지니스", "비즈니스"),
    ("금지", "외래어", r"리더쉽", "리더십"),
    ("금지", "외래어", r"메뉴얼", "매뉴얼"),
    ("금지", "외래어", r"매커니즘", "메커니즘"),
    ("금지", "외래어", r"도구 사슬|툴 체인", "툴체인"),
    # 용어·오타
    ("금지", "용어", r"알람", "시계 알람이 아니면 '알림' 또는 '경보'"),
    ("금지", "오타", r"프럼프트", "프롬프트"),
    # 띄어쓰기
    ("금지", "띄어쓰기", r"업그레이드 할", "업그레이드할"),
    ("금지", "띄어쓰기", r"\d+여개", "N여 개"),
    ("금지", "띄어쓰기", r"\d+여년", "N여 년"),
    ("금지", "띄어쓰기", r"덮어 쓰", "덮어쓰다"),
    ("금지", "띄어쓰기", r"못박", "못 박다"),
    ("금지", "띄어쓰기", r"오래 가[다는지고]", "오래가다"),
    ("금지", "띄어쓰기", r"복제구성", "복제 구성"),
    ("금지", "띄어쓰기", r"(?:첫|두|세|네|다섯)번째", "N 번째"),
    ("금지", "띄어쓰기", r"감명깊", "감명 깊게"),
    ("금지", "띄어쓰기", r"그리고 나서", "그러고 나서"),
    ("금지", "맞춤법", r"머리 ?속", "머릿속"),
    ("금지", "맞춤법", r"거에요|되더라구요|드릴께요|이였다|알맞는|않는가|존대말", "거예요·되더라고요·드릴게요·이었다·알맞은·않은가·존댓말"),
    ("금지", "부호", r"[가-힣]\.\.(?!\.)", "마침표 중복"),
    # 비표준 형태
    ("금지", "비표준", r"틀려지|불러와지|문제되[는어었]", "잘못되다·불러오다·문제가 되다"),
    # 은유 동사
    ("검토", "은유동사", r"무너[지진]", "무엇이 어떻게 잘못되는지로"),
    ("검토", "은유동사", r"맞물", "인과·근거·결합·사용 관계로 풀어 쓴다"),
    ("검토", "은유동사", r"가른다|가르는|갈린다|갈리는|갈렸", "나뉜다·구분한다·정한다·~에 달렸다"),
    ("검토", "은유동사", r"터[진지]|터졌", "급증한다·한도를 넘는다"),
    ("검토", "은유동사", r"낡[은아았]", "뒤처진·이전 버전·갱신 전(stale)"),
    ("검토", "은유동사", r"짚어 ?내", "찾아낸다·지적한다"),
    ("검토", "은유동사", r"훑", "읽는다·검색한다·골라 읽는다"),
    ("검토", "은유동사", r"묶[어은인여이일]", "모은다·합친다·나눈다·제한한다·전용 등 실제 동작으로"),
    ("검토", "은유동사", r"스며", "여러 곳에서 쓰인다"),
    ("검토", "은유동사", r"흔드는|흔든다|숨어 있", "실제 변화로"),
    # 공간 은유·추상 명사
    ("검토", "공간은유", r"지점", "부분·곳·대목·어디서 (조립 지점·병목 지점 등 굳은 용어는 허용)"),
    ("검토", "공간은유", r"(?<![가-힣])축(?:[이은을에의도로]|으로|마다)?(?![가-힣])", "기준·원인·항목·줄기 (도표의 축은 허용)"),
    ("검토", "공간은유", r"(?<![가-힣])겹(?![치침])", "개수·실제 관계로 (겹치다는 허용)"),
    ("검토", "공간은유", r"손잡이", "무엇을 어떻게 조작하는지로"),
    ("검토", "공간은유", r"층위", "실제 차이 기준으로"),
    ("검토", "공간은유", r"뼈대", "기본 구조·전체 구조"),
    ("검토", "공간은유", r"이 틀|틀이다|틀을 ", "가리키는 대상으로"),
    ("검토", "가볍다/무겁다", r"가벼[운워웠]|가볍|무거[운워웠]|무겁", "메모리·크기·시간·절차 중 기준을 명시"),
    # 한정·종결
    ("검토", "한정", r"사실상", "굳은 용어가 아니면 삭제하거나 풀어쓴다"),
    ("검토", "종결", r"셈이다|셈입니다", "비유가 아니면 직설 종결"),
    # 번역투
    ("검토", "번역투", r"가진다|가집니다|갖고 있|가지고 있|가지는|가진 ", "~이 있다, ~가 같은"),
    ("검토", "번역투", r"하게 해 ?준다|하게 해 ?줍니다|하게 만든다|하게 만듭니다", "사역 직역"),
    ("검토", "번역투", r"에 의해|에 의한", "능동으로"),
    ("검토", "번역투", r"로부터", "~에서"),
    ("검토", "번역투", r"에 대한|에 대해", "직접 동사·조사로"),
    ("검토", "번역투", r"에서의|에 있어서", "~의, ~에서"),
    ("검토", "번역투", r"필요로 하", "~이 필요하다"),
    ("검토", "번역투", r"지의 여부", "~지"),
    ("검토", "번역투", r"정당화|라고 말할 수 있|더 나쁘게는", "치를 만하다·~이다·심지어"),
    ("검토", "번역투", r"이뤄진다|이루어진다|이뤄집니다|이루어집니다", "불필요한 피동"),
    ("검토", "번역투", r"하고 있다|하고 있습니다", "진행형 남용"),
    # 문장 다듬기
    ("검토", "과거완료", r"했었[다습]", "단절된 과거가 아니면 '했다'"),
    ("검토", "조사", r"(?:데이터베이스|DB|함수|메서드|클래스|객체|모듈|작업|잡|프로그램|프로세스|스레드|클라이언트|서버|시스템|앱|애플리케이션|서비스|코드|테이블|쿼리|브라우저|컨테이너|런타임|라이브러리|프레임워크|컴파일러|스케줄러|워커)에게", "무정물에는 '에'"),
    ("검토", "호응", r"장에서 (?:다시 )?만난", "N장에서 다시 다룬다"),
    ("검토", "막연한 분류", r"여러 갈래|다양한 방법|여러 가지 방법", "개수를 세어 나열"),
]

COMPILED = [(lvl, cat, re.compile(pat), hint) for lvl, cat, pat, hint in RULES]

# 조사 호응 검사: 괄호 병기 뒤 조사는 괄호 앞 한글 단어 기준, 숫자 뒤 조사는 읽는 소리 기준
JOSA_END = r"(?:(?![가-힣])|(?=[도만](?![가-힣])))"  # 조사 뒤에 '도', '만' 보조사가 붙어도 잡는다
PAREN_JOSA = re.compile(r"([가-힣])\(([^()\n]{1,60})\)'?(은|는|이|가|을|를|과|와|으로|로)" + JOSA_END)
DIGIT_JOSA = re.compile(r"(?<![A-Za-z\d%.])(\d+)(은|는|이|가|을|를|과|와|으로|로)" + JOSA_END)
DIGIT_BATCHIM = {"0": True, "1": True, "2": False, "3": True, "4": False,
                 "5": False, "6": True, "7": True, "8": True, "9": False}
DIGIT_RIEUL = {"1", "7", "8"}


def hangul_batchim(ch):
    """받침 종류를 돌려준다: None(없음), 'ㄹ', 또는 '기타'."""
    code = ord(ch) - 0xAC00
    jong = code % 28
    if jong == 0:
        return None
    return "ㄹ" if jong == 8 else "기타"


def digit_batchim(num):
    """숫자를 한자어로 읽었을 때의 받침. 끝이 0이면 십·백·천·만 등이라 받침이 있다."""
    if num.endswith("0") and len(num) > 1:
        return "기타"
    d = num[-1]
    if not DIGIT_BATCHIM[d]:
        return None
    return "ㄹ" if d in DIGIT_RIEUL else "기타"


def josa_ok(batchim, josa):
    if josa in ("은", "이", "을", "과"):
        return batchim is not None
    if josa in ("는", "가", "를", "와"):
        return batchim is None
    if josa == "으로":
        return batchim == "기타"
    if josa == "로":
        return batchim in (None, "ㄹ")
    return True


def josa_hits(text):
    for m in PAREN_JOSA.finditer(text):
        if not josa_ok(hangul_batchim(m.group(1)), m.group(3)):
            yield ("금지", "조사", m.group(0), f"괄호 앞 '{m.group(1)}' 기준으로 조사를 붙인다")
    for m in DIGIT_JOSA.finditer(text):
        if not josa_ok(digit_batchim(m.group(1)), m.group(2)):
            yield ("금지", "조사", m.group(0), "숫자를 읽는 소리의 받침 기준으로 조사를 붙인다")

ADOC_BLOCK_DELIMS = {"----", "....", "++++", "````"}
MD_FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`+[^`]*`+")
URL = re.compile(r"https?://\S+|link:\S+|image::?\S+|include::\S+")


def iter_files(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d != "node_modules"]
                for f in sorted(files):
                    if f.endswith((".adoc", ".md")):
                        yield os.path.join(root, f)
        elif os.path.isfile(p):
            yield p
        else:
            print(f"경고: 없는 경로를 건너뛴다: {p}", file=sys.stderr)


def prose_lines(path):
    """검사 대상 본문 줄만 (줄 번호, 원문, 코드·URL을 제거한 텍스트)로 돌려준다."""
    is_adoc = path.endswith(".adoc")
    in_block = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for no, raw in enumerate(fh, 1):
            line = raw.rstrip("\n")
            stripped = line.strip()
            if is_adoc:
                if stripped in ADOC_BLOCK_DELIMS:
                    in_block = None if in_block == stripped else (stripped if in_block is None else in_block)
                    continue
                if in_block:
                    continue
                if stripped.startswith("//"):
                    continue
            else:
                m = MD_FENCE.match(line)
                if m:
                    in_block = None if in_block == m.group(1) else (m.group(1) if in_block is None else in_block)
                    continue
                if in_block:
                    continue
            text = URL.sub(" ", INLINE_CODE.sub(" ", line))
            yield no, line, text


def scan(path, level_filter):
    hits = []
    for no, line, text in prose_lines(path):
        for lvl, cat, rx, hint in COMPILED:
            if level_filter and lvl != level_filter:
                continue
            for m in rx.finditer(text):
                hits.append((no, lvl, cat, m.group(0), hint, line.strip()))
        if not level_filter or level_filter == "금지":
            for lvl, cat, matched, hint in josa_hits(text):
                hits.append((no, lvl, cat, matched, hint, line.strip()))
    return hits


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help=".adoc/.md 파일 또는 디렉터리")
    ap.add_argument("--summary", action="store_true", help="유형별 건수만 출력")
    ap.add_argument("--level", choices=["금지", "검토"], help="이 등급만 검사")
    ap.add_argument("--width", type=int, default=100, help="줄 발췌 최대 길이")
    args = ap.parse_args()

    counter = Counter()
    banned_total = 0
    for path in iter_files(args.paths):
        hits = scan(path, args.level)
        if not hits:
            continue
        if not args.summary:
            print(f"== {path}")
        for no, lvl, cat, matched, hint, excerpt in hits:
            counter[(lvl, cat, matched)] += 1
            if lvl == "금지":
                banned_total += 1
            if not args.summary:
                ex = excerpt if len(excerpt) <= args.width else excerpt[: args.width] + "…"
                print(f"{path}:{no}: [{lvl}/{cat}] '{matched}' → {hint}\n    {ex}")

    if counter:
        print("\n== 요약 (등급/유형/표현: 건수)")
        for (lvl, cat, matched), n in sorted(counter.items(), key=lambda kv: (kv[0][0], kv[0][1], -kv[1])):
            print(f"  {lvl}/{cat}/{matched}: {n}")
        print(f"  총 {sum(counter.values())}건 (금지 {banned_total}건)")
    else:
        print("검출된 항목이 없다.")
    return 1 if banned_total else 0


if __name__ == "__main__":
    sys.exit(main())
