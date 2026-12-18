"""vividplot 0.5: short plotting functions on top of ggplot2 logic.

    import vividplot as vp

    vp.violin(df, x="Dose", y="CV")                  one call, finished plot
    vp.violin(df, x="Dose", y="CV", lw=1.5)          change this plot
    vp.DIST["alpha"] = 0.5                           change all from now on
    vp.box(df, x="Dose", y="CV") + vp.geom_hline(yintercept=20)     add to it

Short functions: scatter, line, bar, box, violin, hist, density, heatmap,
clustermap, pca, upset, venn2, venn3, umap, volcano. Each returns a ggplot, so anything from plotnine (the Python port of
ggplot2) can be added with `+`, and plots combine with `|` and `/`.
The full grammar is here too: vp.ggplot(df, vp.aes(...)) + vp.geom_boxplot().

Most short functions take title, xlabel, ylabel and facet; labels can also be
added later with + vp.labs(...).
Plots with groups also take hue, order, hue_order and colors, for example
colors={"WT": vp.BLUE, "KO": vp.PURPLE}.
"""
import warnings as _warnings
from pathlib import Path as _Path

import matplotlib as _mpl
import numpy as np
import pandas as pd
import plotnine as _p9
from matplotlib import font_manager as _fm
from matplotlib import patheffects as _pe
from mizani.bounds import rescale_mid as _rescale_mid
from plotnine import *  # noqa: F401,F403
from plotnine.scales.scales import Scales as _Scales
from plotnine.scales.scales import scale_type as _scale_type
from plotnine.stats.stat import stat as _stat

__version__ = "0.6.1"

# ---------------------------------------------------------------- colors
BLUE, PURPLE, TURQUOISE, RED = "#1C6AF9", "#6D1EA8", "#0E9496", "#FF2B56"
GRAY, INK = "#B4B8C0", "#222222"
VIVID = [BLUE, PURPLE, TURQUOISE, RED]
CLUSTERS = VIVID + ["#EABA02", "#890715", "#1E0B75", "#3ABEFF",
                    "#D403CE", "#4BD286", "#B28DCD", "#FB8802"]
GRADIENTS = {
    "dark": "#1B0633 #450161 #67179B #5E45D3 #0F71FC #1B9AE4 #47C0CB #8DE4D6 #E6FAF2".split(),
    "light": "#F3FBFA #A8E7E3 #73C6DC #42A6F0 #197FFF #4257E6 #6C30BE #5C0E89 #360A5C".split(),
    "diverging": "#0B2F8A #044FD4 #307AFF #76A7FF #B5CDFE #F6F6F8 #FEBAC4 #FF7E8F #FA2452 #BF0133 #7E0026".split(),
    "spectrum": "#14205E #3A1F84 #601EA1 #8A1FAD #B41DA1 #D9238A #F52862 #FF554A #FF8445 #FFAB46 #FFD050".split(),
}


def _groups(ae, colors, kw):
    kw.setdefault("na_value", GRAY)
    return getattr(_p9, f"scale_{ae}_manual")(values=colors or CLUSTERS, **kw)


def _numbers(ae, palette, reverse, kw):
    cols = GRADIENTS[palette][::-1] if reverse else GRADIENTS[palette]
    kw.setdefault("na_value", "#DDDDDD")
    return getattr(_p9, f"scale_{ae}_gradientn")(colors=cols, **kw)


def scale_color_vivid(colors=None, **kw):
    """Groups. `colors` may be a list or {"WT": BLUE, "KO": PURPLE}."""
    return _groups("color", colors, kw)


def scale_fill_vivid(colors=None, **kw):
    """Groups. `colors` may be a list or {"WT": BLUE, "KO": PURPLE}."""
    return _groups("fill", colors, kw)


def scale_color_vivid_c(palette="spectrum", reverse=False, **kw):
    """Numbers. palette: "spectrum", "dark", "light" or "diverging"."""
    return _numbers("color", palette, reverse, kw)


def scale_fill_vivid_c(palette="light", reverse=False, **kw):
    """Numbers. palette: "light", "dark", "spectrum" or "diverging"."""
    return _numbers("fill", palette, reverse, kw)


def _div(ae, midpoint, reverse, kw):
    def rescaler(x, to=(0, 1), _from=None):
        return _rescale_mid(x, to=to, _from=_from, mid=midpoint)
    return _numbers(ae, "diverging", reverse, {"rescaler": rescaler, **kw})


def scale_color_vivid_div(midpoint=0, reverse=False, **kw):
    """Numbers on both sides of `midpoint`, e.g. log2 fold changes."""
    return _div("color", midpoint, reverse, kw)


def scale_fill_vivid_div(midpoint=0, reverse=False, **kw):
    """Numbers on both sides of `midpoint`, e.g. log2 fold changes."""
    return _div("fill", midpoint, reverse, kw)


scale_colour_vivid, scale_colour_vivid_c, scale_colour_vivid_div = (
    scale_color_vivid, scale_color_vivid_c, scale_color_vivid_div)


# ---------------------------------------------------------------- themes
# Text in saved PDF and SVG files stays text, so it can be edited in Illustrator.
_mpl.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
                      "mathtext.default": "regular"})  # log$_2$ in the same font

# Roboto comes with vividplot (Apache License 2.0, see fonts/LICENSE.txt).
for _f in sorted((_Path(__file__).parent / "fonts").glob("*.ttf")):
    _fm.fontManager.addfont(str(_f))


def _font():
    """First of these fonts that is installed."""
    have = {f.name for f in _fm.fontManager.ttflist}
    return next((n for n in ("Roboto", "Arial", "Helvetica", "Liberation Sans") if n in have), "DejaVu Sans")


class _AutoSize(tuple):
    """The default figure size, told apart from one the user sets: it grows with facets."""


def _wrap(text, width=28):
    """Break a long label at _ - . or spaces, so it fits above or beside a panel."""
    import re
    out, line = [], ""
    for part in re.split(r"(?<=[_\-\. ])", str(text)):
        if line and len(line) + len(part) > width:
            out.append(line)
            line = ""
        line += part
    return "\n".join(out + [line])


class _Square(float):
    """The default aspect ratio of 1, told apart from one the user sets."""


class theme_vivid(_p9.theme_classic):
    """Open frame, 8 pt text, square plot area (square=False to switch off).
    In heatmaps each cell is square instead, unless you set aspect_ratio."""

    def __init__(self, base_size=8, square=True, width=None, height=None, base_family=None):
        super().__init__(base_size=base_size, base_family=base_family or _font())
        small = base_size - 1
        self += _p9.theme(
            figure_size=(_AutoSize((3.5, 3.0)) if width is None and height is None
                         else (width or 3.5, height or 3.0)), dpi=200,
            text=element_text(color=INK, size=base_size),
            axis_title=element_text(size=base_size), axis_text=element_text(size=small, color=INK),
            axis_line=element_line(color=INK, size=0.4), axis_ticks=element_line(color=INK, size=0.4),
            axis_ticks_length=3, axis_ticks_minor=element_blank(),
            plot_title=element_text(size=base_size, ha="left"),
            plot_tag=element_text(size=base_size + 2, weight="bold"),
            legend_title=element_text(size=small), legend_text=element_text(size=small),
            legend_key_size=9, legend_background=element_blank(),
            strip_background=element_blank(), strip_text=element_text(size=base_size, ha="left"),
            strip_text_y=element_text(size=base_size, angle=0, ha="left", va="center"),
            panel_background=element_blank(), plot_background=element_blank(),
        )
        if square:
            self += _p9.theme(aspect_ratio=_Square(1))


_THEME = {}


def use(base_size=8, square=True, font=None):
    """Text size in pt, square plot area and font for all plots from now on."""
    _THEME.update(base_size=base_size, square=square, base_family=font)


def theme_umap():
    """Add to a UMAP or t-SNE: no ticks, no axis lines, small axis names."""
    return _p9.theme(axis_text=element_blank(), axis_ticks=element_blank(),
                     axis_line=element_blank(), axis_title_x=element_text(ha="left"),
                     axis_title_y=element_text(va="bottom"))


def theme_heatmap():
    """Add to a geom_tile() heatmap: no axis lines, no ticks."""
    return _p9.theme(axis_line=element_blank(), axis_ticks=element_blank())


