r"""Korean (한국어) text for manim that looks and animates like ``Tex``.

:class:`KoTex` and :class:`KoMathTex` typeset Hangul with XeLaTeX and the
``kotex`` package, so Korean sits next to formulas in a matching, book-like
style. :class:`KoText` uses Pango and needs no LaTeX at all.

All of them are ordinary manim mobjects: ``Write``, ``FadeIn``, ``FadeOut``,
``Unwrite``, ``Indicate``, ``TransformMatchingTex`` and friends work on them,
and every Hangul syllable is its own submobject.

Requirements for :class:`KoTex` and :class:`KoMathTex`: ``xelatex`` and the
``kotex`` package (TeX Live: ``texlive-lang-korean``; MiKTeX installs it on
demand). Without a ``font`` argument kotex uses UnBatang (은바탕), which
ships with kotex, so no system font is needed.

Example::

    from manim import *
    from manim_kotex import *

    class Hello(Scene):
        def construct(self):
            title = KoTex(r"\textbf{피타고라스 정리}", font_size=60)
            formula = KoMathTex(r"빗변^2 = a^2 + b^2")
            self.play(Write(title))
            self.play(FadeIn(formula, shift=UP))
"""

from __future__ import annotations

__all__ = [
    "KoTex",
    "KoMathTex",
    "KoText",
    "korean_tex_template",
    "KOTEX_TEMPLATE",
]

__version__ = "0.1.0"

import re
from collections.abc import Iterable
from functools import cache
from typing import Any

import manimpango
from manim import MathTex, Tex, Text, TexTemplate, VGroup, logger
from manim.mobject.text.tex_mobject import MATHTEX_SUBSTRING, MathTexPart

# System fonts tried in order by KoText when no font is given. Pango, unlike
# XeTeX, handles variable fonts such as the Noto KR builds correctly.
_KOTEXT_FONTS = (
    "Noto Serif KR",
    "Noto Serif CJK KR",
    "NanumMyeongjo",
    "UnBatang",
    "HCR Batang",
    "Batang",
    "Noto Sans KR",
    "Noto Sans CJK KR",
    "NanumGothic",
    "Malgun Gothic",
    "Apple SD Gothic Neo",
)

# Hangul Jamo, Compatibility Jamo, Jamo Extended-A, Syllables, Jamo Extended-B.
_HANGUL = "\\u1100-\\u11ff\\u3130-\\u318f\\ua960-\\ua97f\\uac00-\\ud7af\\ud7b0-\\ud7ff"
_HANGUL_RUN = re.compile(f"[{_HANGUL}]+(?:[ ]+[{_HANGUL}]+)*")

_MATH_DELIMITERS = (("$$", "$$"), ("\\[", "\\]"), ("\\(", "\\)"), ("$", "$"))

# Commands whose first {argument} is text or a plain name, never math. The
# lookbehind skips ``\\text{`` (a line break followed by the word "text").
_TEXT_ARGUMENT = re.compile(
    r"(?<!\\)\\(?:text(?:rm|bf|it|sf|tt|up|sl|sc|md|normal|color)?|mbox|hbox|"
    r"label|ref|eqref|color|begin|end|operatorname|intertext|hspace|vspace)"
    r"(?![A-Za-z])\*?\s*(?:\[[^\]]*\])?\s*\{"
)


# ---------------------------------------------------------------------------
# Templates and fonts
# ---------------------------------------------------------------------------


