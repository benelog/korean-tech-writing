"""lint.py 회귀 테스트. 실행: python3 -m unittest discover tests"""

import importlib.util
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "korean-tech-writing"
REFS = SKILL / "references"

_spec = importlib.util.spec_from_file_location("lint", SKILL / "scripts" / "lint.py")
lint = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lint)


def ids(text, adoc=False, level="참고", **cfg):
    config = lint.Config(min_level=level, **cfg)
    return {h.id for h in lint.scan_lines(text.splitlines(), adoc, config)}


class MustHit(unittest.TestCase):
    CASES = [
        ("어플리케이션 서버", "어플리케이션"),
        ("메소드를 호출한다", "메소드"),
        ("포맷터를 쓴다", "포맷터"),
        ("뉴톤의 법칙", "뉴톤"),
        ("요청을 한 배치로 묶는다", "묶다"),
        ("둘을 묶고", "묶다"),
        ("셋을 묶었다", "묶다"),
        ("커넥션에 묶여 있다", "묶다"),
        ("트래픽이 터지면", "터지다"),
        ("여러 겹의 지식", "겹"),
        ("이 틀을 쓰면", "틀"),
        ("보행률(cadence)를 잰다", "괄호 조사"),
        ("우라늄 235은", "숫자 조사"),
        ("p186와도 비교한다", "숫자 조사"),
        ("문법이였다", "이였다"),
        ("알려드릴께요", "ㄹ께요"),
        ("적절하지 않는가", "않는가"),
        ("역할을 꺼려하는 사람", "꺼려하다"),
        ("가능한 빨리 끝낸다", "가능한 한"),
        ("RDB외의 저장소", "외"),
        ("그건 안되었다", "안 되다"),
        ("하고 싶어 하더라구요", "더라구요"),
        ("머리속에 그린다", "머릿속"),
        ("문제되는 부분", "문제되다"),
        ("오래 간다", "오래 가다"),
        ("여섯번째 항목", "번째"),
        ("질문에 대한 답", "에 대한"),
        ("기능을 가진다", "가진다"),
        ("같은 id를 가진 요소", "갖고 있다"),
        ("특성을 여럿 갖고 있다", "갖고 있다"),
        ("의미를 가지는 값", "갖고 있다"),
        ("실패 보고는 t를 통해 이뤄진다", "이뤄진다"),
        ("이 셋을 묶어 관측성이라 부른다", "묶다"),
        ("어느 지점에서 실패했나", "지점"),
        ("사실상 0이다", "사실상"),
        ("확장된 셈이다", "셈이다"),
        ("무엇이 좋은지는 검증자 수로 갈린다", "가르다"),
        # 뜻이 넓은 동사
        ("무엇을 만들지 정한다", "정하다"),
        ("정해진 시도 횟수 안에", "정하다"),
        ("스펙이 정하지 않은 결과", "정하다"),
        ("통일 방향을 정했으면", "정하다"),
        ("값을 정합니다", "정하다"),
        ("이 주장을 따져 보자", "따지다"),
        ("비용을 따지면", "따지다"),
        ("코드를 버리자는 뜻으로 읽힌다", "읽히다"),
        ("강조로 읽을 수 있다", "읽히다"),
        ("의도를 읽는다", "읽히다"),
        ("비용이 남는다", "남다"),
        ("결정이 코드에 남아 있다", "남다"),
        ("캐시를 쓴다", "쓰다"),
        ("토큰을 더 쓰는 방식", "쓰다"),
        ("스펙에 3초라고 적었다", "적다"),
        ("문서에 적어 둔다", "적다"),
        ("``BigDecimal``을 쓰라고 권고한다", "쓰다"),
        ("규칙을 문서에 적어야 한다", "적다"),
        ("속도 차이를 잰 벤치마크", "재다"),
        ("시간을 잰다", "재다"),
        ("메모리 크기를 잴 수 있다", "재다"),
        ("실행 시간을 쟀습니다", "재다"),
        ("두 방식을 한 번씩 재는 프로그램", "재다"),
        ("직접 재 보면 다르다", "재다"),
        ("한 주소를 몰아서 재지 않고", "재다"),
        ("값을 64비트에 담는다", "담다"),
        ("응답에 담긴 필드", "담다"),
        ("두 방법 위에 얹혀 있다", "얹다"),
        ("중간 연산에 float가 끼어들면", "끼어들다"),
        ("구현체를 바꿔 끼울 수 있다", "끼어들다"),
        ("HTML 조각을 갈아 끼우는 방식", "끼어들다"),
        ("프록시를 걷어냈다", "걷어 내다"),
        ("의존성을 걷어 낸다", "걷어 내다"),
        ("운영 환경에서는 사정이 다르다", "사정이 다르다"),
        ("여기서 차이가 드러납니다", "사정이 다르다"),
        ("SQL 문장을 실행한다", "SQL 문장"),
    ]

    def test_cases(self):
        for text, rid in self.CASES:
            with self.subTest(text=text):
                self.assertIn(rid, ids(text))