# ---------------------------------------------------------------- geoms
# Same names as in ggplot2, other defaults. Line size 0.56 is 1 pt.
def _defaults(cls, aes=None, params=None):
    return {"DEFAULT_AES": {**cls.DEFAULT_AES, **(aes or {})},
            "DEFAULT_PARAMS": {**cls.DEFAULT_PARAMS, **(params or {})},
            "__doc__": cls.__doc__, "__module__": __name__}


_PT = np.pi ** -0.5  # ggplot line size of a 1 pt line
_SHARED = {"alpha": 0.3, "size": _PT, "color": BLUE, "fill": BLUE}  # boxes, violins, bars, histograms
_SPEC = {
    "geom_boxplot": (_SHARED, {"width": 0.69, "fatten": 2, "outlier_size": 1.2, "outlier_stroke": 0}),
    "geom_violin": (_SHARED, {"width": 0.69, "scale": "width"}),
    "geom_point": ({"color": BLUE, "size": 2, "stroke": 0, "alpha": 0.85}, {}),
    "geom_line": ({"color": BLUE, "size": 0.85}, {}),
    "geom_col": (_SHARED, {"width": 0.69}),
    "geom_bar": (_SHARED, {"width": 0.69}),
    "geom_histogram": (_SHARED, {}),
    "geom_density": (_SHARED, {}),
    "geom_errorbar": ({"color": BLUE, "size": 0.56}, {"width": 0.2}),
    "geom_ribbon": ({"fill": BLUE, "alpha": 0.15}, {}),
    "geom_smooth": ({"color": INK, "fill": GRAY, "alpha": 0.3, "size": 0.56}, {}),
    "geom_tile": ({"fill": BLUE}, {}),
    "geom_text": ({"color": INK, "size": 7}, {}),
    "geom_hline": ({"color": "#777777", "size": 0.35, "linetype": "dashed"}, {}),
    "geom_vline": ({"color": "#777777", "size": 0.35, "linetype": "dashed"}, {}),
}
for _n, (_a, _p) in _SPEC.items():
    _base = getattr(_p9, _n)
    globals()[_n] = type(_base)(_n, (_base,), _defaults(_base, _a, _p))


class _Dist(dict):
    """Shared look of bars, boxes, violins, histograms and density curves.
    Changing a value changes all of them: DIST["alpha"] = 0.5"""
    _FAMILY = ("boxplot", "violin", "col", "bar", "histogram", "density")

    def __setitem__(self, key, value):
        if key not in self:
            raise KeyError(f"{key!r} is not a setting; use one of {list(self)}")
        super().__setitem__(key, value)
        cls = {n: globals()["geom_" + n] for n in self._FAMILY}
        for n, c in cls.items():
            c.DEFAULT_AES.update(alpha=self["alpha"], size=self["lw"] * _PT)
            if n in ("boxplot", "violin", "col", "bar"):
                c.DEFAULT_PARAMS["width"] = self["width"]
        cls["boxplot"].DEFAULT_PARAMS["fatten"] = self["median_lw"] / self["lw"]
        globals()["geom_errorbar"].DEFAULT_AES["size"] = self["lw"] * _PT

    def update(self, *args, **kw):
        for k, v in dict(*args, **kw).items():
            self[k] = v

    def reset(self):
        self.update(_DIST0)


_DIST0 = {"alpha": 0.3, "lw": 1.0, "median_lw": 2.0, "width": 0.69}  # widths of lines in pt
DIST = _Dist(_DIST0)


def update_geom_defaults(geom, **new):
    """Change a default for the whole session, as in ggplot2:
    update_geom_defaults("boxplot", alpha=0.5)"""
    cls = globals()["geom_" + geom.removeprefix("geom_")]
    for k, v in new.items():
        k = "color" if k == "colour" else k
        if k in cls.DEFAULT_AES:
            cls.DEFAULT_AES[k] = v
        elif k in cls.DEFAULT_PARAMS:
            cls.DEFAULT_PARAMS[k] = v
        else:
            raise ValueError(f"{cls.__name__} has no setting {k!r}")


def geom_jitter(mapping=None, data=None, *, width=0.15, dodge=None, seed=1, **kw):
    """Single values, spread sideways only, so the values themselves never move.
    dodge=0.8 places them on dodged boxes or bars."""
    kw.setdefault("size", 1.6)
    pos = (position_jitter(width=width, height=0, random_state=seed) if dodge is None else
           position_jitterdodge(jitter_width=width, jitter_height=0, dodge_width=dodge, random_state=seed))
    return globals()["geom_point"](mapping, data, position=pos, **kw)


# ---------------------------------------------------------------- stats
def stat_mean(mapping=None, data=None, *, geom="col", dodge=0.8, **kw):
    """Group means as geom="col", "line" or "point"."""
    g = globals()["geom_" + geom]
    if geom == "col":
        kw.setdefault("position", position_dodge(dodge))
    return g(mapping, data, stat=stat_summary(fun_y=np.mean, geom="blank"), **kw)


def _spread(kind):
    def f(y):
        y = pd.Series(y).dropna().to_numpy(float)
        m, n = y.mean(), len(y)
        e = y.std(ddof=1) if n > 1 else np.nan
        if kind != "sd":
            e = e / np.sqrt(n)
        if kind == "ci95" and n > 1:
            from scipy.stats import t
            e = e * t.ppf(0.975, n - 1)
        return pd.DataFrame({"y": [m], "ymin": [m - e], "ymax": [m + e]})
    return f


def stat_error(mapping=None, data=None, *, type="sd", geom="errorbar", dodge=0.8, **kw):
    """Mean +/- "sd", "sem" or "ci95" as geom="errorbar" or "ribbon", in the
    color of the group (color=INK for black)."""
    if type not in ("sd", "sem", "ci95"):
        raise ValueError('type must be "sd", "sem" or "ci95"')
    g = globals()["geom_" + geom]
    if geom == "errorbar":
        kw.setdefault("position", position_dodge(dodge))
        kw.setdefault("show_legend", False)
    else:
        kw.setdefault("color", "none")
    return g(mapping, data, stat=stat_summary(fun_data=_spread(type), geom="blank"), **kw)


class stat_centroid(_stat):
    """Median position of each group."""
    REQUIRED_AES = {"x", "y"}
    DEFAULT_PARAMS = {"geom": "text", "position": "identity", "na_rm": False}

    def compute_group(self, data, scales):
        one = data.iloc[[0]].copy()
        one["x"], one["y"] = data["x"].median(), data["y"].median()
        return one


def geom_centroid_label(mapping=None, data=None, **kw):
    """Write each group's name in its middle: geom_centroid_label(aes(label="cluster"))."""
    kw = {"color": INK, "fontweight": "bold", "alpha": 1,
          "path_effects": [_pe.withStroke(linewidth=2.2, foreground="white")], **kw}
    return globals()["geom_text"](mapping, data, stat=stat_centroid(), show_legend=False, **kw)


# ---------------------------------------------------------------- plot object
class _VividScales(_Scales):
    """Vivid colors wherever the user gave no color or fill scale."""

    def add_defaults(self, data, aesthetics):
        pairs = getattr(self, "_pairs", {})
        source = {dst: src for src, dst in pairs.items()}
        for ae in sorted(("color", "fill"), key=lambda a: a not in pairs):
            if not aesthetics or ae not in aesthetics or self.get_scales(ae):
                continue
            col = aesthetics[ae] if aesthetics[ae] in data else ae
            if col not in data:
                continue
            kind = _scale_type(data[col])
            if kind in ("discrete", "ordinal"):
                n = data[col].nunique()
                if n > len(CLUSTERS):
                    raise ValueError(f"{n} groups but only {len(CLUSTERS)} Vivid colors: merge small "
                                     f"groups or add scale_{ae}_manual(values=[...])")
                sc = globals()[f"scale_{source.get(ae, ae)}_vivid"]()
            elif kind == "continuous":
                sc = globals()[f"scale_{source.get(ae, ae)}_vivid_c"]()
            else:
                continue
            if ae in pairs or ae in source:
                sc.aesthetics = ["color", "fill"]
            self.append(sc)
        super().add_defaults(data, aesthetics)


