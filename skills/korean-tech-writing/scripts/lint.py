#!/usr/bin/env python3
"""한국어 기술 원고에서 금지·주의 표현과 표기 오류 후보를 찾는다.

references/banned-expressions.md 와 references/orthography.md 의 규칙 가운데
정규식으로 잡을 수 있는 것만 검사한다. 결과는 교정 후보 목록이지 판정이 아니다.

등급:
    금지  거의 예외 없이 고친다. 하나라도 있으면 종료 코드 1.
    검토  문맥에 따라 허용되는 용법이 섞여 있다. 한 건씩 판단한다.
    참고  흔히 자연스럽게 쓰이는 번역투. 기본 출력에서 빠지고 --level 참고로 본다.

사용법:
    python3 lint.py 파일_또는_디렉터리 [...]
    python3 lint.py --level 금지 book/          # 금지 등급만
    python3 lint.py --level 참고 book/          # 참고 등급까지 전부
    python3 lint.py --only 은유동사,공간은유 book/  # 유형 또는 규칙 id로 좁히기
    python3 lint.py --disable 메소드 book/       # 규칙 끄기
    python3 lint.py --summary book/             # 규칙별 건수만

저장소 설정 파일 .korean-lint (현재 디렉터리에서 위로 올라가며 찾는다):
    # 이 저장소는 '메소드'로 통일했다
    disable = 메소드, 어노테이션
    # 의도적으로 남긴 표현: 이 문구와 겹치는 후보는 보고하지 않는다
    allow = 조립 지점, 사실상 표준

원고 안의 무시 주석 (AsciiDoc은 //, Markdown은 <!-- -->):
    // korean-lint: ignore            바로 다음 줄 전체를 건너뛴다
    // korean-lint: ignore 메소드,축   바로 다음 줄에서 이 규칙만 건너뛴다
    // korean-lint: off ... // korean-lint: on   사이 구간을 건너뛴다

코드 블록, 주석, 인용 블록(AsciiDoc ____), 인라인 코드, URL은 검사하지 않는다.
"""

import argparse
import os
import re
import sys
from collections import Counter, namedtuple

LEVELS = ("금지", "검토", "참고")  # 앞쪽일수록 엄격하다