class MustNotHit(unittest.TestCase):
    CASES = [
        ("이 값은 데이터지만 저 값은 컴퓨터지요", "터지다"),
        ("두 구간이 겹쳐 있고 겹친 부분이 겹칠 수 있다", "겹"),
        ("결과 값이 틀린 경우", "틀"),
        ("이 틀린 답을 보라", "틀"),
        ("그는 아이였다", "이였다"),
        ("이 함수는 왜 동작하지 않는가", "않는가"),
        ("인터페이스의 묶음", "묶다"),
        ("아들께 드렸다", "ㄹ께요"),
        ("기능이 제안된다", "안 되다"),
        ("Java 8은 오래됐다", "숫자 조사"),
        ("H2는 인메모리 DB다", "숫자 조사"),
        ("비율 3.5는 높다", "숫자 조사"),
        ("1,000은 많다", "숫자 조사"),
        ("예외의 경우", "외"),
        ("가능한 한 빨리", "가능한 한"),
        ("머리 속도가 빠르다", "머릿속"),
        # 형제 저장소 원고에서 드러난 오탐
        ("헷갈리는 동작은 확인한다", "가르다"),
        ("`{{if .LoggedIn}}` 안에 있어서 보인다", "에 있어서"),
        ("사용자층의 넓이였다", "이였다"),
        ("Type 3로 들어가", "숫자 조사"),
        ("전부 덧셈과 곱셈이다", "셈이다"),
        ("세 부분으로 이루어진다", "이뤄진다"),
        ("사실상 표준(de facto standard)이다", "사실상"),
        ("사실상의 표준으로 통한다", "사실상"),
        ("확장 지점을 제공한다", "지점"),
        ("핸들러를 겹겹이 감싼다", "겹"),
        ("중괄호 두 겹으로 감싼 부분", "겹"),
        ("여러 건을 한 트랜잭션으로 묶는 작업", "묶다"),
        ("흩어진 카드를 한데 묶는다", "묶다"),
        ("여러 문장을 한 단위로 묶는 트랜잭션", "묶다"),
        ("조회의 재료인 이 다섯 가지는 순서가 있다", "갖고 있다"),
        ("망가진 쿠키를 지운다", "갖고 있다"),
        # 뜻이 넓은 동사: 다른 낱말의 일부이거나 뜻이 구체적인 자리
        ("값을 결정한다", "정하다"),
        ("타임아웃을 설정한 값", "정하다"),
        ("스펙이 규정하지 않은 결과", "정하다"),
        ("데이터 정합성을 지킨다", "정하다"),
        ("정확히 한 번 실행한다", "정하다"),
        ("가정하면 그렇다", "정하다"),
        ("로그 파일을 읽는다", "읽히다"),
        ("사람이 읽지 않는 바이너리", "읽히다"),
        ("남은 시간을 계산한다", "남다"),
        ("끝까지 살아남는 프로세스", "남다"),
        ("파일을 덮어쓴다", "쓰다"),
        ("읽기/쓰기 작업", "쓰다"),
        ("쓸모없는 코드", "쓰다"),
        ("스레드 수가 적은 서버", "적다"),
        ("메모리를 적게 차지한다", "적다"),
        ("재고를 확인한다", "재다"),
        ("재고는 재지정한 창고에 있다", "재다"),
        ("재보증 계약과 재면접 일정", "재다"),
        ("재어셈블한 코드", "재다"),
        ("존재는 확인했다", "재다"),
        ("현재 보는 화면", "재다"),
        ("잰걸음으로 간다", "재다"),
        ("담당자가 확인한다", "담다"),
        ("계측 코드를 끼워 넣는다", "끼어들다"),
        ("SQL 구문을 실행한다", "SQL 문장"),
    ]

    def test_cases(self):
        for text, rid in self.CASES:
            with self.subTest(text=text):
                self.assertNotIn(rid, ids(text))