class ggplot(_p9.ggplot):
    """ggplot() with theme_vivid and Vivid colors. Works as in ggplot2:
    ggplot(df, aes("x", "y", color="group")) + geom_point()"""

    def __init__(self, data=None, mapping=None):
        super().__init__(data, mapping)
        self.theme = theme_vivid(**_THEME)

    def _build(self):
        pairs = {}
        for lay in self.layers:
            eff = lay.mapping.inherit(self.mapping) if lay.inherit_aes else lay.mapping
            for src, dst in (("color", "fill"), ("fill", "color")):
                if src not in eff or dst in eff or dst in lay.geom.aes_params:
                    continue
                # an outline only follows the fill where it is part of the shape
                if dst == "color" and not isinstance(
                        lay.geom, (_p9.geom_boxplot, _p9.geom_violin, _p9.geom_density, _p9.geom_point,
                                   _p9.geom_bar, _p9.geom_errorbar)):
                    continue
                lay.mapping[dst] = eff[src]
                pairs[src] = dst
        for src, dst in pairs.items():  # one scale and one legend for both
            own, has = self.scales.get_scales(src), self.scales.get_scales(dst)
            if own and not has:
                own.aesthetics = [*own.aesthetics, dst]
            if hasattr(self.labels, src) and getattr(self.labels, dst, None) is None:
                setattr(self.labels, dst, getattr(self.labels, src))
        # bars and density curves stand on the axis
        if (any(isinstance(lay.geom, (_p9.geom_bar, _p9.geom_density)) for lay in self.layers)
                and not self.scales.get_scales("y")):
            self += scale_y_continuous(expand=(0, 0, 0.05, 0))
        self.scales.__class__ = _VividScales
        self.scales._pairs = pairs
        if not isinstance(self.facet, _p9.facet_null):
            lab = self.facet.labeller
            if all(getattr(lab, k, None) in (None, "label_value") for k in ("rows", "cols")):
                self.facet.labeller = _p9.labeller(rows=_wrap, cols=_wrap)
        super()._build()
        self._set_aspect()
        self._set_size()

    def _set_size(self):
        """Let a figure with facets grow with its panels, unless a size was set."""
        size = self.theme.getp("figure_size")
        if not isinstance(size, _AutoSize) or isinstance(self.facet, _p9.facet_null):
            return
        lay = self._build_objs.layout.layout
        nrow, ncol = int(lay["ROW"].max()), int(lay["COL"].max())
        panel = 1.6 if max(nrow, ncol) > 1 else 2.6
        extra_w = 1.0  # axis text and title
        if isinstance(self.facet, _p9.facet_grid) and self.facet.rows:
            longest = max(max(len(x) for x in _wrap(v).split("\n"))
                          for r in self.facet.rows for v in self.data[r].dropna().unique()) if self.data is not None else 10
            extra_w += 0.07 * longest  # row labels beside the panels
        legend = any(a in self.mapping or any(a in lay_.mapping for lay_ in self.layers)
                     for a in ("color", "fill", "shape"))
        extra_w += 1.0 if legend else 0
        width = min(7.2, extra_w + ncol * panel)
        height = min(9.5, 0.9 + nrow * (panel + 0.25))
        self.theme += _p9.theme(figure_size=(width, height))

    def _set_aspect(self):
        """Square cells for heatmaps; coord_fixed() and user settings win."""
        if not isinstance(self.theme.getp("aspect_ratio"), _Square):
            return
        if isinstance(self.coordinates, coord_fixed):
            self.theme += _p9.theme(aspect_ratio="auto")
            return
        for lay in self._build_objs.layers:
            d = lay.data
            if not isinstance(lay.geom, (_p9.geom_tile, _p9.geom_raster)) or not len(d):
                continue
            view = self._build_objs.layout.panel_params[0]
            (x0, x1), (y0, y1) = view.x.range, view.y.range
            w, h = (d["xmax"] - d["xmin"]).median(), (d["ymax"] - d["ymin"]).median()
            # cells with gaps between them (numeric axes) keep the square plot area
            if all(len(u) < 2 or np.diff(u).min() <= size * 1.01 for u, size in
                   ((np.unique((d["xmin"] + d["xmax"]) / 2), w), (np.unique((d["ymin"] + d["ymax"]) / 2), h))):
                if isinstance(self.coordinates, coord_flip):
                    w, h = h, w  # the ranges are flipped already, the cells are not
                self.theme += _p9.theme(aspect_ratio=float(((y1 - y0) / h) / ((x1 - x0) / w)))
            return


# ---------------------------------------------------------------- short functions
def _levels(s, order=None):
    if order is not None:
        return list(order)
    if isinstance(s.dtype, pd.CategoricalDtype):
        return [c for c in s.cat.categories if (s == c).any()]
    if pd.api.types.is_numeric_dtype(s):
        return sorted(s.dropna().unique())
    return list(pd.unique(s.dropna()))  # in the order of the table


def _is_number(s):
    return pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)


def _table(df, cols, cats):
    """Copy of the needed columns; `cats` {column: order} become categories."""
    missing = [c for c in cols if c is not None and c not in df.columns]
    if missing:
        raise KeyError(f"not a column of the table: {missing}; it has {list(df.columns)}")
    d = df.copy()
    for c, order in cats.items():
        if c is not None:
            lv = _levels(d[c], order)
            d[c] = pd.Categorical(d[c], lv)
            d = d[d[c].notna()]
    return d


def _given(**kw):
    """Geom settings the user gave; lw is in pt."""
    out = {k: v for k, v in kw.items() if v is not None}
    if "lw" in out:
        out["size"] = out.pop("lw") * _PT
    return out


def _look(alpha, lw):
    """The shared look as it is now, so later changes don't alter finished plots."""
    return {"alpha": DIST["alpha"] if alpha is None else alpha,
            "size": (DIST["lw"] if lw is None else lw) * _PT}


_DODGE = 0.8  # distance between paired bars, boxes and violins


def _finish(p, title, xlabel, ylabel, facet, colors=None):
    if colors is not None:
        p = p + scale_color_vivid(colors)
    lab = {k: v for k, v in (("title", title), ("x", xlabel), ("y", ylabel)) if v is not None}
    if lab:
        p = p + labs(**lab)
    if facet:
        n = p.data[facet].nunique()
        nc = min(n, 4)
        p = p + facet_wrap(facet, ncol=nc)
        if facet in (p.mapping.get("color"), p.mapping.get("fill")):  # named above each panel
            p = p + _p9.theme(legend_position="none")
    return p


def _by_group(df, x, y, hue, order, hue_order, facet):
    split = hue is not None and hue != x
    d = _table(df, (x, y, hue, facet), {x: order, **({hue: hue_order} if split else {})})
    d = d.dropna(subset=[y])
    p = ggplot(d, aes(x, y, color=hue if split else x))
    return d, (p if split else p + _p9.theme(legend_position="none")), split


def bar(df, x, y, hue=None, *, errorbar="sd", points=True, order=None, hue_order=None, colors=None,
        alpha=None, lw=None, point_size=1.6, title=None, xlabel=None, ylabel=None, facet=None):
    """Group means with error bars ("sd", "sem", "ci95" or None) and the single values."""
    d, p, split = _by_group(df, x, y, hue, order, hue_order, facet)
    p = p + stat_mean(dodge=_DODGE, **_look(alpha, lw))
    if errorbar:
        p = p + stat_error(type=errorbar, dodge=_DODGE, size=_look(None, lw)["size"])
    if points:
        p = p + geom_jitter(dodge=_DODGE if split else None, size=point_size)
    return _finish(p, title, xlabel, ylabel, facet, colors)


def box(df, x, y, hue=None, *, points=True, order=None, hue_order=None, colors=None,
        alpha=None, lw=None, point_size=1.6, title=None, xlabel=None, ylabel=None, facet=None):
    """Box plot (median, quartiles, whiskers to 1.5 IQR) with the single values."""
    d, p, split = _by_group(df, x, y, hue, order, hue_order, facet)
    p = p + globals()["geom_boxplot"](position=position_dodge(_DODGE), **({"outlier_shape": ""} if points else {}),
                                      **_look(alpha, lw))
    if points:
        p = p + geom_jitter(dodge=_DODGE if split else None, size=point_size)
    return _finish(p, title, xlabel, ylabel, facet, colors)