# (규칙 id, 등급, 유형, 정규식, 설명)
# id는 --disable, --only, .korean-lint, 무시 주석에서 규칙을 가리키는 이름이다.
RULES = [
    # 줄표
    ("줄표", "금지", "줄표", r"—", "본문 줄표는 괄호·두 문장·콜론으로"),
    # 외래어 오표기 (orthography.md 외래어 표의 오른쪽 열)
    ("어플리케이션", "금지", "외래어", r"어플리케이션", "애플리케이션"),
    ("컬럼", "금지", "외래어", r"컬럼", "칼럼"),
    ("쉘", "금지", "외래어", r"(?<![가-힣])쉘", "셸"),
    ("캐쉬", "금지", "외래어", r"캐쉬", "캐시"),
    ("쓰레드", "금지", "외래어", r"쓰레드", "스레드"),
    ("컨솔", "금지", "외래어", r"컨솔", "콘솔"),
    ("메소드", "금지", "외래어", r"메소드", "메서드"),
    ("어노테이션", "금지", "외래어", r"어노테이션|어너테이션", "애너테이션"),
    ("디렉토리", "금지", "외래어", r"디렉토리", "디렉터리"),
    ("스케쥴", "금지", "외래어", r"스케쥴", "스케줄"),
    ("메세지", "금지", "외래어", r"메세지", "메시지"),
    ("시퀸스", "금지", "외래어", r"시퀸스", "시퀀스"),
    ("컨텐츠", "금지", "외래어", r"컨텐츠", "콘텐츠"),
    ("리플랙션", "금지", "외래어", r"리플랙션", "리플렉션"),
    ("솔류션", "금지", "외래어", r"솔류션", "솔루션"),
    ("포멧", "금지", "외래어", r"포멧", "포맷"),
    ("포맷터", "금지", "외래어", r"포맷터", "포매터"),
    ("그래이들", "금지", "외래어", r"그래이들", "그레이들"),
    ("라이센스", "금지", "외래어", r"라이센스", "라이선스"),
    ("써킷", "금지", "외래어", r"써킷", "서킷"),
    ("인프라스트럭쳐", "금지", "외래어", r"인프라스트럭쳐", "인프라스트럭처"),
    ("라이프싸이클", "금지", "외래어", r"라이프싸이클", "라이프사이클"),
    ("직열화", "금지", "외래어", r"직열화", "직렬화"),
    ("엔코딩", "금지", "외래어", r"엔코딩", "인코딩"),
    ("다커", "금지", "외래어", r"(?<![가-힣])다커", "도커"),
    ("태스크릿", "금지", "외래어", r"태스크릿", "태스클릿"),
    ("비지니스", "금지", "외래어", r"비지니스", "비즈니스"),
    ("리더쉽", "금지", "외래어", r"리더쉽", "리더십"),
    ("메뉴얼", "금지", "외래어", r"메뉴얼", "매뉴얼"),
    ("매커니즘", "금지", "외래어", r"매커니즘", "메커니즘"),
    ("툴 체인", "금지", "외래어", r"툴 체인", "툴체인"),
    ("도구 사슬", "금지", "외래어", r"도구 사슬", "툴체인"),
    # 고유명사 (orthography.md 고유명사 표의 오른쪽 열)
    ("애브러햄", "금지", "고유명사", r"애브러햄", "에이브러햄"),
    ("뉴톤", "금지", "고유명사", r"뉴톤", "뉴턴"),
    ("워싱톤", "금지", "고유명사", r"워싱톤", "워싱턴"),
    ("모짜르트", "금지", "고유명사", r"모짜르트", "모차르트"),
    ("멜서스", "금지", "고유명사", r"멜서스", "맬서스"),
    ("엑센츄어", "금지", "고유명사", r"엑센츄어", "액센츄어"),
    ("아이파드", "금지", "고유명사", r"아이파드", "아이팟"),
    # 용어·오타
    ("알람", "금지", "용어", r"알람", "시계 알람이 아니면 '알림' 또는 '경보'"),
    ("SQL 문장", "검토", "용어", r"SQL ?문장", "SQL 구문"),
    ("프럼프트", "금지", "오타", r"프럼프트", "프롬프트"),
    # 띄어쓰기
    ("업그레이드 할", "금지", "띄어쓰기", r"업그레이드 할", "업그레이드할"),
    ("여개", "금지", "띄어쓰기", r"\d+여개", "N여 개"),
    ("여년", "금지", "띄어쓰기", r"\d+여년", "N여 년"),
    ("덮어 쓰다", "금지", "띄어쓰기", r"덮어 쓰", "덮어쓰다"),
    ("못박다", "금지", "띄어쓰기", r"못박", "못 박다"),
    ("오래 가다", "금지", "띄어쓰기", r"오래 (?:가[다는지고며]|간다|갈|갔)", "오래가다"),
    ("복제구성", "금지", "띄어쓰기", r"복제구성", "복제 구성"),
    ("번째", "금지", "띄어쓰기", r"(?:첫|두|세|네|다섯|여섯|일곱|여덟|아홉|열)번째", "N 번째"),
    ("감명깊다", "금지", "띄어쓰기", r"감명깊", "감명 깊게"),
    ("그리고 나서", "금지", "띄어쓰기", r"그리고 나서", "그러고 나서"),
    ("외", "금지", "띄어쓰기", r"[A-Za-z0-9]외(?=의|에|는|도)", "영문·숫자 뒤 '외'는 띄운다(RDB 외의)"),
    ("가능한 한", "금지", "맞춤법", r"가능한 (?:빨리|많이|적게|자주|일찍|빠르게|짧게|줄이|피하|피해)", "가능한 한"),
    ("안 되다", "검토", "띄어쓰기", r"(?<![가-힣])안(?:되[었는어고지]|됐|된다|돼)", "불가의 뜻이면 '안 되다'('안되다'는 '안쓰럽다')"),
    # 맞춤법
    ("머릿속", "금지", "맞춤법", r"머리 ?속(?![도성])", "머릿속"),
    ("거에요", "금지", "맞춤법", r"거에요", "거예요"),
    ("더라구요", "금지", "맞춤법", r"더라구요", "더라고요"),
    ("알맞는", "금지", "맞춤법", r"알맞는", "알맞은"),
    ("않는가", "금지", "맞춤법",
     r"(?:적절하|중요하|필요하|가능하|충분하|분명하|명확하|좋|옳|같|낫|많|쉽|어렵)지 않는가",
     "형용사 뒤에는 '않은가'(동사 뒤의 '않는가'는 맞다)"),
    ("존대말", "금지", "맞춤법", r"존대말", "존댓말"),
    ("꺼려하다", "금지", "맞춤법", r"꺼려 ?하", "꺼리다"),
    ("마침표 중복", "금지", "부호", r"[가-힣]\.\.(?!\.)", "마침표 중복"),
    # 비표준 형태
    ("틀려지다", "금지", "비표준", r"틀려지", "잘못되다"),
    ("불러와지다", "금지", "비표준", r"불러와지", "불러오다"),
    ("문제되다", "금지", "비표준", r"문제되[는어었고지]|문제된", "문제가 되다"),
    # 은유 동사
    ("무너지다", "검토", "은유동사", r"무너[지진졌]", "무엇이 어떻게 잘못되는지로"),
    ("맞물리다", "검토", "은유동사", r"맞물", "인과·근거·결합·사용 관계로 풀어 쓴다"),
    ("가르다", "검토", "은유동사", r"가른다|가르는|(?<!헷)(?:갈린다|갈리는|갈렸)", "나뉜다·구분한다·결정한다·~에 달렸다"),
    ("터지다", "검토", "은유동사", r"(?<![가-힣])터(?:[지진]|졌)", "급증한다·한도를 넘는다"),
    ("낡다", "검토", "은유동사", r"낡[은아았는]", "뒤처진·이전 버전·갱신 전(stale)"),
    ("짚어 내다", "검토", "은유동사", r"짚어 ?내", "찾아낸다·지적한다"),
    ("훑다", "검토", "은유동사", r"훑", "읽는다·검색한다·골라 읽는다"),
    ("묶다", "검토", "은유동사", r"(?<!한데 )(?<!하나로 )(?<!단위로 )(?<!트랜잭션으로 )묶(?!음)", "모은다·합친다·나눈다·제한한다·전용 등 실제 동작으로"),
    ("스미다", "검토", "은유동사", r"스며", "여러 곳에서 쓰인다"),
    ("흔들다", "검토", "은유동사", r"흔드는|흔든다", "실제 변화로"),
    ("숨어 있다", "검토", "은유동사", r"숨어 있", "실제 변화로"),
    ("얹다", "검토", "은유동사", r"얹", "내부에서 사용한다·추가한다"),
    ("끼어들다", "검토", "은유동사", r"끼어[들드든]|(?:바꿔|갈아) ?끼", "섞인다·포함된다·교체한다 (끼워 넣다는 허용)"),
    ("걷어 내다", "검토", "은유동사", r"걷어 ?[내낸낼냈]", "제거한다"),
    # 뜻이 넓은 동사
    ("정하다", "검토", "다의동사", r"(?<![가-힣])정(?:하|한|할|했|해|합니다)", "결정·확정·설정·지정·규정·좌우 중 실제 동작으로"),
    ("따지다", "검토", "다의동사", r"(?<![가-힣])따[지진질졌져]", "반박한다·확인한다·계산한다·비교한다"),
    ("읽히다", "검토", "다의동사", r"읽[히힌힐혔]|로 읽을 수|(?:의도|흐름|맥락)[을를] 읽", "해석된다·이해된다·파악한다"),
    ("남다", "검토", "다의동사", r"(?<![가-힣])남(?:는|습니다|아 ?있|았)", "든다·줄지 않는다·기록되어 있다·발견되지 않는다 (남은 시간·용량은 허용)"),
    # '재고(在庫)', '재지정', '재보증', '재면접' 같은 다른 낱말은 잡지 않는다.
    ("재다", "검토", "다의동사",
     r"(?<![가-힣])(?:재(?:는|면(?![가-힣])|려[고는면]|어(?![가-힣])|어서|지 [않못]| [보봤봐]|봤|봐)|잰(?![가-힣])|잰다|잴|쟀|잽니다)",
     "측정한다·비교한다"),
    ("담다", "참고", "다의동사", r"(?<![가-힣])담(?:는|고|은|을|아|았|습니다|긴|겨|기|길|겼|지)", "저장한다·표현한다·포함한다"),
    ("쓰다", "참고", "다의동사",
     r"(?<![가-힣])(?:쓴다|씁니다|쓰는|쓰고|쓰면|쓰지|쓰려|쓰라|쓰되|쓰더|쓸(?![모데])|썼|써서|써야|써도|쓰인|쓰이|쓰여|쓰였)",
     "사용한다·작성한다·명시한다·소비한다"),
    ("적다", "참고", "다의동사", r"(?<![가-힣])(?:적는|적어 ?[두둔둘놓]|적혀|적힌)|라고 적|에 적(?:어야|을)", "작성한다·기술한다·명시한다"),
    ("사정이 다르다", "검토", "빈 서술", r"사정이 (?:다르|다릅|달라|달랐)|차이가 드러[나난납날]", "무엇이 어떻게 다른지를 직접 서술"),
    # 공간 은유·추상 명사
    ("지점", "검토", "공간은유",
     r"(?<!조립 )(?<!발생 )(?<!확장 )(?<!병목 )(?<!재시작 )(?<!실패한 )(?<!프랜차이즈 )지점", "부분·곳·대목·어디서 (조립 지점·병목 지점 등 굳은 용어는 허용)"),
    ("축", "검토", "공간은유", r"(?<![가-힣])축(?:[이은을에의도로]|으로|마다)?(?![가-힣])", "기준·원인·항목·줄기 (도표의 축은 허용)"),
    ("겹", "검토", "공간은유", r"(?<!겹)(?<!한 )(?<!두 )(?<!세 )(?<!네 )겹(?![치침쳐친쳤칠칩겹])", "개수·실제 관계로 (겹치다·겹겹이·N 겹은 허용)"),
    ("손잡이", "검토", "공간은유", r"손잡이", "무엇을 어떻게 조작하는지로"),
    ("층위", "검토", "공간은유", r"층위", "실제 차이 기준으로"),
    ("뼈대", "검토", "공간은유", r"뼈대", "기본 구조·전체 구조"),
    ("틀", "검토", "공간은유", r"(?<![가-힣])이 틀(?![리렸린릴려])|틀이다|틀을 ", "가리키는 대상으로"),
    ("밑바탕", "검토", "공간은유", r"밑바탕", "실제 하는 일로"),
    ("가볍다", "검토", "가볍다/무겁다", r"가벼[운워웠]|가볍|무거[운워웠]|무겁", "메모리·크기·시간·절차 중 기준을 명시"),
    # 한정·종결
    ("사실상", "검토", "한정", r"사실상(?!의? 표준)", "굳은 용어가 아니면 삭제하거나 풀어쓴다"),
    ("셈이다", "검토", "종결", r"(?<![덧뺄곱눗])(?:셈이다|셈입니다)", "비유가 아니면 직설 종결"),
    # 번역투
    ("가진다", "검토", "번역투", r"가진다|가집니다|갖는다|갖습니다", "~이 있다, ~가 같은"),
    ("갖고 있다", "참고", "번역투", r"갖고 있|가지고 있|[을를] 가지는|(?<![가-힣])가진 ", "~이 있다, ~가 같은"),
    ("하게 해 준다", "검토", "번역투", r"하게 해 ?준다|하게 해 ?줍니다|하게 만든다|하게 만듭니다", "사역 직역"),
    ("에 의해", "검토", "번역투", r"에 의해|에 의한", "능동으로"),
    ("에 있어서", "검토", "번역투", r"(?<![안밖위속앞뒤곳])에 있어서", "~에서"),
    ("필요로 하다", "검토", "번역투", r"필요로 하", "~이 필요하다"),
    ("지의 여부", "검토", "번역투", r"지의 여부", "~지"),
    ("정당화", "검토", "번역투", r"정당화", "치를 만하다"),
    ("라고 말할 수 있다", "검토", "번역투", r"라고 말할 수 있", "~이다"),
    ("더 나쁘게는", "검토", "번역투", r"더 나쁘게는", "심지어"),
    ("이뤄진다", "검토", "번역투", r"(?<!로 )(?:이뤄진다|이루어진다|이뤄집니다|이루어집니다)", "불필요한 피동 ('~로 이루어진다'는 구성이라 허용)"),
    ("로부터", "참고", "번역투", r"로부터", "~에서"),
    ("에 대한", "참고", "번역투", r"에 대한|에 대해", "직접 동사·조사로"),
    ("에서의", "참고", "번역투", r"에서의", "~의, ~에서"),
    ("하고 있다", "참고", "번역투", r"하고 있다|하고 있습니다", "진행형 남용"),
    # 문장 다듬기
    ("했었다", "검토", "과거완료", r"했었[다습]", "단절된 과거가 아니면 '했다'"),
    ("에게", "검토", "조사",
     r"(?:데이터베이스|DB|함수|메서드|클래스|객체|모듈|작업|잡|프로그램|프로세스|스레드|클라이언트|서버|시스템|앱"
     r"|애플리케이션|서비스|코드|테이블|쿼리|브라우저|컨테이너|런타임|라이브러리|프레임워크|컴파일러|스케줄러|워커)에게",
     "무정물에는 '에'"),
    ("다시 만난다", "검토", "호응", r"장에서 (?:다시 )?만난", "N장에서 다시 다룬다"),
    ("막연한 분류", "검토", "막연한 분류", r"여러 갈래|다양한 방법|여러 가지 방법", "개수를 세어 나열"),
]

