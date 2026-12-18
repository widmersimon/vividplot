# vividplot

Publication-style plots in the Vivid color scheme. Short functions for everyday
plots, ggplot2 logic underneath (built on plotnine), Roboto included.

## Install

    pip install vividplot-0.5.0-py3-none-any.whl     # from the wheel
    pip install -e path/to/vividplot-source           # from the source folder, editable

## Use

    import vividplot as vp

    p = vp.violin(df, x="Dose", y="CV", lw=1.5)
    p = p + vp.geom_hline(yintercept=20)           # add to any plot with +
    vp.save(p, "figure1.pdf")

    vp.DIST["alpha"] = 0.5                         # bars, boxes, violins, histograms
    vp.use(base_size=9)                            # text size for all plots

Plots: scatter, line, bar, box, violin, hist, density, heatmap, clustermap, pca,
upset, umap, volcano. Run `help(vp.clustermap)` for the options of each.

Colors: `vp.BLUE`, `vp.PURPLE`, `vp.TURQUOISE`, `vp.RED`, `vp.GRAY`, the 12
cluster colors in `vp.CLUSTERS`, and the gradients "dark", "light", "diverging"
and "spectrum" (e.g. `vp.scale_fill_vivid_c("dark")`).

## Font

Roboto (Apache License 2.0) is included in `vividplot/fonts` with its license.