def violin(df, x, y, hue=None, *, inner=True, points=False, order=None, hue_order=None, colors=None,
           alpha=None, lw=None, point_size=1.6, title=None, xlabel=None, ylabel=None, facet=None):
    """Violin with a small box plot inside (inner=False to leave it out)."""
    d, p, split = _by_group(df, x, y, hue, order, hue_order, facet)
    keys = list(dict.fromkeys(c for c in (x, hue, facet) if c))
    if (d.groupby(keys, observed=True)[y].size() < 20).any():
        _warnings.warn("violin: a group has fewer than 20 values; box() shows small groups better", stacklevel=2)
    g, look = globals(), _look(alpha, lw)
    p = p + g["geom_violin"](position=position_dodge(_DODGE), **look)
    if inner:
        p = p + g["geom_boxplot"](width=0.2 * DIST["width"], outlier_shape="",
                                  position=position_dodge(_DODGE), **look)
    if points:
        p = p + geom_jitter(dodge=_DODGE if split else None, size=point_size)
    return _finish(p, title, xlabel, ylabel, facet, colors)


def scatter(df, x, y, hue=None, *, fit=False, order=None, colors=None, size=None, alpha=None,
            title=None, xlabel=None, ylabel=None, facet=None):
    """Scatter plot. Groups in `hue` get a color and a marker, numbers the spectrum
    gradient. fit=True adds one straight line and Pearson r over all points."""
    number = hue is not None and _is_number(df[hue])
    d = _table(df, (x, y, hue, facet), {} if number else {hue: order}).dropna(subset=[x, y])
    g = globals()
    if number:
        m = aes(x, y, color=hue)
        d = d.sort_values(hue)
    else:
        m = aes(x, y, color=hue, shape=hue) if hue else aes(x, y)
    p = ggplot(d, m) + g["geom_point"](**_given(size=size, alpha=alpha))
    if hue and not number and len(d[hue].cat.categories) > 6:
        p = p + scale_shape_manual(values=list("o^sDvP*Xp<>h"))
    if fit:
        p = p + g["geom_smooth"](aes(group=1), method="lm", se=False, show_legend=False)
        if not facet:
            p = p + annotate("text", x=d[x].max(), y=d[y].min(), ha="right", va="bottom", size=7,
                             color=INK, label=f"r = {np.corrcoef(d[x], d[y])[0, 1]:.2f}")
    return _finish(p, title, xlabel, ylabel, facet, colors)


def line(df, x, y, hue=None, *, errorbar="sd", points=True, order=None, colors=None, lw=None,
         title=None, xlabel=None, ylabel=None, facet=None):
    """Mean line with a band ("sd", "sem", "ci95" or None) and markers."""
    d = _table(df, (x, y, hue, facet), {hue: order}).dropna(subset=[x, y])
    p = ggplot(d, aes(x, y, color=hue) if hue else aes(x, y))
    if errorbar:
        p = p + stat_error(type=errorbar, geom="ribbon")
    p = p + stat_mean(geom="line", **_given(lw=lw))
    if points:
        p = p + stat_mean(geom="point")
    return _finish(p, title, xlabel, ylabel, facet, colors)


def hist(df, x, hue=None, *, binwidth=None, bins=None, stack=True, order=None, colors=None,
         alpha=None, lw=None, title=None, xlabel=None, ylabel="Count", facet=None):
    """Histogram. Groups in `hue` are stacked; stack=False overlays them."""
    d = _table(df, (x, hue, facet), {hue: order}).dropna(subset=[x])
    size = {"binwidth": binwidth, "boundary": 0} if binwidth else {"bins": bins or 30}
    p = ggplot(d, aes(x, color=hue) if hue else aes(x))
    p = p + globals()["geom_histogram"](position="stack" if stack else "identity", **size,
                                        **_look(alpha, lw))
    return _finish(p, title, xlabel, ylabel, facet, colors)


def density(df, x, hue=None, *, order=None, colors=None, alpha=None, lw=None,
            title=None, xlabel=None, ylabel="Density", facet=None):
    """Smoothed distribution; every group has the same area."""
    d = _table(df, (x, hue, facet), {hue: order}).dropna(subset=[x])
    p = ggplot(d, aes(x, color=hue) if hue else aes(x))
    p = p + globals()["geom_density"](**_look(alpha, lw))
    return _finish(p, title, xlabel, ylabel, facet, colors)


def heatmap(table, *, label="", center=None, lw=0.5, title=None, xlabel="", ylabel=""):
    """Heatmap with square cells from a wide table (row names in the index).
    Values on both sides of 0 use the diverging gradient around 0, others "light"."""
    if table.index.has_duplicates or table.columns.has_duplicates:
        raise ValueError("heatmap needs unique row and column names")
    v = table.to_numpy(float)
    d = pd.DataFrame({"_x": np.tile(np.arange(v.shape[1]), v.shape[0]),
                      "_y": np.repeat(np.arange(v.shape[0]), v.shape[1]), "_v": v.ravel()})
    d["_x"] = pd.Categorical(d["_x"], range(v.shape[1]))
    d["_y"] = pd.Categorical(d["_y"], range(v.shape[0])[::-1])
    if center is None and np.nanmin(v) < 0 < np.nanmax(v):
        center = 0
    sc = scale_fill_vivid_c() if center is None else scale_fill_vivid_div(center)
    p = (ggplot(d, aes("_x", "_y", fill="_v")) + globals()["geom_tile"](color="white", size=lw * _PT) + sc
         + scale_x_discrete(labels=[str(c) for c in table.columns], expand=(0, 0))
         + scale_y_discrete(labels=[str(c) for c in table.index[::-1]], expand=(0, 0)) + theme_heatmap() + labs(fill=label))
    return _finish(p, title, xlabel, ylabel, None)


def umap(df, x="UMAP1", y="UMAP2", hue=None, *, labels=True, order=None, colors=None, size=1, alpha=None,
         title=None, xlabel=None, ylabel=None, facet=None):
    """UMAP or t-SNE from ready coordinates. Groups are named on the plot, numbers
    use the spectrum gradient with high values on top."""
    number = hue is not None and _is_number(df[hue])
    d = _table(df, (x, y, hue, facet), {} if number else {hue: order})
    g, look = globals(), _given(size=size, alpha=alpha)
    if hue is None:
        p = ggplot(d, aes(x, y)) + g["geom_point"](color=GRAY, **look)
    elif number:
        p = ggplot(d.sort_values(hue, na_position="first"), aes(x, y, color=hue)) + g["geom_point"](**look)
    else:  # mixed order, so that no group covers another
        p = ggplot(d.sample(frac=1, random_state=0), aes(x, y, color=hue)) + g["geom_point"](**look)
        if labels:
            p = p + geom_centroid_label(aes(label=hue)) + _p9.theme(legend_position="none")
    return _finish(p + theme_umap(), title, xlabel, ylabel, facet, colors)


def save(plot, path, **kw):
    """save(p, "figure1.pdf"), the same as p.save("figure1.pdf")."""
    kw.setdefault("verbose", False)
    kw.setdefault("dpi", 400)
    plot.save(path, **kw)


# ---------------------------------------------------------------- matrices
def colors_for(levels, colors=None):
    """{group: color} in Vivid order; `colors` (list or dict) overrides it."""
    levels = list(levels)
    if isinstance(colors, dict):
        missing = [v for v in levels if v not in colors]
        if missing:
            raise ValueError(f"no color given for: {missing}")
        return {v: colors[v] for v in levels}
    pal = list(colors) if colors is not None else CLUSTERS
    if len(levels) > len(pal):
        raise ValueError(f"{len(levels)} groups but only {len(pal)} colors")
    return dict(zip(levels, pal))


def _wide(table, name):
    if not isinstance(table, pd.DataFrame):
        raise TypeError(f"{name} needs a pandas DataFrame")
    if table.index.has_duplicates or table.columns.has_duplicates:
        raise ValueError(f"{name} needs unique row and column names")
    return table.astype(float)