# 정규식 하나로 표현하지 못해 코드로 검사하는 규칙: id → (등급, 유형)
CUSTOM_RULES = {
    "괄호 조사": ("금지", "조사"),
    "숫자 조사": ("금지", "조사"),
    "ㄹ께요": ("금지", "맞춤법"),
    "이였다": ("검토", "맞춤법"),
    "백틱 조사": ("금지", "AsciiDoc"),
    "강조 조사": ("금지", "AsciiDoc"),
}

Rule = namedtuple("Rule", "id lvl cat rx hint")
Hit = namedtuple("Hit", "no id lvl cat matched hint line")

COMPILED = [Rule(rid, lvl, cat, re.compile(pat), hint) for rid, lvl, cat, pat, hint in RULES]

# 조사 호응 검사: 괄호 병기 뒤 조사는 괄호 앞 한글 단어 기준, 숫자 뒤 조사는 읽는 소리 기준
JOSA_END = r"(?:(?![가-힣])|(?=[도만](?![가-힣])))"  # 조사 뒤에 '도', '만' 보조사가 붙어도 잡는다
PAREN_JOSA = re.compile(r"([가-힣])\(([^()\n]{1,60})\)'?(은|는|이|가|을|를|과|와|으로|로)" + JOSA_END)
# 숫자 앞에 영문자가 붙거나(H2, EC2) 영단어가 오면(Type 3, Python 3) 영어로 읽을 수 있어 건너뛴다.
# 쪽수 표기 p186은 검사한다.
DIGIT_JOSA = re.compile(r"(?:(?<![A-Za-z\d%.])|(?<=(?<![A-Za-z])[pP]))(?<![A-Za-z] )(\d+)(은|는|이|가|을|를|과|와|으로|로)" + JOSA_END)
DIGIT_BATCHIM = {"0": True, "1": True, "2": False, "3": True, "4": False,
                 "5": False, "6": True, "7": True, "8": True, "9": False}