def korean_tex_template(
    font: str | None = None,
    sans_font: str | None = None,
    mono_font: str | None = None,
) -> TexTemplate:
    r"""Return a XeLaTeX template that typesets Korean with ``kotex``.

    Latin letters and formulas keep the usual Latin Modern (Computer Modern)
    look, while Hangul is set in ``font``. Without ``font``, kotex uses
    UnBatang (은바탕), which ships with kotex, so the template works without
    any system font.

    XeTeX cannot use the bold weight of variable fonts (such as the
    ``-VF.ttf`` builds of Noto Sans/Serif KR). Prefer fonts that ship
    separate Regular/Bold files, such as ``"Noto Serif CJK KR"`` or
    ``"NanumMyeongjo"``.

    Parameters
    ----------
    font
        Installed Korean font for normal text.
    sans_font
        Korean font used by ``\textsf``. Defaults to ``font``.
    mono_font
        Korean font used by ``\texttt``. Defaults to ``sans_font``.

    Example::

        Tex("넓이는 $\pi r^2$", tex_template=korean_tex_template("NanumMyeongjo"))
    """
    sans_font = font if sans_font is None else sans_font
    mono_font = sans_font if mono_font is None else mono_font
    lines = [
        r"\usepackage{amsmath}",
        r"\usepackage{amssymb}",
        r"\usepackage{xcolor}",
        r"\usepackage{kotex}",
    ]
    for command, name in (
        ("setmainhangulfont", font),
        ("setsanshangulfont", sans_font),
        ("setmonohangulfont", mono_font),
    ):
        if name:
            lines.append(rf"\{command}{{{name}}}")
    return TexTemplate(
        tex_compiler="xelatex",
        output_format=".xdv",
        preamble="\n".join(lines),
    )


#: The default template used by :class:`KoTex` and :class:`KoMathTex`.
KOTEX_TEMPLATE = korean_tex_template()


@cache
def _installed_fonts() -> frozenset[str]:
    return frozenset(manimpango.list_fonts())


@cache
def _warn_if_font_missing(font: str) -> None:
    """Warn once per font that Pango cannot find (used by :class:`KoText`;
    XeTeX finds fonts itself and reports missing ones in its own error).
    """
    if font in _installed_fonts():
        return
    logger.warning(
        f"Korean font {font!r} was not found among the system fonts. "
        "Hangul may be missing; check the spelling with "
        "manimpango.list_fonts()."
    )


@cache
def _kotext_default_font() -> str:
    fonts = _installed_fonts()
    return next((font for font in _KOTEXT_FONTS if font in fonts), "")


@cache
def _template_for(font: str) -> TexTemplate:
    return korean_tex_template(font)


def _resolve_template(
    font: str | None, tex_template: TexTemplate | None
) -> TexTemplate:
    if tex_template is not None:
        if font is not None:
            raise ValueError(
                "Pass either font or tex_template, not both: the font is set "
                "inside the template (see korean_tex_template)."
            )
        return tex_template
    if font is None:
        return KOTEX_TEMPLATE
    return _template_for(font)


# ---------------------------------------------------------------------------
# String helpers
# ---------------------------------------------------------------------------


def _math_opener_at(tex: str, i: int) -> tuple[str, str] | None:
    return next((d for d in _MATH_DELIMITERS if tex.startswith(d[0], i)), None)


def _find_closer(tex: str, start: int, closer: str) -> int:
    j = start
    while j < len(tex):
        if tex.startswith(closer, j):
            return j
        j += 2 if tex[j] == "\\" else 1
    return -1


def _split_words(tex: str) -> list[str]:
    r"""Split on spaces outside math (``$..$``, ``$$..$$``, ``\(..\)``,
    ``\[..\]``) and outside ``{...}`` groups.
    """
    words: list[str] = []
    current = ""
    depth = 0
    i = 0
    while i < len(tex):
        opener = _math_opener_at(tex, i)
        if opener is not None:
            start = i + len(opener[0])
            end = _find_closer(tex, start, opener[1])
            stop = len(tex) if end == -1 else end + len(opener[1])
            current += tex[i:stop]
            i = stop
            continue
        char = tex[i]
        if char == "\\" and i + 1 < len(tex):
            current += tex[i : i + 2]
            i += 2
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth = max(0, depth - 1)
        if char.isspace() and depth == 0:
            if current:
                words.append(current)
            current = ""
        else:
            current += char
        i += 1
    if current:
        words.append(current)
    return words


def _closing_brace(tex: str, open_index: int) -> int:
    depth = 0
    i = open_index
    while i < len(tex):
        if tex[i] == "\\":
            i += 2
            continue
        if tex[i] == "{":
            depth += 1
        elif tex[i] == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return len(tex) - 1