def _tree(values, method, metric):
    """Leaf order and dendrogram segments (x along leaves 0..n-1, h from 0 up)."""
    from scipy.cluster.hierarchy import dendrogram, linkage
    if len(values) < 2:
        return np.arange(len(values)), pd.DataFrame(columns=["x", "xend", "h", "hend"])
    z = linkage(values, method=method, metric=metric, optimal_ordering=True)
    dn = dendrogram(z, no_plot=True)
    seg = []
    for ic, dc in zip(dn["icoord"], dn["dcoord"]):
        ic = (np.asarray(ic) - 5) / 10
        seg += [(ic[0], ic[0], dc[0], dc[1]), (ic[0], ic[3], dc[1], dc[2]), (ic[3], ic[3], dc[2], dc[3])]
    return np.asarray(dn["leaves"]), pd.DataFrame(seg, columns=["x", "xend", "h", "hend"])


def clustermap(table, *, scale=None, cluster_rows=True, cluster_cols=True, method="average",
               metric="euclidean", col_groups=None, group_colors=None, label="", row_labels="auto",
               center=None, lw=0.5, tree_size=3, title=None):
    """Heatmap with hierarchical clustering and dendrograms; one square per value.

    table        wide DataFrame, e.g. phosphosites in rows and samples in columns
    scale        None, "row" (z-score of each row) or "col"
    method       linkage: "average", "complete", "ward", ...  (scipy)
    metric       distance: "euclidean", "correlation", ...    (scipy)
    col_groups   one group per column (dict, Series or list), drawn as a color bar
    row_labels   True, False or "auto" (shown up to 60 rows)
    tree_size    height of the dendrograms, in cells
    """
    t = _wide(table, "clustermap")
    if scale in ("row", "col"):
        ax = 1 if scale == "row" else 0
        t = t.sub(t.mean(axis=ax), axis=1 - ax).div(t.std(axis=ax, ddof=1), axis=1 - ax)
    elif scale is not None:
        raise ValueError('scale must be None, "row" or "col"')
    if (cluster_rows or cluster_cols) and t.isna().to_numpy().any():
        n = int(t.isna().any(axis=1).sum())
        raise ValueError(f"{n} rows contain missing values, which clustering cannot use: remove or "
                         "impute them first, or set cluster_rows=False, cluster_cols=False")
    v = t.to_numpy()
    nr, nc = v.shape
    ro, rseg = _tree(v, method, metric) if cluster_rows else (np.arange(nr), None)
    co, cseg = _tree(v.T, method, metric) if cluster_cols else (np.arange(nc), None)
    v = v[ro][:, co]
    rows, cols = [str(x) for x in t.index[ro]], [str(x) for x in t.columns[co]]
    # cells: column j at x=j, row i at y=nr-1-i (first row on top)
    d = pd.DataFrame({"x": np.tile(np.arange(nc), nr), "y": np.repeat(np.arange(nr)[::-1], nc),
                      "v": v.ravel()})
    if center is None and np.nanmin(v) < 0 < np.nanmax(v):
        center = 0
    fill = scale_fill_vivid_c() if center is None else scale_fill_vivid_div(center)
    g = globals()
    line = dict(color=INK, size=0.35 * _PT, inherit_aes=False)
    p = (ggplot(d, aes("x", "y")) + g["geom_tile"](aes(fill="v"), color="white", size=lw * _PT) + fill)
    top = nr - 0.5
    if col_groups is not None:
        grp = (pd.Series(col_groups) if not isinstance(col_groups, pd.Series) else col_groups)
        if not isinstance(col_groups, (dict, pd.Series)):
            grp.index = t.columns
        grp = grp.reindex(t.columns[co]).astype(str)
        lv = list(pd.unique(grp))
        pal = colors_for(lv, group_colors)
        gname = grp.name if isinstance(col_groups, pd.Series) and grp.name else "Group"
        a = pd.DataFrame({"x": np.arange(nc), "y": top + 0.85, "g": pd.Categorical(grp.to_numpy(), lv)})
        # these points have no position: they only make the legend
        p = (p + g["geom_point"](aes("x", "y", color="g"), a.assign(x=np.nan), shape="s", size=0.4,
                                 stroke=3.2, alpha=1, fill="none", na_rm=True, inherit_aes=False)
             + geom_tile(aes("x", "y"), a, fill=[pal[x] for x in a["g"]], height=0.7, width=1,
                         color="white", size=lw * _PT, inherit_aes=False)
             + scale_color_manual(values=pal) + labs(color=gname))
        top += 1.3
    if cseg is not None and len(cseg):
        k = tree_size / cseg["hend"].max()
        p = p + geom_segment(aes("x", "y", xend="xend", yend="yend"),
                             cseg.assign(y=top + 0.2 + cseg.h * k, yend=top + 0.2 + cseg.hend * k), **line)
    right = nc - 0.5  # row tree on the right, row names on the left
    if rseg is not None and len(rseg):
        k = tree_size / rseg["hend"].max()
        p = p + geom_segment(aes("x", "y", xend="xend", yend="yend"),
                             rseg.assign(x=right + 0.2 + rseg.h * k, xend=right + 0.2 + rseg.hend * k,
                                         y=nr - 1 - rseg.x, yend=nr - 1 - rseg.xend), **line)
    show = nr <= 60 if row_labels == "auto" else bool(row_labels)
    p = (p + scale_x_continuous(breaks=list(range(nc)), labels=cols, expand=(0, 0.3))
         + scale_y_continuous(breaks=list(range(nr))[::-1] if show else [], labels=rows if show else [],
                              expand=(0, 0.3))
         + coord_fixed(1) + theme_heatmap()
         + _p9.theme(axis_title=element_blank(),
                     axis_text_x=element_text(angle=90 if max(map(len, cols)) > 3 else 0, va="top"))
         + labs(fill=label, title=title))
    width = 0.17 * (nc + (tree_size + 0.5 if rseg is not None else 0)) + (1.3 if show else 0.4) + 1.2
    height = 0.17 * (nr + (tree_size + 0.5 if cseg is not None else 0) + (1.3 if col_groups is not None else 0)) + 0.9
    return p + _p9.theme(figure_size=(min(max(width, 3), 7.2), min(max(height, 2.5), 9.5)))


def pca(table, hue=None, *, pcs=(1, 2), samples="columns", scale=False, order=None, colors=None,
        labels=False, size=None, title=None):
    """PCA of a wide table, with the explained variance in the axis labels.

    table    e.g. phosphosites in rows and samples in columns (samples="rows" if turned)
    hue      one group per sample: dict, Series (indexed by sample) or list
    scale    False centers each feature, True also scales it to unit variance
    Rows with missing values are left out (with a warning)."""
    t = _wide(table, "pca")
    x = t if samples == "rows" else t.T              # samples in rows, features in columns
    keep = x.notna().all(axis=0)
    if not keep.all():
        _warnings.warn(f"pca: {int((~keep).sum())} of {len(keep)} features have missing values "
                       "and were left out", stacklevel=2)
    x = x.loc[:, keep]
    m = x.to_numpy() - x.to_numpy().mean(axis=0)
    if scale:
        sd = m.std(axis=0, ddof=1)
        m = m[:, sd > 0] / sd[sd > 0]
    u, sv, _ = np.linalg.svd(m, full_matrices=False)
    var = sv ** 2 / np.sum(sv ** 2) * 100
    i, j = pcs[0] - 1, pcs[1] - 1
    if max(i, j) >= len(sv):
        raise ValueError(f"only {len(sv)} components can be computed from these data")
    sc = u * sv
    d = pd.DataFrame({"_a": sc[:, i], "_b": sc[:, j], "_s": [str(s) for s in x.index]})
    xl, yl = f"PC{pcs[0]} ({var[i]:.1f}%)", f"PC{pcs[1]} ({var[j]:.1f}%)"
    zero = [geom_hline(yintercept=0, color="#BBBBBB", linetype="solid", size=0.2),
            geom_vline(xintercept=0, color="#BBBBBB", linetype="solid", size=0.2)]
    if hue is None:
        p = ggplot(d, aes("_a", "_b")) + zero + globals()["geom_point"](**_given(size=size or 3))
    else:
        grp = pd.Series(hue) if not isinstance(hue, pd.Series) else hue
        if not isinstance(hue, (dict, pd.Series)):
            grp.index = x.index
        name = grp.name if isinstance(hue, pd.Series) and grp.name else "Group"
        d["_g"] = grp.reindex(x.index).to_numpy()
        if d["_g"].isna().any():
            raise ValueError("hue gives no group for: " + ", ".join(d.loc[d["_g"].isna(), "_s"]))
        d["_g"] = pd.Categorical(d["_g"], _levels(d["_g"], order))
        p = (ggplot(d, aes("_a", "_b", color="_g")) + zero
             + globals()["geom_point"](**_given(size=size or 3)) + labs(color=name))
        if colors is not None:
            p = p + scale_color_vivid(colors)
    if labels:
        p = p + globals()["geom_text"](aes(label="_s"), color=INK, size=6.5, va="bottom", nudge_y=0,
                                       show_legend=False)
    p.explained_variance = var
    return p + labs(x=xl, y=yl, title=title)