DIGIT_RIEUL = {"1", "7", "8"}
RIEUL_KKEYO = re.compile(r"([가-힣])께요")
I_YEOTDA = re.compile(r"([가-힣])(?<![넓길높깊놀])이였")  # 넓이·길이·높이·깊이·놀이는 낱말

# AsciiDoc constrained 마크업 바로 앞뒤에 한글이 붙으면 렌더링되지 않는다
BACKTICK_PAIR = re.compile(r"(`+)([^`\n]+?)\1(?!`)")
CONSTRAINED_EMPH = [
    re.compile(r"(?<![\w*\\])\*(?=[^\s*])[^*\n]*?[^\s*]\*(?!\*)(?=[가-힣])"),
    re.compile(r"(?<![\w_\\])_(?=[^\s_])[^_\n]*?[^\s_]_(?!_)(?=[가-힣])"),
]


def hangul_batchim(ch):
    """받침 종류를 돌려준다: None(없음), 'ㄹ', 또는 '기타'."""
    code = ord(ch) - 0xAC00
    if not 0 <= code < 11172:
        return None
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


def custom_hits(text, markup_text):
    """(id, 일치 문자열, 설명, 시작, 끝)을 낸다. markup_text는 .adoc일 때만 주어진다."""
    for m in PAREN_JOSA.finditer(text):
        if not josa_ok(hangul_batchim(m.group(1)), m.group(3)):
            yield ("괄호 조사", m.group(0), f"괄호 앞 '{m.group(1)}' 기준으로 조사를 붙인다", m.start(), m.end())
    for m in DIGIT_JOSA.finditer(text):
        if not josa_ok(digit_batchim(m.group(1)), m.group(2)):
            yield ("숫자 조사", m.group(0), "숫자를 읽는 소리의 받침 기준으로 조사를 붙인다", m.start(), m.end())
    for m in RIEUL_KKEYO.finditer(text):
        if hangul_batchim(m.group(1)) == "ㄹ":
            yield ("ㄹ께요", m.group(0), "-ㄹ게요", m.start(), m.end())
    for m in I_YEOTDA.finditer(text):
        if hangul_batchim(m.group(1)) is not None:
            yield ("이였다", m.group(0),
                   "받침 뒤 서술격 조사는 '이었다'(문법이었다). '고양이였다'처럼 '이'로 끝나는 낱말이면 그대로",
                   m.start(), m.end())
    if markup_text is None:
        return
    for m in BACKTICK_PAIR.finditer(markup_text):
        if len(m.group(1)) != 1:
            continue
        before = markup_text[m.start() - 1] if m.start() > 0 else ""
        after = markup_text[m.end()] if m.end() < len(markup_text) else ""
        if re.match(r"[가-힣]", before) or re.match(r"[가-힣]", after):
            yield ("백틱 조사", m.group(0) + after, "한글이 붙는 자리는 ``이중 백틱``으로", m.start(), m.end())
    emph_text = blank(INLINE_CODE, markup_text)
    for rx in CONSTRAINED_EMPH:
        for m in rx.finditer(emph_text):
            yield ("강조 조사", m.group(0), "한글이 붙는 자리는 **이중 기호**로(굵게는 프로젝트 지침 확인)",
                   m.start(), m.end())


