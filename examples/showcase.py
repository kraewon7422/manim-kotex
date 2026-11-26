"""Demo scenes for manim-kotex.

Run from this folder (needs xelatex with the kotex package):

    manim -pql examples/showcase.py KoreanShowcase   # quick, low quality
    manim -pqh examples/showcase.py KoreanShowcase   # 1080p
    manim -pql examples/showcase.py KoreanFonts      # compare installed fonts
"""

from manim import *

from manim_kotex import *


class KoreanShowcase(Scene):
    """Appear, highlight, transform a sentence, mix in formulas, disappear."""

    def construct(self):
        # 1. Title written by hand
        title = KoTex(r"\textbf{피타고라스 정리}", font_size=64).to_edge(UP)
        self.play(Write(title), run_time=1.5)

        # 2. Korean mixed with math, split into words
        line = KoTex(
            r"직각삼각형에서 $a^2 + b^2 = c^2$ 이 성립한다",
            split_words=True,
        )
        self.play(FadeIn(line, shift=UP * 0.3))
        self.wait(0.3)

        # 3. Highlight single words
        self.play(line[0].animate.set_color(YELLOW))
        self.play(Indicate(line[1], color=BLUE))
        self.wait(0.3)

        # 4. Shared words move, the new word fades in
        line2 = KoTex(
            r"모든 직각삼각형에서 $a^2 + b^2 = c^2$ 이 성립한다",
            split_words=True,
        )
        line2[1].set_color(YELLOW)
        self.play(TransformMatchingTex(line, line2))
        self.wait(0.3)

        # 5. One syllable at a time (one syllable = one glyph)
        note = KoTex("한 글자씩 차례로 나타나는 문장", font_size=40)
        note.next_to(line2, DOWN, buff=0.8)
        self.play(
            LaggedStart(
                *[FadeIn(g, shift=UP * 0.2) for g in note.glyphs], lag_ratio=0.15
            )
        )

        # 6. A formula with a Korean word (wrapped in \text{} automatically)
        formula = KoMathTex("넓이", "=", r"\pi", "r^2", font_size=56)
        formula.next_to(note, DOWN, buff=0.8)
        formula[0].set_color(GREEN)
        self.play(Write(formula))
        self.play(Circumscribe(formula[0]))

        # 7. KoText: drawn by Pango, no LaTeX
        caption = KoText("LaTeX 없이 그린 글자", font_size=28, color=GRAY_B)
        caption.to_edge(DOWN)
        self.play(AddTextLetterByLetter(caption), run_time=1.2)
        self.wait(0.5)

        # 8. Disappear: unwrite and fade out
        self.play(Unwrite(formula), FadeOut(note, shift=DOWN * 0.3))
        self.play(
            LaggedStart(
                *[FadeOut(m, scale=0.5) for m in (line2, caption, title)], lag_ratio=0.2
            )
        )
        self.wait(0.3)


class KoreanFonts(Scene):
    """The same sentence in each installed Korean font."""

    def construct(self):
        import manimpango

        candidates = [
            "HCR Batang",
            "NanumMyeongjo",
            "Noto Serif CJK KR",
            "Malgun Gothic",
        ]
        installed = set(manimpango.list_fonts())
        fonts = [None] + [f for f in candidates if f in installed]
        rows = VGroup(
            *[
                VGroup(
                    Text(f or "UnBatang (default)", font_size=22, color=GRAY_B),
                    KoTex(r"원의 \textbf{넓이}는 $\pi r^2$", font=f, font_size=40),
                ).arrange(RIGHT, buff=0.5)
                for f in fonts
            ]
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.5)
        self.play(
            LaggedStart(*[FadeIn(r, shift=RIGHT * 0.3) for r in rows], lag_ratio=0.3)
        )
        self.wait()
