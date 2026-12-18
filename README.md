# vividplot

Publication-style plots in the Vivid colors, one short command each. Every
command returns a plot that you can extend with `+`, combine with `|` and `/`,
and save as PDF, SVG or PNG. Built on plotnine (the Python version of ggplot2);
the Roboto font is included.

This file describes version 0.6.1. For the options of any command, run
`help(vp.box)` (or any other command name).

## Contents

- [Quick start](#quick-start)
- [Data format](#data-format)
- [Plot commands](#plot-commands)
- [Options most commands share](#options-most-commands-share)
- [Notes on single plots](#notes-on-single-plots)
- [Panels (facets)](#panels-facets)
- [Look and settings](#look-and-settings)
- [Colors](#colors)
- [Changing a finished plot](#changing-a-finished-plot)
- [Full ggplot syntax](#full-ggplot-syntax)
- [Saving](#saving)

## Quick start

```python
import vividplot as vp

p = vp.box(df, x="Dose", y="Intensity")      # one command, finished plot
p = p + vp.geom_hline(yintercept=20)          # add to it with +
vp.save(p, "figure1.pdf")                     # PDF, SVG or PNG
```

In a notebook, `p` on its own line shows the plot.

## Data format

- **Long table** (one row per value, one column per variable): `scatter`,
  `line`, `bar`, `box`, `violin`, `hist`, `density`, `umap`, `volcano`.
- **Wide table** (e.g. sites in rows, samples in columns): `heatmap`,
  `clustermap`, `pca`.
- **Sets**: `upset`, `venn2` and `venn3` take a dict of sets or a True/False table.

Column names may contain spaces and symbols, e.g. `y="CV (%)"`.

## Plot commands

| Command | Draws | Main options (defaults) |
| --- | --- | --- |
| `vp.scatter(df, x, y, hue)` | Points; groups get a color, numbers the spectrum gradient | `fit=False` (straight line + Pearson r), `size`, `alpha` |
| `vp.line(df, x, y, hue)` | Mean per x with a band and markers | `errorbar="sd"`, `points=True`, `lw` |
| `vp.bar(df, x, y, hue)` | Group means with error bars and the single values | `errorbar="sd"`, `points=True`, `point_size=1.6`, `alpha`, `lw` |
| `vp.box(df, x, y, hue)` | Median, quartiles, whiskers to 1.5 × IQR, single values | `points=True` (outliers as dots when `False`), `alpha`, `lw` |
| `vp.violin(df, x, y, hue)` | Smoothed distribution with a small box inside | `inner=True`, `points=False`; warns below 20 values per group |
| `vp.hist(df, x, hue)` | Histogram, groups stacked | `binwidth`, `bins=30`, `stack=True` (`False` overlays) |
| `vp.density(df, x, hue)` | Smoothed curves, each with the same area | `alpha`, `lw` |
| `vp.heatmap(table)` | Heatmap with square cells, no clustering | `label`, `center` (0 when values have both signs) |
| `vp.clustermap(table)` | Clustered heatmap with trees and a group bar | `scale=None` (`"row"`, `"col"`), `method="average"`, `metric="euclidean"`, `col_groups`, `group_colors`, `row_labels="auto"`, `cluster_rows=True`, `cluster_cols=True`, `tree_size=3` |
| `vp.pca(table, hue)` | PCA, variance explained in the axis labels | `pcs=(1, 2)`, `samples="columns"`, `scale=False`, `labels=False` |
| `vp.venn2(sets)`, `vp.venn3(sets)` | Proportional Venn diagram of 2 or 3 sets | `show="count"` (`"percent"`, `"both"`), `proportional=True`, `colors`, `alpha`, `lw` |
| `vp.upset(sets)` | Exclusive overlaps of sets | `max_bars=20`, `min_size=1`, `sort="size"` (or `"degree"`), `color`, `show_counts=True` |
| `vp.umap(df, hue=...)` | UMAP or t-SNE from ready coordinates | `x="UMAP1"`, `y="UMAP2"`, `labels=True`, `size=1` |
| `vp.volcano(df)` | Volcano plot: up red, down blue, rest gray | `fc="log2fc"`, `p="padj"`, `label`, `fc_cut=1`, `p_cut=0.05`, `top=3` |

### Examples

```python
vp.bar(df, x="Condition", y="Sites", hue="Genotype", errorbar="sem")
vp.violin(df, x="Enrichment", y="CV", hue="Instrument", lw=1.5)
vp.hist(df, x="CV", hue="Enrichment", binwidth=1.5, stack=False)
vp.density(df, x="RT", hue="Run", alpha=0)
vp.clustermap(table, scale="row", col_groups=conditions, label="z-score")
vp.pca(table, hue=conditions, pcs=(1, 3))
vp.upset({"TiO2": ids1, "PolyTi": ids2, "IMAC": ids3}, sort="degree")
vp.venn3({"TiO2": ids1, "PolyTi": ids2, "IMAC": ids3}, show="both")
vp.volcano(top_table, label="site", fc_cut=0.58)
```

## Options most commands share

| Option | Meaning |
| --- | --- |
| `hue` | Column that splits the data into groups (side by side or in colors) |
| `order`, `hue_order` | Order of the groups, e.g. `order=["DMSO", "10 nM", "1 µM"]` |
| `colors` | List, or dict that pins groups to colors: `{"WT": vp.BLUE, "KO": vp.PURPLE}` |
| `title`, `xlabel`, `ylabel` | Text on the plot |
| `facet` | One panel per value of a column (see [Panels](#panels-facets)) |
| `alpha`, `lw` | Fill opacity and line width in pt, for this plot only |
| `errorbar` | `"sd"`, `"sem"`, `"ci95"` or `None` |

## Notes on single plots

- **Bars** show the mean; error bars are SD unless set otherwise. Say which in
  the figure legend.
- **Violins** need about 20 values per group; for fewer, use `vp.box`.
- **Clustered heatmap**: clustering cannot use missing values. Remove or impute
  them first, or set `cluster_rows=False, cluster_cols=False`. `col_groups`
  takes a dict, a Series or a list with one group per column. Row names are
  shown up to 60 rows. Use `metric="correlation"` for correlation distance.
- **PCA** expects samples in columns (`samples="rows"` otherwise). Sites with
  missing values are left out, with a warning that gives the count.
  `p.explained_variance` holds the percentages of all components.
  `scale=True` also scales each site to unit variance. All points are circles;
  groups differ by color.
- **Venn diagrams** take the same input as `vp.upset`. The numbers in the regions
  count elements in exactly that region and are always exact. Circle areas match
  the set sizes. With two sets, the overlap area is exact too. With three, the
  overlap areas are fitted as closely as circles allow: a warning appears when
  one is off by more than 5% of all elements, and `p.area_error` gives the
  largest difference. For many or awkward overlaps, `vp.upset` is exact.
  `p.counts` holds the region counts.
  A number too large for its region is written beside the diagram, joined to
  its region by a thin line, clear of the circles and the other labels.
- **UpSet**: each bar counts the identifiers found in exactly that combination
  of sets.
- **Volcano** also reads limma `topTable` output directly (`logFC`,
  `adj.P.Val`). `label` names the column with site names; the `top` most
  significant per side are written out.
- **UMAP** draws coordinates computed elsewhere (umap-learn, Scanpy).

## Panels (facets)

```python
vp.hist(df, x="RT", facet="Run")                # up to 4 panels per row
vp.hist(df, x="RT") + vp.facet_wrap("Run", ncol=3)
vp.hist(df, x="RT") + vp.facet_grid("Run")      # one panel per row
vp.hist(df, x="RT") + vp.facet_grid("Run", "Batch")   # rows and columns
```

The figure grows with the number of panels (about 1.6 in per panel, at most
7.2 in wide and 9.5 in tall). Long panel names wrap at `_`, `-`, `.` or spaces.
A size you set yourself always wins: `+ vp.theme(figure_size=(4, 6))`.

## Look and settings

Settings work at three levels: one plot (options such as `lw=1.5`), all new
plots (`vp.DIST`, `vp.use`), or anything ggplot can do (`+`).

### Shared look of bars, boxes, violins, histograms and density curves

| Setting | Default | Changes |
| --- | --- | --- |
| `vp.DIST["alpha"]` | 0.3 | Fill opacity |
| `vp.DIST["lw"]` | 1 | Outline width in pt |
| `vp.DIST["median_lw"]` | 2 | Median line of boxes in pt |
| `vp.DIST["width"]` | 0.69 | Width of bars, boxes and violins |

`vp.DIST.reset()` restores the defaults. Plots already made keep their look.

### Text, font and plot shape

```python
vp.use(base_size=8, square=True, font=None)
```

- `base_size`: label size in pt; ticks and legends are 1 pt smaller.
- `square=False`: the plot area fills the figure instead of being square.
  Heatmaps always keep square cells.
- `font=None` means Roboto; any installed font works, e.g. `font="Arial"`.

## Colors

| Name | Value | Use |
| --- | --- | --- |
| `vp.BLUE` | #1C6AF9 | Main color, first group |
| `vp.PURPLE` | #6D1EA8 | Second group |
| `vp.TURQUOISE` | #0E9496 | Third group |
| `vp.RED` | #FF2B56 | Accent, "up" |
| `vp.GRAY` | #B4B8C0 | Background points |
| `vp.INK` | #222222 | Text, black lines |

`vp.CLUSTERS` holds 12 group colors, used in this order (the first four are the
main colors). For more than 12 groups, merge small ones or pass your own
`colors`.

Gradients: `"dark"`, `"light"`, `"diverging"`, `"spectrum"` (hex values in
`vp.GRADIENTS`).

| Command | Use |
| --- | --- |
| `vp.scale_color_vivid(colors)`, `vp.scale_fill_vivid(colors)` | Groups; list or dict |
| `vp.scale_color_vivid_c(palette="spectrum")`, `vp.scale_fill_vivid_c(palette="light")` | Numbers; `reverse=True` flips |
| `vp.scale_color_vivid_div(midpoint=0)`, `vp.scale_fill_vivid_div(midpoint=0)` | Numbers on both sides of a midpoint |

## Changing a finished plot

```python
p = vp.box(df, x="Dose", y="Intensity")
p + vp.labs(y="log$_2$ intensity", title="EGF dose")          # text
p + vp.scale_color_vivid({"DMSO": vp.GRAY, "1 µM": vp.RED})   # colors
p + vp.geom_hline(yintercept=20)                                # reference line
p + vp.theme(figure_size=(3.5, 3))                              # size in inches
p + vp.theme(aspect_ratio=0.5)                                  # shape of the plot area
p + vp.theme(legend_position="none")                            # no legend
(p1 | p2) / p3                                                  # combine plots
```

`$_2$` writes a subscript: `log$_2$` prints log₂.

## Full ggplot syntax

Everything from plotnine is available with the `vp.` prefix and already uses
the Vivid look:

```python
(vp.ggplot(df, vp.aes("Dose", "Intensity", color="Dose"))
 + vp.geom_boxplot(outlier_shape="")
 + vp.geom_jitter()
 + vp.stat_mean(geom="point", size=3))
```

Building blocks added by vividplot:

| Command | Does |
| --- | --- |
| `vp.stat_mean(geom="col")` | Group means as bars, `"line"` or `"point"` |
| `vp.stat_error(type="sd")` | Error bars; `geom="ribbon"` for a band; `type` `"sd"`, `"sem"` or `"ci95"` |
| `vp.geom_jitter(dodge=None)` | Single values spread sideways only; `dodge=0.8` for groups side by side |
| `vp.geom_centroid_label(vp.aes(label="cluster"))` | Group names in the middle of each group |
| `vp.theme_vivid(base_size=8, square=True)` | The whole look; add it before other `vp.theme(...)`, because it resets them |
| `vp.theme_umap()`, `vp.theme_heatmap()` | Remove axis lines and ticks |
| `vp.update_geom_defaults("point", size=3)` | Change a default of one element for the session |

Outline and fill belong together: mapping only `color` or only `fill` colors
both, until you set the other one yourself.

## Saving

```python
vp.save(p, "figure1.pdf")             # 400 dpi for raster parts
vp.save(p, "figure1.png", dpi=600)
p.save("figure1.svg")                 # plotnine's own save works too
```

Text in PDF and SVG files stays editable (e.g. in Illustrator). PDFs contain
Roboto; for SVGs, install Roboto on the computer that opens them (the files
are in `vividplot/fonts`).

## Font license

Roboto is included under the Apache License 2.0 (`vividplot/fonts/LICENSE.txt`).