INLINE_CODE = re.compile(r"`+[^`]*`+")
URL = re.compile(r"https?://\S+|link:\S+|image::?\S+|include::\S+|xref:\S+")
# 구분자 줄로 감싼 AsciiDoc 블록 가운데 검사하지 않는 것: 소스·리터럴·패스스루·주석·인용
ADOC_SKIP_DELIM = re.compile(r"^(-{4,}|\.{4,}|\+{4,}|/{4,}|_{4,}|`{3,}\S*)$")
ADOC_META = re.compile(r"^(?::[^\s:][^:]*:|\[.*\]$)")  # 속성 선언(:toc:), 블록 속성([source,java])
MD_FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
DIRECTIVE = re.compile(r"korean-lint:\s*(ignore|off|on)\b(.*?)\s*(?:-->|$)")


def blank(rx, s):
    """일치 부분을 같은 길이의 공백으로 바꿔 열 위치를 유지한다."""
    return rx.sub(lambda m: " " * len(m.group(0)), s)


def split_tokens(s):
    return {t.strip() for t in re.split(r"[,\n]", s) if t.strip()}


def prose_lines(lines, is_adoc):
    """검사 대상 본문 줄만 (줄 번호, 원문, 무시할 규칙 집합)으로 돌려준다."""
    in_block = None  # adoc: 닫는 구분자 문자열, md: (문자, 길이) 또는 "front"
    in_comment = False  # Markdown 여러 줄 HTML 주석
    pending = None
    off = False

    def directive(line):
        nonlocal pending, off
        m = DIRECTIVE.search(line)
        if not m:
            return
        kind, rest = m.group(1), m.group(2)
        if kind == "ignore":
            pending = split_tokens(rest) or {"*"}
        else:
            off = kind == "off"

    for no, raw in enumerate(lines, 1):
        line = raw.rstrip("\n")
        stripped = line.strip()
        if is_adoc:
            if in_block:
                if stripped == in_block:
                    in_block = None
                continue
            if ADOC_SKIP_DELIM.match(stripped):
                in_block = re.match(r"^(\S)\1*", stripped).group(0) if stripped.startswith("`") else stripped
                continue
            if stripped.startswith("//"):
                directive(stripped)
                continue
            if ADOC_META.match(stripped):
                continue
        else:
            if no == 1 and stripped == "---":
                in_block = "front"
                continue
            if in_block == "front":
                if stripped in ("---", "..."):
                    in_block = None
                continue
            if in_comment:
                directive(stripped)
                if "-->" in stripped:
                    in_comment = False
                continue
            if in_block:
                ch, n = in_block
                if re.fullmatch(re.escape(ch) + "{%d,}" % n, stripped):
                    in_block = None
                continue
            m = MD_FENCE.match(line)
            if m:
                in_block = (m.group(1)[0], len(m.group(1)))
                continue
            if stripped.startswith("<!--"):
                directive(stripped)
                if "-->" not in stripped:
                    in_comment = True
                continue
        if not stripped:
            continue
        if off:
            pending = None
            continue
        ignore, pending = pending, None
        yield no, line, ignore or set()


