import pandas as pd
from matplotlib.figure import Figure


def draw_waterfall(reasons, limit=9):
    order = reasons["shap"].abs().sort_values(ascending=False).index
    main = reasons.loc[order[:limit]]
    rest = reasons.loc[order[limit:]]

    names = [f"{len(rest)} other features"]
    values = [rest["shap"].sum()]
    for row in main.iloc[::-1].itertuples():
        value = "none" if pd.isna(row.value) else row.value
        names.append(f"{row.feature} = {value}")
        values.append(row.shap)

    fig = Figure(figsize=(9, 4.5), layout="constrained")
    ax = fig.subplots()
    base = reasons["base"].iloc[0]
    position = base
    for name, value in zip(names, values):
        color = "crimson" if value > 0 else "steelblue"
        bar = ax.barh(name, value, left=position, color=color)
        ax.bar_label(bar, labels=[f"{value:+.2f}"], padding=4)
        position = position + value

    ax.axvline(base, color="gray", linestyle=":")
    ax.axvline(position, color="black", linestyle=":")
    ax.use_sticky_edges = False
    ax.margins(x=0.12)
    ax.set_xlabel("model output")
    ax.set_title(f"start {base:.2f}  ->  end {position:.2f}")
    return fig
