# manim-kotex

Korean (Hangul) text for [manim](https://www.manim.community/) that looks like `Tex` and animates like `Tex`.

![Korean text and formulas rendered by manim-kotex](https://raw.githubusercontent.com/kraewon7422/manim-kotex/main/docs/preview.png)

```python
from manim import *
from manim_kotex import *


class Hello(Scene):
    def construct(self):
        title = KoTex(r"\textbf{피타고라스 정리}", font_size=60).to_edge(UP)
        formula = KoMathTex(r"빗변^2 = a^2 + b^2")
        self.play(Write(title))
        self.play(FadeIn(formula, shift=UP))
```

## What you get

| | |
|---|---|
| `KoTex` | `Tex` with a Korean template. `$...$` math works as usual. |
| `KoMathTex` | `MathTex` where Korean words just work: `KoMathTex(r"넓이 = \pi r^2")`. |
| `KoText` | `Text` (Pango, no LaTeX) with an installed Korean font picked for you. |
| `korean_tex_template(font)` | The XeLaTeX + kotex template, to use with plain `Tex` or your own font. |

- Every Hangul syllable is its own glyph, so `Write`, `FadeIn`, `Unwrite`, `Indicate` and `LaggedStart(*[FadeIn(g) for g in text.glyphs])` all work.
- `KoTex(..., split_words=True)` makes each word a part. `text[0]` is the first word, and `TransformMatchingTex` moves the words two sentences share.
- `set_color_by_tex("넓이", YELLOW)`, `tex_to_color_map` and `get_part_by_tex` find Korean words.
- `font="NanumMyeongjo"` (or any installed Korean font) changes the Hangul font.

## Why this exists

In LaTeX math mode, Hangul disappears without an error. The math fonts have no Korean glyphs, so `MathTex(r"넓이 = r^2")` shows only `= r²` (or empty boxes). The fix is to wrap each Korean word in `\text{}`. `KoTex` and `KoMathTex` do that for you, and the parts still keep the string you typed, so lookups by the Korean word keep working.

This was first proposed for manim itself ([ManimCommunity/manim#5183](https://github.com/ManimCommunity/manim/issues/5183)). The maintainers felt that language-specific classes belong in a plugin, so here it is.

## Install

```bash
pip install manim-kotex
```

`KoTex` and `KoMathTex` need `xelatex` and the `kotex` package:

- **TeX Live** (Linux/macOS): `sudo apt install texlive-xetex texlive-lang-korean`, or `tlmgr install kotex-utf xetexko cjk-ko unfonts-core`.
- **MiKTeX** (Windows): installs kotex automatically the first time.

The default Hangul font is UnBatang (은바탕), which comes with kotex, so you don't need to install a font. `KoText` doesn't need LaTeX at all.

Requires manim 0.22 or later, below 0.30 (tested with 0.22.1). The plugin relies on some internals of `MathTex`, and manim 0.30 is a large refactor. The tests already pass on the 0.30.0a1 alpha, but the upper limit stays until 0.30 is released and checked.

## Notes

- XeTeX can't use the bold weight of *variable* fonts (`*-VF.ttf`, such as the Noto Sans/Serif KR builds). For `\textbf{}`, pick a font that ships separate Regular and Bold files: `Noto Serif CJK KR`, `NanumMyeongjo`, `HCR Batang`, or the default.
- Math font commands such as `\mathbf{한글}` don't apply to Hangul. Use `\textbf{한글}`.
- Pass either `font=` or `tex_template=`, not both.

## Demo

```bash
manim -pql examples/showcase.py KoreanShowcase
```

## License

MIT

This project was written with help from Claude Code.

---

# manim-kotex (한국어)

[manim](https://www.manim.community/)에서 한국어를 수식이나 영어처럼 깔끔하게 쓰고, 나타나기·사라지기 같은 애니메이션도 그대로 쓸 수 있게 해 주는 플러그인입니다.

```python
from manim import *
from manim_kotex import *
```

이 두 줄이면 `KoTex`, `KoMathTex`, `KoText`를 쓸 수 있습니다.

- **`KoTex`**: 한국어 문장. `$...$` 안에 수식을 섞을 수 있습니다.
- **`KoMathTex`**: 한국어 단어가 들어간 수식. `KoMathTex(r"넓이 = \pi r^2")`처럼 그냥 쓰면 됩니다.
- **`KoText`**: LaTeX 없이 컴퓨터에 설치된 한글 폰트로 그립니다.

**왜 필요한가요?** LaTeX 수식 모드에서는 한글이 오류도 없이 사라집니다. 수식용 폰트에 한글이 없어서입니다. 한글 단어마다 `\text{}`로 감싸야 하는데, `KoTex`와 `KoMathTex`가 이 일을 대신 해 줍니다. 원래 manim 본체에 넣자고 제안했지만([#5183](https://github.com/ManimCommunity/manim/issues/5183)), 메인테이너가 언어별 기능은 플러그인이 맞다고 해서 따로 만들었습니다.

**설치:** `pip install manim-kotex`. `KoTex`와 `KoMathTex`를 쓰려면 xelatex과 kotex가 필요합니다. MiKTeX는 처음 쓸 때 kotex를 자동으로 설치하고, TeX Live는 `texlive-lang-korean`을 설치하면 됩니다. 기본 글꼴인 은바탕은 kotex에 들어 있어서 따로 설치할 필요가 없습니다.

**글꼴 바꾸기:** `KoTex("...", font="NanumMyeongjo")`. 굵은 글씨(`\textbf`)를 쓰려면 Noto KR 같은 가변 폰트(`-VF.ttf`) 말고 굵기별 파일이 따로 있는 폰트를 고르세요.