class Config:
    def __init__(self, min_level="검토", disabled=(), only=(), allow=()):
        self.min_level = min_level
        self.disabled = set(disabled)
        self.only = set(only)
        self.allow = [a for a in allow if a]

    def active(self, rid, lvl, cat):
        if LEVELS.index(lvl) > LEVELS.index(self.min_level):
            return False
        if rid in self.disabled or cat in self.disabled:
            return False
        return not self.only or rid in self.only or cat in self.only

    def allowed(self, line, start, end):
        for phrase in self.allow:
            i = line.find(phrase)
            while i != -1:
                if i < end and start < i + len(phrase):  # 문구와 겹치면 숨긴다("첫째 축"이 "축은"을 덮도록)
                    return True
                i = line.find(phrase, i + 1)
        return False


def known_tokens():
    ids = {r.id for r in COMPILED} | set(CUSTOM_RULES)
    cats = {r.cat for r in COMPILED} | {cat for _, cat in CUSTOM_RULES.values()}
    return ids | cats


def read_config_file(path):
    disabled, allow = set(), []
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            if key == "disable":
                disabled |= split_tokens(value)
            elif key == "allow":
                allow += sorted(split_tokens(value), key=len, reverse=True)
            else:
                print(f"경고: {path}: 알 수 없는 설정 '{key}'", file=sys.stderr)
    return disabled, allow