class AsciidocMarkup(unittest.TestCase):
    def test_broken(self):
        for text, rid in [
            ("`usage`는 값이다", "백틱 조사"),
            ("값은`usage` 이다", "백틱 조사"),
            ("*벡터*를 쓴다", "강조 조사"),
            ("_기울임_은 드물다", "강조 조사"),
        ]:
            with self.subTest(text=text):
                self.assertIn(rid, ids(text, adoc=True))

    def test_ok(self):
        for text in [
            "``usage``는 값이다",
            "**벡터**는 크기다",
            "`read()` 메서드",
            "`a` 와 `가나` 값",
            "* 목록 항목 *강조* 다음",
            "snake_case_name을 본다",
            "<<chapter-2>>에서 다룬다",
            "https://example.com[`a`를]를 보라",
        ]:
            with self.subTest(text=text):
                self.assertFalse({"백틱 조사", "강조 조사"} & ids(text, adoc=True))

    def test_markdown_not_checked(self):
        self.assertNotIn("백틱 조사", ids("`usage`는 값이다", adoc=False))


class Blocks(unittest.TestCase):
    def test_adoc_skipped_blocks(self):
        for delim in ["----", "------", "....", "++++", "////", "____", "```"]:
            with self.subTest(delim=delim):
                self.assertEqual(ids(f"{delim}\n메소드\n{delim}\n", adoc=True), set())

    def test_adoc_prose_blocks_checked(self):
        for delim in ["====", "****", "--"]:
            with self.subTest(delim=delim):
                self.assertIn("메소드", ids(f"{delim}\n메소드\n{delim}\n", adoc=True))

    def test_adoc_comment_and_meta(self):
        self.assertEqual(ids("// 메소드\n:attr: 메소드\n[source,메소드]\n", adoc=True), set())

    def test_markdown(self):
        self.assertEqual(ids("---\ntitle: 메소드\n---\n본문\n"), set())
        self.assertEqual(ids("````\n```\n메소드\n```\n````\n"), set())
        self.assertEqual(ids("<!--\n메소드\n-->\n"), set())
        self.assertIn("메소드", ids("```\n코드\n```\n메소드\n"))


class Suppression(unittest.TestCase):
    def test_ignore_next_line(self):
        text = "// korean-lint: ignore 메소드\n메소드를 쓴다.\n메소드를 쓴다.\n"
        hits = lint.scan_lines(text.splitlines(), True, lint.Config())
        self.assertEqual([h.no for h in hits], [3])

    def test_ignore_all_markdown(self):
        self.assertEqual(ids("<!-- korean-lint: ignore -->\n메소드를 낡은\n"), set())

    def test_ignore_other_rule(self):
        self.assertIn("메소드", ids("// korean-lint: ignore 축\n메소드\n", adoc=True))

    def test_off_on(self):
        text = "// korean-lint: off\n메소드\n// korean-lint: on\n디렉토리\n"
        self.assertEqual(ids(text, adoc=True), {"디렉토리"})

    def test_disable(self):
        self.assertNotIn("메소드", ids("메소드", disabled={"메소드"}))
        self.assertEqual(ids("메소드 디렉토리", disabled={"외래어"}), set())

    def test_only(self):
        self.assertEqual(ids("메소드가 무너진다", only={"은유동사"}), {"무너지다"})

    def test_allow(self):
        self.assertNotIn("지점", ids("조립 지점에서 만든다", allow=["조립 지점"]))
        self.assertIn("지점", ids("이 지점에서 만든다", allow=["조립 지점"]))
        # 걸린 범위가 조사까지 포함해 문구보다 길어도 겹치면 숨긴다
        self.assertNotIn("축", ids("첫째 축은 난이도다", allow=["첫째 축"]))
        self.assertIn("축", ids("둘째 축은 비용이다", allow=["첫째 축"]))

    def test_levels(self):
        self.assertNotIn("에 대한", ids("질문에 대한 답", level="검토"))
        self.assertNotIn("쓰다", ids("캐시를 쓴다", level="검토"))  # 흔한 말이라 참고 등급
        self.assertNotIn("담다", ids("값을 담는다", level="검토"))
        self.assertEqual(ids("메소드가 무너진다", level="금지"), {"메소드"})

    def test_config_file(self):
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, ".korean-lint")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write("# 주석\ndisable = 메소드, 공간은유\nallow = 사실상 표준\n")
            disabled, allow = lint.read_config_file(p)
            self.assertEqual(disabled, {"메소드", "공간은유"})
            self.assertEqual(allow, ["사실상 표준"])
            sub = os.path.join(d, "a", "b")
            os.makedirs(sub)
            self.assertEqual(lint.find_config_file(sub), p)

    def test_rule_ids_unique(self):
        rule_ids = [r.id for r in lint.COMPILED] + list(lint.CUSTOM_RULES)
        self.assertEqual(len(rule_ids), len(set(rule_ids)))


