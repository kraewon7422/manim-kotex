from __future__ import annotations

import shutil
import subprocess

import numpy as np
import pytest
from manim import TransformMatchingTex
from manim.mobject.text.tex_mobject import MathTexPart

import manim_kotex as korean
from manim_kotex import (
    KOTEX_TEMPLATE,
    KoMathTex,
    KoTex,
    KoText,
    _split_words,
    _wrap_hangul,
    _wrap_hangul_in_math,
    korean_tex_template,
)

# ---------------------------------------------------------------------------
# Pure helpers — no LaTeX needed.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("tex", "words"),
    [
        ("원의 넓이는", ["원의", "넓이는"]),
        (r"넓이는 $\pi r^2$ 이다", ["넓이는", r"$\pi r^2$", "이다"]),
        (r"{\bf 굵은 글} 끝", [r"{\bf 굵은 글}", "끝"]),
        ("  앞뒤   공백  ", ["앞뒤", "공백"]),
        (r"a\ b c", [r"a\ b", "c"]),
        ("가 $$a + b$$ 나", ["가", "$$a + b$$", "나"]),
        (r"가 \(a + b\) 나", ["가", r"\(a + b\)", "나"]),
        (r"가 \[a + b\] 나", ["가", r"\[a + b\]", "나"]),
        (r"\$5 짜리", [r"\$5", "짜리"]),
        ("} 짝 안맞음 }", ["}", "짝", "안맞음", "}"]),
        ("$a b", ["$a b"]),  # unclosed math keeps the rest together
    ],
)
def test_split_words(tex, words):
    assert _split_words(tex) == words


@pytest.mark.parametrize(
    ("tex", "expected"),
    [
        (r"넓이 = \pi r^2", r"\text{넓이} = \pi r^2"),
        ("반 지름 r", r"\text{반 지름} r"),
        ("x^2", "x^2"),
        ("ㄱ+ㄴ", r"\text{ㄱ}+\text{ㄴ}"),
        (r"\text{빗변}^2", r"\text{빗변}^2"),
        (r"\textbf{굵게} + 넓이", r"\textbf{굵게} + \text{넓이}"),
        (r"\label{식1} x", r"\label{식1} x"),
        (r"\textcolor{red}{넓이}", r"\textcolor{red}{\text{넓이}}"),
        (r"\text{a {b} 한} 둘", r"\text{a {b} 한} \text{둘}"),
        # "\\" is a line break, so "text{...}" after it is not \text
        (r"x \\text{가}", r"x \\text{\text{가}}"),
        (r"\textstyle 가", r"\textstyle \text{가}"),
    ],
)
def test_wrap_hangul(tex, expected):
    assert _wrap_hangul(tex) == expected


@pytest.mark.parametrize(
    ("tex", "expected"),
    [
        ("그냥 글", "그냥 글"),
        (r"넓이는 $넓이 = r^2$ 이다", r"넓이는 $\text{넓이} = r^2$ 이다"),
        ("$$가$$ 나 $다$", r"$$\text{가}$$ 나 $\text{다}$"),
        (r"\(가\) \[나\]", r"\(\text{가}\) \[\text{나}\]"),
        (r"\$5 짜리 $가$", r"\$5 짜리 $\text{가}$"),
        ("$가 열림", "$가 열림"),  # unclosed math is left alone
    ],
)
def test_wrap_hangul_in_math(tex, expected):
    assert _wrap_hangul_in_math(tex) == expected


def test_default_template_uses_kotex_default_font():
    template = KOTEX_TEMPLATE
    assert template.tex_compiler == "xelatex"
    assert template.output_format == ".xdv"
    assert r"\usepackage{kotex}" in template.preamble
    assert "hangulfont" not in template.preamble


def test_korean_tex_template_fonts():
    preamble = korean_tex_template("A", sans_font="B").preamble
    assert r"\setmainhangulfont{A}" in preamble
    assert r"\setsanshangulfont{B}" in preamble
    assert r"\setmonohangulfont{B}" in preamble


def test_registered_as_manim_plugin():
    from manim.plugins import get_plugins

    assert get_plugins().get("manim_kotex") is korean


def test_kotext_default_font(monkeypatch):
    korean._kotext_default_font.cache_clear()
    try:
        monkeypatch.setattr(
            korean, "_installed_fonts", lambda: frozenset({"Malgun Gothic", "Arial"})
        )
        assert korean._kotext_default_font() == "Malgun Gothic"
        korean._kotext_default_font.cache_clear()
        monkeypatch.setattr(korean, "_installed_fonts", lambda: frozenset({"Arial"}))
        assert korean._kotext_default_font() == ""  # let Pango choose
    finally:
        korean._kotext_default_font.cache_clear()


def test_missing_font_warns_once(monkeypatch):
    calls = []
    monkeypatch.setattr(korean.logger, "warning", calls.append)
    korean._warn_if_font_missing.cache_clear()
    try:
        korean._warn_if_font_missing("No Such Font 123")
        korean._warn_if_font_missing("No Such Font 123")
    finally:
        korean._warn_if_font_missing.cache_clear()
    assert len(calls) == 1
    assert "No Such Font 123" in calls[0]


def test_split_words_rejects_bad_input():
    with pytest.raises(ValueError, match="arg_separator"):
        KoTex("가 나", split_words=True, arg_separator="")
    with pytest.raises(ValueError, match="whitespace"):
        KoTex("   ", split_words=True)


def test_font_and_tex_template_are_exclusive():
    with pytest.raises(ValueError, match="font or tex_template"):
        KoTex("가", font="UnBatang", tex_template=KOTEX_TEMPLATE)
    with pytest.raises(ValueError, match="font or tex_template"):
        KoMathTex("가", font="UnBatang", tex_template=KOTEX_TEMPLATE)


