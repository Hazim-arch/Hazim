import io
from matplotlib import pyplot as plt
from pygame import Surface, Vector2, image
from spg.widgets.text_box import TextBox 
from spg.context import ctx

plt.rcParams.update({
    "text.usetex": True,
    "font.family": "serif",
    "text.latex.preamble": r"\usepackage{amsmath}\usepackage{amssymb}\usepackage{amsfonts}",
})


def render_latex_surface(
    formula: str,
    fontsize: int = 20,
    color: str | tuple[float, float, float] = "white",
    dpi: int = 200,
) -> Surface:
    # Ensure the formula is wrapped in math mode delimiters
    if not (formula.startswith("$") and formula.endswith("$")):
        formula = f"${formula}$"

    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, formula, fontsize=fontsize, color=color)
    
    buf = io.BytesIO()
    plt.savefig(
        buf,
        format="png",
        dpi=dpi,
        transparent=True,
        bbox_inches="tight",
        pad_inches=0.05,
    )
    plt.close(fig)
    buf.seek(0)
    return image.load(buf, "latex.png").convert_alpha()


class MathTex(TextBox):
    def __init__(
        self,
        uid: str,
        equation: str,
        pos: tuple[int, int] | Vector2,
        fontsize: int = 24,
        text_color: str | tuple[float, float, float] = "white",
        align: str = "center",
        dpi: int = 200,
    ):
        self.equation = equation
        self.fontsize = fontsize
        self.text_color = text_color
        self.dpi = dpi

        self.tex_surface: Surface = render_latex_surface(
            equation, fontsize=fontsize, color=text_color, dpi=dpi
        )
        tex_size = self.tex_surface.get_size()
        px, py_coord = pos if isinstance(pos, tuple) else (int(pos.x), int(pos.y))

        floatified_text_color = float(text_color[0]), float(text_color[1]), float(text_color[2]), 0.0

        super().__init__(
            uid=uid,
            text="",
            align=align,
            pos=(px, py_coord),
            size=tex_size,
            text_color=floatified_text_color,
        )

    def set_equation(self, new_equation: str) -> None:
        """Re-renders the surface only when the equation actually changes."""
        if new_equation != self.equation:
            self.equation = new_equation
            if self.text_color:
                self.tex_surface = render_latex_surface(
                    new_equation,
                    fontsize=self.fontsize,
                    color=self.text_color,
                    dpi=self.dpi,
                )
                self.size = self.tex_surface.get_size()
                
                # Update rect dimensions if TextBox relies on self.rect
                if hasattr(self, "rect"):
                    self.rect.size = self.size

    def bake(self) -> None:
        # Let TextBox draw any background/borders if applicable
        super().bake()
        
        # Blit using rect if available to respect alignment, otherwise fallback to pos
        target_pos = self.rect.topleft if hasattr(self, "rect") else self.pos
        ctx.window.blit(self.tex_surface, target_pos)