def find_config_file(start):
    d = os.path.abspath(start)
    while True:
        p = os.path.join(d, ".korean-lint")
        if os.path.isfile(p):
            return p
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def scan_lines(lines, is_adoc, cfg):
    hits = []
    for no, line, ignore in prose_lines(lines, is_adoc):
        no_url = blank(URL, line)
        text = blank(INLINE_CODE, no_url)
        cands = []
        for r in COMPILED:
            if cfg.active(r.id, r.lvl, r.cat):
                for m in r.rx.finditer(text):
                    cands.append((r.id, r.lvl, r.cat, m.group(0), r.hint, m.start(), m.end()))
        for rid, matched, hint, s, e in custom_hits(text, no_url if is_adoc else None):
            lvl, cat = CUSTOM_RULES[rid]
            if cfg.active(rid, lvl, cat):
                cands.append((rid, lvl, cat, matched, hint, s, e))
        for rid, lvl, cat, matched, hint, s, e in cands:
            if "*" in ignore or rid in ignore or cat in ignore:
                continue
            if cfg.allowed(line, s, e):
                continue
            hits.append(Hit(no, rid, lvl, cat, matched, hint, line.strip()))
    return hits


def scan(path, cfg):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return scan_lines(fh.read().splitlines(), path.endswith(".adoc"), cfg)