def upset(sets, *, min_size=1, max_bars=20, sort="size", color=BLUE, show_counts=True,
          bar_height=4, title=None):
    """UpSet plot of exclusive overlaps, drawn with vividplot alone.

    sets      {"TiO2": ids, "PolyTi": ids, ...} or a True/False table, one column per set
    sort      "size" (largest overlap first) or "degree" (single sets first)
    max_bars  show at most this many overlaps
    """
    if isinstance(sets, pd.DataFrame):
        member = sets.astype(bool)
    else:
        sets = {str(k): set(v) for k, v in sets.items()}
        ids = sorted(set().union(*sets.values()), key=str)
        member = pd.DataFrame({k: [i in v for i in ids] for k, v in sets.items()}, index=ids)
    names = list(member.columns)
    member = member[member.any(axis=1)]
    combo = member.apply(lambda r: tuple(r.to_numpy()), axis=1)
    counts = combo.value_counts()
    counts = counts[counts >= min_size]
    key = ((lambda c: (-counts[c], sum(c))) if sort == "size" else
           (lambda c: (sum(c), -counts[c])))
    combos = sorted(counts.index, key=key)[:max_bars]
    setsize = member.sum()
    order = list(setsize.sort_values(ascending=True).index)        # largest set on top
    k, m = len(order), len(combos)
    row = {n: i for i, n in enumerate(order)}
    g = globals()
    dots = pd.DataFrame([(j, row[n], member.columns.get_loc(n) is not None and c[names.index(n)])
                         for j, c in enumerate(combos) for n in order], columns=["x", "y", "on"])
    links = pd.DataFrame([(j, min(ys), max(ys)) for j, c in enumerate(combos)
                          for ys in [[row[n] for n in order if c[names.index(n)]]] if len(ys) > 1],
                         columns=["x", "y", "yend"])
    hmax = max(counts[c] for c in combos)
    base, kh = k - 0.4, bar_height / hmax
    bars = pd.DataFrame({"xmin": np.arange(m) - 0.35, "xmax": np.arange(m) + 0.35, "ymin": base,
                         "ymax": [base + counts[c] * kh for c in combos], "n": [counts[c] for c in combos]})
    smax = setsize.max()
    kw = min(3.5, 0.6 * max(m, 4)) / smax
    sbar = pd.DataFrame({"xmin": [-0.6 - setsize[n] * kw for n in order], "xmax": -0.6,
                         "ymin": np.arange(k) - 0.3, "ymax": np.arange(k) + 0.3,
                         "n": [setsize[n] for n in order]})
    look = _look(None, None)
    shade = pd.DataFrame({"xmin": -0.5, "xmax": m - 0.5, "ymin": np.arange(0, k, 2) - 0.5,
                          "ymax": np.arange(0, k, 2) + 0.5})
    text = dict(color=INK, size=_THEME.get("base_size", 8) - 1.5, inherit_aes=False)
    p = (ggplot()
         + geom_rect(aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"), shade, fill="#F2F3F5",
                     color="none")
         + geom_rect(aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"), bars, fill=color,
                     color=color, **look)
         + geom_rect(aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"), sbar, fill=color,
                     color=color, **look)
         + geom_segment(aes("x", "y", xend="x", yend="yend"), links, color=color, size=1.6 * _PT)
         + g["geom_point"](aes("x", "y"), dots[~dots.on], color="#D9DBDF", size=2.6, alpha=1)
         + g["geom_point"](aes("x", "y"), dots[dots.on], color=color, size=2.6, alpha=1))
    if show_counts:
        p = (p + g["geom_text"](aes("x", "y", label="n"), bars.assign(x=np.arange(m), y=bars.ymax + 0.12),
                                va="bottom", **text)
             + g["geom_text"](aes("x", "y", label="n"), sbar.assign(x=sbar.xmin - 0.12, y=np.arange(k)),
                              ha="right", **text))
    p = (p + annotate("text", x=-0.75, y=base + bar_height / 2, label="Overlap size", ha="right",
                      va="center", color=INK, size=_THEME.get("base_size", 8) - 1)
         + annotate("text", x=-0.6 - smax * kw / 2, y=-0.95, label="Set size", va="top", color=INK,
                    size=_THEME.get("base_size", 8) - 1)
         + scale_y_continuous(breaks=list(range(k)), labels=order, expand=(0, 0),
                              limits=(-1.6, base + bar_height + 0.9))
         + scale_x_continuous(expand=(0, 0), limits=(-0.6 - smax * kw - 1.7, m - 0.2)) + coord_fixed(1)
         + _p9.theme(axis_line=element_blank(), axis_ticks=element_blank(), axis_text_x=element_blank(),
                     axis_title=element_blank())
         + labs(title=title))
    w = 0.22 * (m + 0.6 + smax * kw + 2) + 0.15 * max(map(len, order)) + 0.4
    h = 0.22 * (k + bar_height + 2.5) + 0.5
    return p + _p9.theme(figure_size=(min(max(w, 3), 7.2), max(h, 2.2)))


# ---------------------------------------------------------------- venn diagrams
def _membership(sets, n):
    if isinstance(sets, pd.DataFrame):
        member = sets.astype(bool)
    else:
        sets = {str(k): set(v) for k, v in sets.items()}
        ids = sorted(set().union(*sets.values()), key=str)
        member = pd.DataFrame({k: [i in v for i in ids] for k, v in sets.items()}, index=ids)
    if member.shape[1] != n:
        raise ValueError(f"venn{n} needs exactly {n} sets, got {member.shape[1]}")
    if (member.sum() == 0).any():
        raise ValueError("every set needs at least one element")
    return member[member.any(axis=1)]


def _lens(d, r1, r2):
    """Area where two circles overlap."""
    if d >= r1 + r2:
        return 0.0
    if d <= abs(r1 - r2):
        return np.pi * min(r1, r2) ** 2
    a = r1 ** 2 * np.arccos((d * d + r1 * r1 - r2 * r2) / (2 * d * r1))
    b = r2 ** 2 * np.arccos((d * d + r2 * r2 - r1 * r1) / (2 * d * r2))
    return a + b - 0.5 * np.sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2))


def _distance(r1, r2, area):
    """Distance between two circle centres whose overlap has this area."""
    from scipy.optimize import brentq
    if area <= 0:
        return r1 + r2 + 0.04 * max(r1, r2)
    if area >= np.pi * min(r1, r2) ** 2 * 0.999:
        return abs(r1 - r2)
    return brentq(lambda d: _lens(d, r1, r2) - area, abs(r1 - r2) + 1e-9, r1 + r2 - 1e-9)


def _regions(cx, cy, rr, n=260):
    """Grid over the circles: which circles each point lies in, its cell area, and
    its distance to the nearest circle edge."""
    pad = 0.02
    x0, x1 = min(cx - rr) - pad, max(cx + rr) + pad
    y0, y1 = min(cy - rr) - pad, max(cy + rr) + pad
    gx, gy = np.meshgrid(np.linspace(x0, x1, n), np.linspace(y0, y1, n))
    gx, gy = gx.ravel(), gy.ravel()
    dist = np.sqrt((gx[:, None] - cx) ** 2 + (gy[:, None] - cy) ** 2)
    inside = dist < rr
    cell = (x1 - x0) / (n - 1) * (y1 - y0) / (n - 1)
    edge = np.abs(dist - rr).min(axis=1)
    return gx, gy, inside, cell, edge