def _wrap_hangul(tex: str) -> str:
    r"""Put runs of Hangul in a math-mode string inside ``\text{}``.

    Hangul that already sits in a text argument (``\text{..}``,
    ``\textbf{..}``, ``\label{..}``, ``\color{..}``, ...) is left alone.
    """

    def wrap(chunk: str) -> str:
        return _HANGUL_RUN.sub(lambda m: rf"\text{{{m.group(0)}}}", chunk)

    out: list[str] = []
    i = 0
    while (match := _TEXT_ARGUMENT.search(tex, i)) is not None:
        end = _closing_brace(tex, match.end() - 1)
        out.append(wrap(tex[i : match.start()]))
        out.append(tex[match.start() : end + 1])
        i = end + 1
    out.append(wrap(tex[i:]))
    return "".join(out)


def _wrap_hangul_in_math(tex: str) -> str:
    r"""Apply :func:`_wrap_hangul` only inside the math parts of a text-mode
    string (``$..$``, ``$$..$$``, ``\(..\)``, ``\[..\]``).
    """
    out: list[str] = []
    text_start = 0
    i = 0
    while i < len(tex):
        opener = _math_opener_at(tex, i)
        if opener is None:
            i += 2 if tex[i] == "\\" else 1
            continue
        start = i + len(opener[0])
        end = _find_closer(tex, start, opener[1])
        if end == -1:
            break
        out.append(tex[text_start:start])
        out.append(_wrap_hangul(tex[start:end]))
        text_start = end
        i = end + len(opener[1])
    out.append(tex[text_start:])
    return "".join(out)


# ---------------------------------------------------------------------------
# Mobjects
# ---------------------------------------------------------------------------


class _KoreanTexBase(MathTex):
    r"""Shared behaviour of :class:`KoTex` and :class:`KoMathTex`.

    Hangul is wrapped in ``\text{}`` where needed before compiling, but all
    parts keep the string the user typed, so ``get_part_by_tex``,
    ``set_color_by_tex`` and ``TransformMatchingTex`` see the original.
    """

    _typed_strings: list[str]

    @staticmethod
    def _prepare_korean(tex: str) -> str:
        """Turn one typed string into the string LaTeX compiles."""
        raise NotImplementedError

    def _prepare_tex_strings(self, tex_strings: Iterable[str]) -> list[str]:
        self._typed_strings = super()._prepare_tex_strings(tex_strings)
        return [self._prepare_korean(s) for s in self._typed_strings]

    def _restore_typed_strings(self) -> None:
        """Put the typed strings back, matched by position (main part ``i``
        has the SVG group id ``unique{i:03d}``).
        """
        typed = self._typed_strings

        def restore(tex: str, id_: str) -> str:
            if id_.endswith(MATHTEX_SUBSTRING):
                return tex
            return typed[int(id_.removeprefix("unique"))]

        self.matched_strings_and_ids = [
            (restore(tex, id_), id_) for tex, id_ in self.matched_strings_and_ids
        ]
        parts = [p for p in self.submobjects if isinstance(p, MathTexPart)]
        if len(parts) == len(typed):
            for part, tex in zip(parts, typed, strict=True):
                part.tex_string = tex
        self.tex_strings = list(typed)
        self.tex_string = self.arg_separator.join(typed)

    @property
    def glyphs(self) -> VGroup:
        """Every glyph (one Hangul syllable, letter or symbol) in reading order,
        handy for letter-by-letter animations such as
        ``LaggedStart(*[FadeIn(g) for g in text.glyphs])``.
        """
        return VGroup(*(g for part in self.submobjects for g in part.submobjects))