def iter_files(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "node_modules")
                for f in sorted(files):
                    if f.endswith((".adoc", ".md")):
                        yield os.path.join(root, f)
        elif os.path.isfile(p):
            yield p
        else:
            print(f"경고: 없는 경로를 건너뛴다: {p}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help=".adoc/.md 파일 또는 디렉터리")
    ap.add_argument("--summary", action="store_true", help="규칙별 건수만 출력")
    ap.add_argument("--level", choices=LEVELS, default="검토", help="이 등급까지 검사 (기본: 검토)")
    ap.add_argument("--only", default="", help="이 유형·규칙 id만 검사 (쉼표로 구분)")
    ap.add_argument("--disable", default="", help="이 유형·규칙 id를 끈다 (쉼표로 구분)")
    ap.add_argument("--config", help="설정 파일 경로 (기본: 위로 올라가며 .korean-lint를 찾는다)")
    ap.add_argument("--no-config", action="store_true", help="설정 파일을 읽지 않는다")
    ap.add_argument("--width", type=int, default=100, help="줄 발췌 최대 길이")
    args = ap.parse_args()

    disabled, allow = set(), []
    config_path = None if args.no_config else (args.config or find_config_file(os.getcwd()))
    if config_path:
        disabled, allow = read_config_file(config_path)
    disabled |= split_tokens(args.disable)
    only = split_tokens(args.only)
    unknown = (disabled | only) - known_tokens()
    if unknown:
        print(f"경고: 없는 규칙·유형: {', '.join(sorted(unknown))}", file=sys.stderr)
    cfg = Config(args.level, disabled, only, allow)

    counter = Counter()
    banned_total = 0
    for path in iter_files(args.paths):
        hits = scan(path, cfg)
        if hits and not args.summary:
            print(f"== {path}")
        for h in hits:
            counter[(h.lvl, h.cat, h.id)] += 1
            if h.lvl == "금지":
                banned_total += 1
            if not args.summary:
                ex = h.line if len(h.line) <= args.width else h.line[: args.width] + "…"
                print(f"{path}:{h.no}: [{h.lvl}/{h.cat}:{h.id}] '{h.matched}' → {h.hint}\n    {ex}")

    if counter:
        print("\n== 요약 (등급/유형:규칙 id 건수)")
        order = sorted(counter.items(), key=lambda kv: (LEVELS.index(kv[0][0]), kv[0][1], -kv[1]))
        for (lvl, cat, rid), n in order:
            print(f"  {lvl}/{cat}:{rid} {n}")
        print(f"  총 {sum(counter.values())}건 (금지 {banned_total}건)")
        if config_path:
            print(f"  설정: {config_path}")
    else:
        print("검출된 항목이 없다.")
    return 1 if banned_total else 0


if __name__ == "__main__":
    sys.exit(main())