def _venn(sets, n, *, colors, show, proportional, alpha, lw, title, decimals):
    member = _membership(sets, n)
    names = list(member.columns)
    combos = [tuple(bool(b) for b in c) for c in
              ([(1, 0), (0, 1), (1, 1)] if n == 2 else
               [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1)])]
    key = member.apply(lambda r: tuple(bool(x) for x in r), axis=1)
    count = {c: int((key == c).sum()) for c in combos}
    total = len(member)
    size = member.sum().to_numpy(float)
    if proportional:
        rr = np.sqrt(size / size.max())                       # largest circle has radius 1
        unit = np.pi / size.max()                              # area per element
        pair = lambda i, j: member.iloc[:, i].mul(member.iloc[:, j]).sum() * unit
        if n == 2:
            d = _distance(rr[0], rr[1], pair(0, 1))
            cx, cy = np.array([-d / 2, d / 2]), np.zeros(2)
        else:
            from scipy.optimize import minimize
            d0 = np.array([_distance(rr[0], rr[1], pair(0, 1)), _distance(rr[0], rr[2], pair(0, 2)),
                           _distance(rr[1], rr[2], pair(1, 2))])
            target = np.array([count[c] for c in combos]) * unit

            def place(ds):
                ab, ac, bc = np.abs(ds)
                x = (ab ** 2 + ac ** 2 - bc ** 2) / (2 * ab) if ab > 0 else 0
                y = np.sqrt(max(ac ** 2 - x ** 2, 0))
                return np.array([0, ab, x]), np.array([0, 0, -y])

            def miss(ds, grid=120):
                cx, cy = place(ds)
                _, _, inside, cell, _ = _regions(cx, cy, rr, grid)
                got = np.array([np.all(inside == np.array(c), axis=1).sum() * cell for c in combos])
                return np.sum((got - target) ** 2)

            best = minimize(miss, d0, method="Nelder-Mead", options={"xatol": 1e-3, "fatol": 1e-6, "maxiter": 300})
            cx, cy = place(best.x if best.fun < miss(d0) else d0)
    else:
        rr = np.ones(n)
        cx, cy = ((np.array([-0.55, 0.55]), np.zeros(2)) if n == 2 else
                  (np.array([-0.55, 0.55, 0]), np.array([0.32, 0.32, -0.63])))
    cx, cy = cx - (cx.min() + cx.max()) / 2 - (rr[cx.argmax()] - rr[cx.argmin()]) / 2 * 0, cy - cy.mean()
    gx, gy, inside, cell, edge = _regions(cx, cy, rr)
    grid_in = inside
    # how far the drawn areas are from the counts, as a share of all elements
    off = None
    if proportional:
        unit = np.pi / size.max()
        drawn = {c: np.all(inside == np.array(c), axis=1).sum() * cell / unit for c in combos}
        off = max(abs(drawn[c] - count[c]) for c in combos) / total
        if off > 0.05:
            _warnings.warn(f"venn{n}: an overlap area is off by up to {off:.0%} of all elements; three "
                           "circles cannot show these counts exactly. The numbers are exact; "
                           "for exact areas use vp.upset()", stacklevel=3)
    pal = list(colors) if colors is not None else VIVID[:n]
    t = np.linspace(0, 2 * np.pi, 361)
    circ = pd.concat([pd.DataFrame({"x": cx[i] + rr[i] * np.cos(t), "y": cy[i] + rr[i] * np.sin(t), "s": str(i)})
                      for i in range(n)])
    look = _look(alpha, lw)
    p = ggplot()
    for i in range(n):
        p = p + geom_polygon(aes("x", "y"), circ[circ.s == str(i)], fill=pal[i], color=pal[i], **look)
    # ---- labels: inside their region if they fit, else outside with a line
    small = _THEME.get("base_size", 8) - 1
    fig_w, fig_h = 3.5, 3.0                      # the default figure size, in inches

    def box(x, y, text, size, ha="center", va="center", k=1.0):
        lines = text.split("\n")
        w = max(len(t) for t in lines) * 0.56 * size / 72 / k + 0.03 / k
        h = len(lines) * 1.2 * size / 72 / k + 0.03 / k
        x0 = x - w / 2 if ha == "center" else x if ha == "left" else x - w
        y0 = y - h / 2 if va == "center" else y if va == "bottom" else y - h
        return np.array([x0, y0, x0 + w, y0 + h])

    def corners(bx, m=5):
        xs, ys = np.meshgrid(np.linspace(bx[0], bx[2], m), np.linspace(bx[1], bx[3], m))
        return xs.ravel(), ys.ravel()

    def in_circles(x, y):
        return np.sqrt((x[:, None] - cx) ** 2 + (y[:, None] - cy) ** 2) < rr

    def clash(b1, b2, gap=0.02):
        return not (b1[2] + gap < b2[0] or b2[2] + gap < b1[0] or b1[3] + gap < b2[1] or b2[3] + gap < b1[1])

    mx, my = cx.mean(), cy.mean()
    texts = []
    for c in combos:
        if count[c] == 0 and proportional:
            continue
        pct = f"{100 * count[c] / total:.{decimals}f}%"
        texts.append((c, {"count": f"{count[c]:,}", "percent": pct, "both": f"{count[c]:,}\n({pct})"}[show]))
    name_txt = [f"{names[i]} ({int(size[i]):,})" for i in range(n)]

    k = min(fig_w - 0.4, fig_h - 0.4) / (2 * (max(np.abs(cx).max(), np.abs(cy).max()) + rr.max() + 0.6))
    for _ in range(3):                           # the scale depends on what lies outside
        names_out = []
        for i in range(n):
            vx, vy = cx[i] - mx, cy[i] - my
            if np.hypot(vx, vy) < 1e-9:
                vx, vy = 0, 1
            u = np.array([vx, vy]) / np.hypot(vx, vy)
            x, y = cx[i] + u[0] * (rr[i] + 0.08), cy[i] + u[1] * (rr[i] + 0.08)
            ha = "left" if u[0] > 0.3 else "right" if u[0] < -0.3 else "center"
            va = "bottom" if u[1] > 0.3 else "top" if u[1] < -0.3 else "center"
            names_out.append((x, y, name_txt[i], ha, va, box(x, y, name_txt[i], small + 1, ha, va, k)))
        taken = [nb[5] for nb in names_out]
        inside, outside, c_of = [], [], {}
        for c, text in texts:
            here = np.all(grid_in == np.array(c), axis=1)
            ok = False
            if here.any():
                order = np.argsort(-np.where(here, edge, -1))[:40]
                for j in order:
                    if not here[j]:
                        break
                    bx = box(gx[j], gy[j], text, small, k=k)
                    px, py = corners(bx)
                    if np.all(np.all(in_circles(px, py) == np.array(c), axis=1)):
                        inside.append((gx[j], gy[j], text))
                        taken.append(bx)
                        ok = True
                        break
            if not ok:
                if here.any():
                    j = np.argmax(np.where(here, edge, -1))
                    ax_, ay_ = gx[j], gy[j]
                else:                            # no room at all: point at where the circles meet
                    sel = [i for i in range(n) if c[i]]
                    ax_, ay_ = cx[sel].mean(), cy[sel].mean()
                outside.append((ax_, ay_, text))
                c_of[text] = c
        placed = []

        def cross(p1, p2, q1, q2):
            d = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            return (d(p1, p2, q1) * d(p1, p2, q2) < 0) and (d(q1, q2, p1) * d(q1, q2, p2) < 0)

        for ax_, ay_, text in outside:
            best = None
            for ang in np.radians(np.arange(0, 360, 10)):
                t = np.linspace(0, 3.5, 351)
                rx, ry = ax_ + t * np.cos(ang), ay_ + t * np.sin(ang)
                free = ~in_circles(rx, ry).any(axis=1)
                if not free.any():
                    continue
                t_out = t[np.argmax(free)]
                ha = "left" if np.cos(ang) > 0.25 else "right" if np.cos(ang) < -0.25 else "center"
                va = "bottom" if np.sin(ang) > 0.25 else "top" if np.sin(ang) < -0.25 else "center"
                for rad in np.arange(0.06, 1.6, 0.06):
                    x, y = ax_ + (t_out + rad) * np.cos(ang), ay_ + (t_out + rad) * np.sin(ang)
                    bx = box(x, y, text, small, ha, va, k)
                    px, py = corners(bx)
                    if in_circles(px, py).any() or any(clash(bx, o) for o in taken):
                        continue
                    ex, ey = min(max(ax_, bx[0]), bx[2]), min(max(ay_, bx[1]), bx[3])
                    length = np.hypot(ex - ax_, ey - ay_)
                    hits = sum(cross((ax_, ay_), (ex, ey), (q[0], q[1]), (q[8], q[9])) for q in placed)
                    # part of the line that runs through circles the region is not in
                    sx, sy = np.linspace(ax_, ex, 30), np.linspace(ay_, ey, 30)
                    other = np.any(in_circles(sx, sy) & ~np.array(c_of[text], bool), axis=1).mean()
                    through = any(np.any((sx > o[0] - 0.02) & (sx < o[2] + 0.02) & (sy > o[1] - 0.02)
                                         & (sy < o[3] + 0.02)) for o in taken)
                    score = length + 1.5 * hits + 0.8 * other * length + 3.0 * through
                    if best is None or score < best[0]:
                        best = (score, (ax_, ay_, x, y, text, ha, va, bx, ex, ey))
                    break                        # nearest free spot on this ray is enough
            if best is None:                     # give up nicely: far out, no clash check
                base = np.arctan2(ay_ - my, ax_ - mx)
                x, y = ax_ + 2.6 * np.cos(base), ay_ + 2.6 * np.sin(base)
                bx = box(x, y, text, small, k=k)
                done = (ax_, ay_, x, y, text, "center", "center", bx,
                        min(max(ax_, bx[0]), bx[2]), min(max(ay_, bx[1]), bx[3]))
            else:
                done = best[1]
            taken.append(done[7])
            placed.append(done)
        allb = np.array(taken + [[cx.min() - rr.max(), cy.min() - rr.max(), cx.max() + rr.max(), cy.max() + rr.max()]])
        ext = (allb[:, 0].min(), allb[:, 1].min(), allb[:, 2].max(), allb[:, 3].max())
        k_new = min((fig_w - 0.3) / (ext[2] - ext[0]), (fig_h - 0.45) / (ext[3] - ext[1]))
        if abs(k_new - k) / k < 0.05:
            break
        k = k_new
    if inside:
        lab = pd.DataFrame(inside, columns=["x", "y", "l"])
        p = p + globals()["geom_text"](aes("x", "y", label="l"), lab, color=INK, size=small, lineheight=1.1)
    for ax_, ay_, x, y, text, ha, va, bx, ex, ey in placed:   # the line ends on the label's box
        p = (p + annotate("segment", x=ax_, y=ay_, xend=ex, yend=ey, color="#777777", size=0.25 * _PT)
             + annotate("point", x=ax_, y=ay_, color="#777777", size=0.6)
             + annotate("text", x=x, y=y, label=text, ha=ha, va=va, color=INK, size=small, lineheight=1.1))
    for x, y, l, ha, va, _b in names_out:
        p = p + annotate("text", x=x, y=y, label=l, ha=ha, va=va, color=INK, size=small + 1)
    pad = 0.05
    xl, yl = (ext[0] - pad, ext[2] + pad), (ext[1] - pad, ext[3] + pad)
    p = (p + coord_fixed(1, xlim=xl, ylim=yl, expand=False)
         + _p9.theme(axis_line=element_blank(), axis_ticks=element_blank(), axis_text=element_blank(),
                     axis_title=element_blank())
         + labs(title=title))
    p.area_error = off  # largest area mismatch, as a share of all elements (None if not proportional)
    p.counts = {"&".join(n_ for n_, b in zip(names, c) if b): count[c] for c in combos}
    return p


