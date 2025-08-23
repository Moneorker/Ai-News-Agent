# utils/charts.py
from pyecharts.charts import Line, Bar
from pyecharts import options as opts
from datetime import datetime
from decimal import Decimal

def _is_number(v) -> bool:
    if v is None:
        return False
    if isinstance(v, (int, float, Decimal)):
        return True
    try:
        float(v)
        return True
    except Exception:
        return False

def _to_float(v) -> float:
    if v is None:
        return 0.0
    if isinstance(v, (int, float, Decimal)):
        return float(v)
    try:
        return float(str(v))
    except Exception:
        return 0.0
    

#检查是不是日期类似的数据
def _looks_like_date(s: str) -> bool:
    if not isinstance(s, str):
        s = str(s)
    for fmt in (
        "%Y-%m-%d", "%Y/%m/%d", "%Y-%m", "%Y/%m",
        "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"
    ):
        try:
            datetime.strptime(s, fmt)
            return True
        except Exception:
            pass
    return False


#用日期来推断应该使用什么图形列表
def _infer_chart_type(x_values):
    return "line" if any(_looks_like_date(str(v)) for v in x_values[:10]) else "bar"

def auto_chart(columns, rows, title="Auto Chart") -> str:
    """
    第一列视为维度，其后所有“可转为数值”的列作为系列；
    返回 pyecharts 的 render_embed HTML 片段。无可视化列则返回空字符串。
    """
    if not rows or len(columns) < 2:
        return ""

    rows = rows[:200]  # 限制行数，避免前端卡顿
    x = [str(r[0]) for r in rows]

    # 找出数值列索引（从第 2 列开始）
    numeric_idx = []
    for i in range(1, len(columns)):
        ok = True
        for r in rows:
            v = r[i]
            if v is None:
                continue
            if not _is_number(v):
                ok = False
                break
        if ok:
            numeric_idx.append(i)

    if not numeric_idx:
        return ""  # 没有数值列就不画图

    ctype = _infer_chart_type(x)
    chart = Line() if ctype == "line" else Bar()
    chart.add_xaxis(x)

    for i in numeric_idx:
        y = [_to_float(r[i]) for r in rows]
        if ctype == "line":
            chart.add_yaxis(series_name=columns[i], y_axis=y, is_smooth=True)  # 仅折线支持 is_smooth
        else:
            chart.add_yaxis(series_name=columns[i], y_axis=y)                  # 柱状图不要传 is_smooth

    chart.set_global_opts(
        title_opts=opts.TitleOpts(title=title),
        tooltip_opts=opts.TooltipOpts(trigger="axis"),
        datazoom_opts=[opts.DataZoomOpts(type_="inside"), opts.DataZoomOpts()],
        # ✅ 兼容 1.9.x：用 AxisOpts(axislabel_opts=LabelOpts(...))，而不是 AxisLabelOpts
        xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(rotate=30)),
        legend_opts=opts.LegendOpts(type_="scroll")
    )
    return chart.render_embed()