class KoTex(_KoreanTexBase, Tex):
    r"""Korean text typeset with XeLaTeX and ``kotex``.

    Works like ``Tex`` (``$...$`` for inline math, ``{{ }}`` to split parts,
    ``tex_to_color_map``, ``substrings_to_isolate``), but uses a Korean
    template by default. Hangul inside ``$...$``, ``$$...$$``, ``\(...\)`` and
    ``\[...\]`` is wrapped in ``\text{}`` automatically (math mode cannot show
    it otherwise).

    Parameters
    ----------
    tex_strings
        The text, e.g. ``"넓이는 $\pi r^2$ 입니다"``.
    font
        Name of an installed Korean font for Hangul, e.g. ``"Noto Serif CJK KR"``
        or ``"NanumMyeongjo"``. Defaults to UnBatang, which ships with kotex.
        XeTeX cannot use the bold weight of variable fonts (``*-VF.ttf``), so
        prefer fonts with separate Regular/Bold files. Cannot be combined
        with ``tex_template``.
    split_words
        If ``True``, each space-separated word (outside math and braces)
        becomes its own part: ``text[0]`` is the first word, and
        ``TransformMatchingTex`` moves the words two sentences share.
        Words are joined with a single space. Use it instead of the ``{{ }}``
        notation, not together with it; ``substrings_to_isolate`` entries
        that contain a space cannot match across word parts.
    tex_template
        A custom template, e.g. from :func:`korean_tex_template`. Defaults
        to :data:`KOTEX_TEMPLATE`.

    Example::

        a = KoTex(r"원의 넓이는 $\pi r^2$", split_words=True)
        b = KoTex(r"구의 부피는 $\tfrac43 \pi r^3$", split_words=True)
        a.set_color_by_tex("넓이는", YELLOW)
    """

    def __init__(
        self,
        *tex_strings: str,
        font: str | None = None,
        split_words: bool = False,
        tex_template: TexTemplate | None = None,
        **kwargs: Any,
    ):
        self.font = font
        self.split_words = split_words
        template = _resolve_template(font, tex_template)
        if split_words:
            if "arg_separator" in kwargs:
                raise ValueError(
                    "KoTex(split_words=True) always puts one space between "
                    "words; do not pass arg_separator."
                )
            words = [w for s in tex_strings for w in _split_words(str(s))]
            if not words:
                raise ValueError("KoTex got only whitespace, nothing to typeset.")
            super().__init__(*words, arg_separator=" ", tex_template=template, **kwargs)
        else:
            super().__init__(*tex_strings, tex_template=template, **kwargs)
        self._restore_typed_strings()

    _prepare_korean = staticmethod(_wrap_hangul_in_math)


class KoMathTex(_KoreanTexBase, MathTex):
    r"""A formula that may contain Korean words.

    Runs of Hangul are wrapped in ``\text{}`` automatically, so
    ``KoMathTex(r"넓이 = \pi r^2")`` just works. Parts keep the string you
    typed, so ``formula.set_color_by_tex("넓이", GREEN)`` finds them.

    Hangul already inside ``\text{}``, ``\textbf{}``, ``\label{}`` etc. is left
    as is. Math font commands such as ``\mathbf{한글}`` do not apply to Hangul;
    use ``\textbf{한글}`` instead.

    Parameters
    ----------
    tex_strings
        The formula, e.g. ``r"넓이 = \pi r^2"``. Several strings become
        separate parts, as in ``MathTex``.
    font
        Korean font for Hangul, see :class:`KoTex`. Cannot be combined with
        ``tex_template``.
    tex_template
        A custom template, e.g. from :func:`korean_tex_template`. Defaults
        to :data:`KOTEX_TEMPLATE`.
    """

    def __init__(
        self,
        *tex_strings: str,
        font: str | None = None,
        tex_template: TexTemplate | None = None,
        **kwargs: Any,
    ):
        self.font = font
        template = _resolve_template(font, tex_template)
        super().__init__(*tex_strings, tex_template=template, **kwargs)
        self._restore_typed_strings()

    _prepare_korean = staticmethod(_wrap_hangul)


class KoText(Text):
    """Korean text rendered with Pango (no LaTeX needed).

    Same as ``Text`` but picks an installed Korean font when ``font`` is not
    given (Noto Serif KR, Noto Serif CJK KR, NanumMyeongjo, ... in that
    order; otherwise Pango chooses). Supports ``t2c``, ``weight=BOLD``,
    ``AddTextLetterByLetter``, etc.

    Parameters
    ----------
    text
        The Korean text.
    font
        Name of an installed font, see ``manimpango.list_fonts()``.
    """

    def __init__(self, text: str, *, font: str | None = None, **kwargs: Any):
        if font is None:
            font = _kotext_default_font()
        else:
            _warn_if_font_missing(font)
        super().__init__(text, font=font, **kwargs)