def venn2(sets, *, colors=None, show="count", proportional=True, alpha=None, lw=None, title=None, decimals=1):
    """Venn diagram of two sets with circle and overlap areas proportional to the counts.

    sets          {"TiO2": ids, "PolyTi": ids} or a True/False table with 2 columns
    show          "count", "percent" (of all elements) or "both"
    proportional  False draws equal circles
    """
    return _venn(sets, 2, colors=colors, show=show, proportional=proportional, alpha=alpha, lw=lw,
                 title=title, decimals=decimals)


def venn3(sets, *, colors=None, show="count", proportional=True, alpha=None, lw=None, title=None, decimals=1):
    """Venn diagram of three sets. Circle areas match the set sizes; overlap areas are
    fitted as closely as three circles allow (a warning says when they are off by more
    than 5% of all elements). The numbers written in the regions are always exact.

    sets          {"TiO2": ids, "PolyTi": ids, "IMAC": ids} or a True/False table with 3 columns
    show          "count", "percent" (of all elements) or "both"
    proportional  False draws equal circles
    """
    return _venn(sets, 3, colors=colors, show=show, proportional=proportional, alpha=alpha, lw=lw,
                 title=title, decimals=decimals)


# ---------------------------------------------------------------- recipes
def volcano(df, fc="log2fc", p="padj", label=None, *, fc_cut=1, p_cut=0.05, top=3, title=None):
    """Volcano plot: up red, down blue, rest gray; `label` names a column whose
    `top` most significant entries per side are written out. Returns a ggplot."""
    limma = {"log2fc": "logFC", "padj": "adj.P.Val"}  # topTable names
    fc, p = (c if c in df.columns or limma.get(c) not in df.columns else limma[c] for c in (fc, p))
    d = df.dropna(subset=[fc, p]).copy()
    d["_y"] = -np.log10(d[p].clip(lower=d.loc[d[p] > 0, p].min()))
    d["_x"] = d[fc]
    up, dn = (d[p] < p_cut) & (d[fc] >= fc_cut), (d[p] < p_cut) & (d[fc] <= -fc_cut)
    names = [f"Down ({dn.sum()})", "Not significant", f"Up ({up.sum()})"]
    d["_s"] = pd.Categorical(np.select([dn, up], [names[0], names[2]], names[1]), names)
    d = d.sort_values("_s", key=lambda s: s != names[1])
    xm, ym = d["_x"].abs().max() * 1.08, d["_y"].max() * 1.1
    g = globals()
    layers = [g["geom_vline"](xintercept=[-fc_cut, fc_cut]), g["geom_hline"](yintercept=-np.log10(p_cut)),
              g["geom_point"](aes(color="_s", shape="_s"), size=1.4, alpha=0.8)]
    if label:
        xm /= 0.45
        rows = []
        for mask, side in ((up, 1), (dn, -1)):
            last = np.inf
            for _, r in d.loc[mask.index[mask]].nlargest(top, "_y").iterrows():
                last = min(r["_y"], last - ym * 0.07)
                rows.append((r["_x"], r["_y"], side * xm * 0.5, last, str(r[label]), "left" if side > 0 else "right"))
        t = pd.DataFrame(rows, columns=["_x", "_y", "_x2", "_y2", "_l", "_ha"])
        layers.append(geom_segment(aes("_x", "_y", xend="_x2", yend="_y2"), t, inherit_aes=False,
                                   color="#777777", size=0.25))
        for ha, s in t.groupby("_ha"):
            layers.append(g["geom_text"](aes("_x2", "_y2", label="_l"), s, inherit_aes=False, ha=ha, size=6.5,
                                         nudge_x=xm * 0.02 * (1 if ha == "left" else -1)))
    return (ggplot(d, aes("_x", "_y")) + layers
            + scale_color_manual(values=dict(zip(names, (BLUE, GRAY, RED))), breaks=[names[0], names[2]])
            + scale_shape_manual(values=dict(zip(names, ("^", "o", "o"))), breaks=[names[0], names[2]])
            + coord_cartesian(xlim=(-xm, xm), ylim=(0, ym))
            + labs(x="log$_2$ fold change", y="−log$_{10}$ adjusted p", color="", shape="", title=title))


__all__ = [n for n in globals() if not n.startswith("_") and n not in ("np", "pd")]