def table_rows(md_path, heading):
    """heading 절 아래 첫 표의 (왼쪽 열, 오른쪽 열) 쌍."""
    rows, inside = [], False
    for line in md_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            if inside and rows:
                break
            inside = line.lstrip("#").strip() == heading
            continue
        if inside and line.startswith("|") and "---" not in line:
            cells = [c.strip() for c in line.strip("|").split("|")]
            if cells[0] != "바른 표기":
                rows.append((cells[0], cells[1]))
    return rows


def arrow_pairs(md_path):
    """'"고칠 문장" → "고친 문장"' 또는 '`고칠` → `고친`' 꼴의 예시 쌍."""
    text = md_path.read_text(encoding="utf-8")
    pairs = re.findall(r'"([^"\n]+)"\s*→\s*"([^"\n]+)"', text)
    pairs += re.findall(r"`([^`\n]+)`\s*→\s*`([^`\n]+)`", text)
    return pairs


class ReferenceSync(unittest.TestCase):
    """references의 표와 예시가 lint 규칙과 어긋나지 않는지 본다."""

    def test_spelling_tables(self):
        for heading in ["외래어 표기", "고유명사"]:
            rows = table_rows(REFS / "orthography.md", heading)
            self.assertTrue(rows, heading)
            for good, bad in rows:
                for word in good.split(", "):
                    with self.subTest(good=word):
                        self.assertEqual(ids(word, level="금지"), set())
                for word in bad.split(", "):
                    with self.subTest(bad=word):
                        self.assertTrue(ids(word, level="금지"), f"lint가 '{word}'를 잡지 못한다")

    def test_spacing_examples(self):
        text = (REFS / "orthography.md").read_text(encoding="utf-8")
        section = text.split("## 자주 틀리는 띄어쓰기·표기")[1].split("\n## ")[0]
        pairs = re.findall(r'"([^"\n]+)"(?:\([^)]*\))?\s*→\s*"([^"\n]+)"', section)
        self.assertGreater(len(pairs), 5)
        for bad, good in pairs:
            with self.subTest(bad=bad):
                found = ids(bad, level="검토")
                self.assertTrue(found, f"lint가 '{bad}'를 잡지 못한다")
                self.assertFalse(found & ids(good, level="검토"), good)

    def test_rewrites_do_not_reintroduce(self):
        """고친 문장이 고칠 문장과 같은 규칙에 걸리면 예시나 규칙이 틀렸다."""
        for name in ["banned-expressions.md", "orthography.md"]:
            for bad, good in arrow_pairs(REFS / name):
                with self.subTest(file=name, bad=bad):
                    self.assertFalse(ids(bad, level="검토") & ids(good, level="검토"), good)
        for bad, good in arrow_pairs(SKILL / "SKILL.md"):
            with self.subTest(file="SKILL.md", bad=bad):
                self.assertFalse(ids(bad, level="검토") & ids(good, level="검토"), good)


if __name__ == "__main__":
    unittest.main()