def test_kotext_font_is_keyword_only():
    with pytest.raises(TypeError):
        KoText("가", "Noto Serif KR")


def test_restore_typed_strings_by_position():
    """The typed strings come back by position, even when two parts are
    prepared to the same LaTeX (no LaTeX run needed).
    """
    formula = KoMathTex.__new__(KoMathTex)
    prepared = formula._prepare_tex_strings([r"\text{가}", "가", "x"])
    assert prepared == [r"\text{가}", r"\text{가}", "x"]
    formula.arg_separator = " "
    formula.tex_strings = prepared
    formula.matched_strings_and_ids = [
        (r"\text{가}", "unique000"),
        (r"\text{가}", "unique001"),
        ("x", "unique002"),
        ("가", "unique000substring"),
    ]
    parts = [MathTexPart() for _ in prepared]
    for part, tex in zip(parts, prepared, strict=True):
        part.tex_string = tex
    formula.submobjects = parts
    formula._restore_typed_strings()
    assert formula.tex_strings == [r"\text{가}", "가", "x"]
    assert [p.tex_string for p in parts] == [r"\text{가}", "가", "x"]
    assert formula.tex_string == r"\text{가} 가 x"
    assert formula.matched_strings_and_ids == [
        (r"\text{가}", "unique000"),
        ("가", "unique001"),
        ("x", "unique002"),
        ("가", "unique000substring"),
    ]


@pytest.mark.skipif(
    not korean._kotext_default_font(), reason="no Korean system font installed"
)
def test_kotext_renders_hangul():
    text = KoText("한국어")
    assert len(text) == 3


# ---------------------------------------------------------------------------
# Rendering — needs xelatex with the kotex package.
# ---------------------------------------------------------------------------


def _has_kotex() -> bool:
    if shutil.which("xelatex") is None or shutil.which("kpsewhich") is None:
        return False
    result = subprocess.run(
        ["kpsewhich", "kotex.sty"], capture_output=True, text=True, check=False
    )
    return bool(result.stdout.strip())


needs_kotex = pytest.mark.skipif(not _has_kotex(), reason="xelatex+kotex missing")


@needs_kotex
def test_kotex_one_glyph_per_syllable():
    text = KoTex("피타고라스 정리")
    assert len(text.glyphs) == 7


@needs_kotex
def test_kotex_bold_differs_from_regular():
    regular = KoTex("가").glyphs[0]
    bold = KoTex(r"\textbf{가}").glyphs[0]
    assert regular.points.shape != bold.points.shape or not np.allclose(
        regular.points, bold.points
    )


@needs_kotex
def test_kotex_multiline():
    assert len(KoTex(r"첫 줄\\둘째 줄").glyphs) == 5


@needs_kotex
def test_kotex_hangul_inside_math_is_rendered():
    text = KoTex(r"$넓이 = r^2$")
    assert len(text.glyphs) == 5  # 넓 이 = r 2
    assert text.tex_string == r"$넓이 = r^2$"


@needs_kotex
def test_kotex_split_words():
    text = KoTex(r"원의 넓이는 $\pi r^2$", split_words=True)
    assert [part.tex_string for part in text.submobjects] == [
        "원의",
        "넓이는",
        r"$\pi r^2$",
    ]
    assert len(text[0]) == 2


@needs_kotex
def test_kotex_color_by_tex():
    text = KoTex("원의 넓이", tex_to_color_map={"넓이": "#FFFF00"})
    part = text.get_part_by_tex("넓이")
    assert part is not None
    assert part.get_color().to_hex().upper() == "#FFFF00"
    assert text.glyphs[0].get_color().to_hex().upper() != "#FFFF00"


@needs_kotex
def test_komathtex_wraps_hangul():
    formula = KoMathTex(r"넓이", "=", r"\pi r^2")
    # parts keep the typed string, so lookups by the Korean word work
    assert formula[0].tex_string == "넓이"
    assert formula.tex_string == r"넓이 = \pi r^2"
    assert len(formula[0]) == 2
    formula.set_color_by_tex("넓이", "#00FF00")
    assert formula[0][0].get_color().to_hex().upper() == "#00FF00"
    assert formula[2][0].get_color().to_hex().upper() != "#00FF00"


@needs_kotex
def test_transform_matching_words():
    a = KoTex("직각삼각형에서 성립한다", split_words=True)
    b = KoTex("모든 직각삼각형에서 성립한다", split_words=True)
    keys_a = {TransformMatchingTex.get_mobject_key(p) for p in a.submobjects}
    keys_b = {TransformMatchingTex.get_mobject_key(p) for p in b.submobjects}
    assert keys_a & keys_b == {"직각삼각형에서", "성립한다"}  # moved
    assert keys_b - keys_a == {"모든"}  # faded in
    TransformMatchingTex(a, b)  # builds with these parts


@needs_kotex
def test_komathtex_colliding_parts_keep_typed_strings():
    formula = KoMathTex(r"\text{가}", "가")
    assert [p.tex_string for p in formula.submobjects] == [r"\text{가}", "가"]
    assert len(formula.glyphs) == 2


@needs_kotex
def test_glyphs_flat_with_color_map():
    text = KoTex("원의 넓이", tex_to_color_map={"넓이": "#FFFF00"})
    glyphs = text.glyphs
    assert len(glyphs) == 4
    assert all(len(g.submobjects) == 0 for g in glyphs)


@needs_kotex
def test_kotex_copy_keeps_parts():
    text = KoTex("원의 넓이", split_words=True)
    copied = text.copy()
    assert [p.tex_string for p in copied.submobjects] == ["원의", "넓이"]
    assert len(copied.glyphs) == 4
