import json
import time
from dataclasses import dataclass
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, kruskal
from sample_characterization import OUTPUT_DIRS as CHARACTERIZATION_DIRS
from sample_extract import STRATA_CONFIG, load_edges
from sample_metrics import SAMPLES

plt.switch_backend("Agg")

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
# Output folder of each sample
OUTPUT_DIRS = {
    "positive": BASE / "data" / "sample_report",
    "zero": BASE / "data" / "sample_report_zero",
}
SAMPLE_TITLES = {"positive": "Fan-In > 0", "zero": "Fan-In = 0"}

ALPHA = 0.05
LOG_SCALE_ABOVE = 100
STRATUM_COLORS = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95"]
SINGLE_COLOR = "#9ec5f4"
DEFINITION_COLORS = ["#2a78d6", "#eb6834"]
TEXT_COLOR = "#52514e"

METRIC_LABELS = {
    "n_files": "Cantidad de archivos",
    "loc": "Líneas de código totales",
    "loc_file_mean": "Líneas por archivo (media del paquete)",
    "loc_file_max": "Líneas del archivo más largo",
    "n_functions": "Cantidad de funciones",
    "n_classes": "Cantidad de clases",
    "func_length_mean": "Largo de las funciones (media del paquete)",
    "func_length_median": "Largo de las funciones (mediana del paquete)",
    "func_length_max": "Largo de la función más larga",
    "params_mean": "Parámetros por función (media del paquete)",
    "edges_per_file": "Importaciones internas por archivo",
    "coupled_files_pct": "% de archivos conectados",
    "components": "Grupos de archivos desconectados",
    "cyclic_files_pct": "% de archivos en ciclos de importación",
    "density": "Densidad de importaciones",
    "instability_mean": "Inestabilidad media",
    "centrality_median": "Centralidad de los archivos (mediana del paquete)",
    "func_fan_in_mean": "Llamadas recibidas por función (media)",
    "func_fan_out_mean": "Llamadas hechas por función (media)",
    "func_dep_score_mean": "Puntaje de dependencia por función (media)",
    "func_coupled_pct": "% de funciones conectadas",
    "class_fan_in_mean": "Llamadas recibidas por clase (media)",
    "class_fan_out_mean": "Llamadas hechas por clase (media)",
    "class_dep_score_mean": "Puntaje de dependencia por clase (media)",
}

# Rows of the typical package profile; condition labels come from the characterization data
PROFILE_ROWS = [
    ("metric", "n_files", "Archivos (mediana)"),
    ("metric", "loc", "Líneas de código (mediana)"),
    ("metric", "loc_file_mean", "Líneas por archivo (mediana)"),
    ("condition", "has_functions", None),
    ("metric", "n_functions", "Funciones (mediana)"),
    ("metric", "func_length_median", "Largo de las funciones en líneas (mediana)"),
    ("metric", "params_mean", "Parámetros por función (mediana)"),
    ("condition", "uses_classes", None),
    ("condition", "has_internal_imports", None),
    ("metric", "edges_per_file", "Importaciones internas por archivo (mediana)"),
    ("condition", "has_cycles", None),
    ("metric", "instability_mean", "Inestabilidad media (mediana)"),
    ("metric", "centrality_median", "Centralidad de los archivos (mediana)"),
    ("condition", "single_file", None),
    ("condition", "max_lines", None),
    ("condition", "max_functions", None),
]

DEFINITIONS = [
    {"condition": "max_lines", "name": "Paquete trivial", "source": "Abdalkareem et al. (2017)",
     "original": "≤ 35 líneas de código y complejidad ciclomática ≤ 10",
     "reported": "16,8 % de los paquetes de la red de dependencias (Chowdhury et al., 2022)",
     "not_measured": "JTMetrics no mide complejidad ciclomática"},
    {"condition": "max_functions", "name": "Micropaquete", "source": "Kula et al. (2017)",
     "original": "≤ 1 función en el archivo de entrada del paquete",
     "reported": "Hasta 47 % de los paquetes analizados (Kula et al., 2017)",
     "not_measured": "se cuentan las funciones de todo el paquete, sin identificar el archivo de entrada"},
]

REFERENCES = [
    "Abdalkareem, R., Nourry, O., Wehaibi, S., Mujahid, S., & Shihab, E. (2017). Why do developers use trivial "
    "packages? An empirical case study on npm. ESEC/FSE 2017.",
    "Chowdhury, M. A. R., Abdalkareem, R., Shihab, E., & Adams, B. (2022). On the untriviality of trivial packages: "
    "An empirical study of npm JavaScript packages. IEEE Transactions on Software Engineering.",
    "Cochran, W. G. (1977). Sampling Techniques (3rd ed.), cap. 5. Wiley.",
    "Francisco, C. A., & Fuller, W. A. (1991). Quantile estimation with a complex survey design. "
    "The Annals of Statistics, 19(1), 454-469.",
    "Kula, R. G., Ouni, A., German, D. M., & Inoue, K. (2017). On the impact of micro-packages: An empirical study "
    "of the npm JavaScript ecosystem. arXiv:1709.04638.",
]


# A group shown side by side in tables and figures: one stratum, or the whole sample
@dataclass
class Column:
    header: str
    tick: str
    description: str
    metrics: pd.DataFrame
    conditions: pd.Series
    packages: pd.DataFrame
    color: str


def labels_for(edges):
    return [f"{lo} o más" if i + 1 == len(edges) else f"{lo} a {edges[i + 1] - 1}"
            for i, lo in enumerate(edges)]


# Keep names such as "nan" as text
def read_csv(path):
    return pd.read_csv(str(path), keep_default_na=False, na_values=[""])


def read_inputs(characterization_dir, package_metrics_file):
    with open(str(characterization_dir / "run_metadata.json"), encoding="utf-8") as f:
        metadata = json.load(f)
    names = ["metrics_total", "conditions_total", "package_flags"]
    if len(metadata["strata"]) > 1:
        names += ["metrics_by_stratum", "conditions_by_stratum"]
    missing = [str(characterization_dir / f"{name}.csv") for name in names
               if not (characterization_dir / f"{name}.csv").exists()]
    if missing:
        raise SystemExit(f"Missing inputs: {missing}. Run jtmetrics/sample_characterization.py first.")
    tables = {name: read_csv(characterization_dir / f"{name}.csv") for name in names}
    packages = read_csv(package_metrics_file)
    return tables, metadata, packages[packages["n_files"].notna()]


def fmt(value, decimals=None):
    if value is None or pd.isna(value):
        return "—"
    if decimals is None:
        size = abs(value)
        decimals = 0 if size >= 100 or float(value).is_integer() else 1 if size >= 10 else 2
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def fmt_pct(value):
    return f"{fmt(value, 1)} %"


def plural(count, singular, plural_form):
    return singular if count == 1 else plural_form


# One column per stratum, or a single column when the sample has no strata
def report_columns(sample_name, tables, metadata, packages, labels):
    if len(metadata["strata"]) == 1:
        title = SAMPLE_TITLES[sample_name]
        return [Column(title, title, f"{title} ({metadata['packages']} paquetes)",
                       tables["metrics_total"].set_index("metric"),
                       tables["conditions_total"].set_index("condition")["pct"], packages, SINGLE_COLOR)]
    metrics, conditions = tables["metrics_by_stratum"], tables["conditions_by_stratum"]
    columns = []
    for stratum_info, color in zip(metadata["strata"], STRATUM_COLORS):
        stratum = stratum_info["tramo"]
        label = labels[stratum - 1]
        columns.append(Column(f"T{stratum} ({label})", f"T{stratum}\n{label}",
                              f"T{stratum} (Fan-In {label}, {stratum_info['sample']} paquetes)",
                              metrics[metrics["tramo"] == stratum].set_index("metric"),
                              conditions[conditions["tramo"] == stratum].set_index("condition")["pct"],
                              packages[packages["tramo"] == stratum], color))
    return columns


# Columns of the definitions table and figure, with the weighted total first when there are strata
def definition_columns(tables, columns):
    by_column = [(column.header, column.tick, column.conditions) for column in columns]
    if len(columns) == 1:
        return by_column
    totals = tables["conditions_total"].set_index("condition")["pct"]
    return [("Total (ponderado)", "Total\n(ponderado)", totals)] + by_column


# Kruskal-Wallis per metric across strata, Bonferroni-adjusted
def metric_tests(packages, metrics):
    rows = []
    for metric in metrics:
        groups = [values for values in (g[metric].dropna().to_numpy(float) for _, g in packages.groupby("tramo"))
                  if values.size]
        n = sum(values.size for values in groups)
        try:
            h, p = kruskal(*groups)
        except ValueError:
            h, p = 0.0, 1.0
        rows.append({"metric": metric, "n": n, "h": h, "p": p, "eps2": h / (n - 1) if n > 1 else np.nan})
    tests = pd.DataFrame(rows)
    tests["p_bonferroni"] = (tests["p"] * len(tests)).clip(upper=1)
    tests["similar"] = tests["p_bonferroni"] >= ALPHA
    return tests


# Chi-square per condition across strata, Bonferroni-adjusted
def condition_tests(flags, conditions):
    rows = []
    for condition in conditions:
        table = pd.crosstab(flags["tramo"], flags[condition])
        if min(table.shape) < 2:
            chi2, p, cramers_v = 0.0, 1.0, 0.0
        else:
            chi2, p, _, _ = chi2_contingency(table)
            cramers_v = float(np.sqrt(chi2 / (table.to_numpy().sum() * (min(table.shape) - 1))))
        rows.append({"condition": condition, "chi2": chi2, "p": p, "cramers_v": cramers_v})
    tests = pd.DataFrame(rows)
    tests["p_bonferroni"] = (tests["p"] * len(tests)).clip(upper=1)
    tests["similar"] = tests["p_bonferroni"] >= ALPHA
    return tests


def style_axes(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#e6e5e1", linewidth=0.8)
    ax.set_axisbelow(True)


# One boxplot per metric with the columns side by side
def plot_metric(columns, metric, path):
    groups = [column.packages[metric].dropna().to_numpy(float) for column in columns]
    fig, ax = plt.subplots(figsize=(max(5, 1.1 * len(columns) + 1.4), 4.8))
    boxes = ax.boxplot(groups, showfliers=False, patch_artist=True, widths=0.55,
                       medianprops={"color": "#0b0b0b", "linewidth": 1.6})
    for box, column in zip(boxes["boxes"], columns):
        box.set_facecolor(column.color)
        box.set_edgecolor(TEXT_COLOR)
    log_scale = max((values.max() for values in groups if values.size), default=0) > LOG_SCALE_ABOVE
    if log_scale:
        ax.set_yscale("symlog", linthresh=1)
    ax.set_xticks(range(1, len(groups) + 1))
    ax.set_xticklabels([f"{column.tick}\nn = {values.size}" for column, values in zip(columns, groups)], fontsize=9)
    ax.set_title(METRIC_LABELS[metric], loc="left", fontsize=13, pad=20)
    note = "Sin valores extremos" + ("; escala logarítmica" if log_scale else "")
    ax.text(0, 1.02, note, transform=ax.transAxes, fontsize=9, color=TEXT_COLOR, va="bottom")
    style_axes(ax)
    fig.tight_layout()
    fig.savefig(str(path), dpi=150)
    plt.close(fig)


# Share of packages meeting each definition
def plot_definitions(bars, condition_labels, path):
    positions = np.arange(len(bars))
    width = 0.38
    fig, ax = plt.subplots(figsize=(max(5, 1.1 * len(bars) + 1.3), 4.8))
    for offset, definition, color in zip((-width / 2, width / 2), DEFINITIONS, DEFINITION_COLORS):
        condition = definition["condition"]
        values = [pct.get(condition, np.nan) for _, _, pct in bars]
        rectangles = ax.bar(positions + offset, values, width, color=color,
                            label=f"{definition['name']}: {condition_labels[condition]}")
        ax.bar_label(rectangles, labels=[fmt(v, 1) for v in values], fontsize=8, padding=2)
    ax.set_xticks(positions)
    ax.set_xticklabels([tick for _, tick, _ in bars], fontsize=9)
    ax.set_ylabel("% de paquetes")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.15)
    ax.set_title("Paquetes que cumplen cada definición", loc="left", fontsize=13)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    style_axes(ax)
    fig.tight_layout()
    fig.savefig(str(path), dpi=150)
    plt.close(fig)


def column_headers(columns):
    return " | ".join(column.header for column in columns)


def header_lines(sample_name, started, metadata, n_columns, sources):
    title = SAMPLE_TITLES[sample_name]
    if n_columns > 1:
        sample = f"{fmt(metadata['packages'], 0)} paquetes en {n_columns} tramos de Fan-In ({STRATA_CONFIG})"
    else:
        sample = f"{fmt(metadata['packages'], 0)} paquetes con {title}"
    return [f"# Caracterización de la muestra JTMetrics: {title}", "", f"Generado: {started}", "",
            f"- Muestra: {sample}; población: {fmt(metadata['population'], 0)} paquetes",
            "- Datos: " + " y ".join(f"`{path.relative_to(BASE).as_posix()}`" for path in sources),
            f"- Métricas: {len(metadata['metrics'])} métricas de JTMetrics por paquete", ""]


def write_metrics_section(lines, number, tables, metrics, columns):
    by_stratum = len(columns) > 1
    lines += [f"## {number}. {'Métricas por tramo' if by_stratum else 'Métricas'}", "",
              ("Valores sin ponderar. " if by_stratum else "") + "Las cajas van de Q1 a Q3, la línea es la mediana "
              "y los bigotes llegan hasta el dato más lejano dentro de 1,5 veces el rango intercuartílico. Las "
              f"métricas con valores sobre {LOG_SCALE_ABOVE} se grafican en escala logarítmica.", ""]
    metric_groups = tables["metrics_total"].set_index("metric")["group"]
    for group in metric_groups.unique():
        lines += [f"### {group}", ""]
        for metric in [m for m in metrics if metric_groups[m] == group]:
            stats = [column.metrics.loc[metric] for column in columns]
            lines += [f"#### {METRIC_LABELS[metric]}", "",
                      f"| | {column_headers(columns)} |", "|---|" + "---|" * len(columns),
                      "| n | " + " | ".join(fmt(s["n"], 0) for s in stats) + " |",
                      "| Mediana (Q1 a Q3) | " + " | ".join(
                          f"{fmt(s['median'])} ({fmt(s['q1'])} a {fmt(s['q3'])})" for s in stats) + " |",
                      "| Promedio (DE) | " + " | ".join(f"{fmt(s['mean'])} ({fmt(s['sd'])})" for s in stats) + " |",
                      "| % en 0 | " + " | ".join(fmt_pct(s["pct_zero"]) for s in stats) + " |", "",
                      f"![{METRIC_LABELS[metric]}](figures/metrics/{metric}.png)", ""]


def profile_value(kind, key, column):
    return column.metrics.loc[key, "median"] if kind == "metric" else column.conditions[key]


def column_summary(column, thresholds):
    value = {key: profile_value(kind, key, column) for kind, key, _ in PROFILE_ROWS}
    files, functions = value["n_files"], value["n_functions"]
    return (f"**{column.description}.** El paquete típico tiene {fmt(files)} "
            f"{plural(files, 'archivo', 'archivos')} y {fmt(value['loc'])} líneas de código, con "
            f"{fmt(value['loc_file_mean'])} líneas por archivo. El {fmt_pct(value['has_functions'])} tiene "
            f"funciones; la mediana es de {fmt(functions)} {plural(functions, 'función', 'funciones')}, y sus "
            f"funciones miden {fmt(value['func_length_median'])} líneas. El {fmt_pct(value['uses_classes'])} usa "
            f"clases, el {fmt_pct(value['has_internal_imports'])} tiene importaciones internas y el "
            f"{fmt_pct(value['has_cycles'])} tiene ciclos de importación. El {fmt_pct(value['single_file'])} tiene un "
            f"solo archivo, el {fmt_pct(value['max_lines'])} tiene {thresholds['max_lines']} líneas o menos y el "
            f"{fmt_pct(value['max_functions'])} tiene {thresholds['max_functions']} "
            f"{plural(thresholds['max_functions'], 'función', 'funciones')} o menos.")


def profile_row_label(kind, key, label, condition_labels):
    return label if kind == "metric" else f"{condition_labels[key]} (%)"


def write_profile_section(lines, number, columns, thresholds, condition_labels):
    by_stratum = len(columns) > 1
    lines += [f"## {number}. {'Paquete típico de cada tramo' if by_stratum else 'Paquete típico'}", "",
              "Medianas y porcentajes de cada tramo, sin ponderar." if by_stratum
              else "Medianas y porcentajes de la muestra.", "",
              f"| | {column_headers(columns)} |", "|---|" + "---|" * len(columns)]
    for kind, key, label in PROFILE_ROWS:
        values = [profile_value(kind, key, column) for column in columns]
        cells = [fmt_pct(v) if kind == "condition" else fmt(v) for v in values]
        lines.append(f"| {profile_row_label(kind, key, label, condition_labels)} | " + " | ".join(cells) + " |")
    lines.append("")
    for column in columns:
        lines += [column_summary(column, thresholds), ""]


def write_sample_profile_section(lines, number, tables, metric_results, condition_results, condition_labels):
    totals = tables["metrics_total"].set_index("metric")
    conditions = tables["conditions_total"].set_index("condition")
    similar_metrics = metric_results[metric_results["similar"]].set_index("metric")
    similar_conditions = condition_results[condition_results["similar"]].set_index("condition")
    n_strata = tables["package_flags"]["tramo"].nunique()
    lines += [f"## {number}. Paquete típico de la muestra", "",
              "Solo se usan las métricas y condiciones que no cambian entre tramos. Una métrica no cambia si la "
              f"prueba de Kruskal-Wallis entre los {n_strata} tramos no es significativa (α = 0,05) después de la "
              f"corrección de Bonferroni por las {len(metric_results)} métricas. Para las condiciones se usa "
              f"chi-cuadrado, corregido por las {len(condition_results)} condiciones. Como referencia se muestra ε² "
              "(parte de la variación que explica el tramo, de 0 a 1) y la V de Cramér.", "",
              "Los valores están ponderados por el peso de cada tramo en la población (N_h / n_h), que es el "
              "estimador estándar en un muestreo estratificado (Cochran, 1977, cap. 5); las medianas y cuartiles "
              "se calculan con la distribución ponderada (Francisco y Fuller, 1991).", "",
              f"No cambian entre tramos {len(similar_metrics)} de {len(metric_results)} métricas y "
              f"{len(similar_conditions)} de {len(condition_results)} condiciones.", "",
              "### Descripción", "", "El paquete típico de la muestra:", ""]
    for kind, key, label in PROFILE_ROWS:
        if kind == "metric" and key in similar_metrics.index:
            row = totals.loc[key]
            lines.append(f"- {METRIC_LABELS[key]}: {fmt(row['median'])} (Q1 a Q3: {fmt(row['q1'])} a "
                         f"{fmt(row['q3'])})")
        elif kind == "condition" and key in similar_conditions.index:
            lines.append(f"- {condition_labels[key]}: {fmt_pct(conditions.loc[key, 'pct'])} de los paquetes")
    lines += ["", "### Métricas que no cambian entre tramos", "",
              "| Métrica | Mediana | Q1 a Q3 | Promedio (DE) | ε² |", "|---|---|---|---|---|"]
    for metric, test in similar_metrics.iterrows():
        row = totals.loc[metric]
        lines.append(f"| {METRIC_LABELS[metric]} | {fmt(row['median'])} | {fmt(row['q1'])} a {fmt(row['q3'])} | "
                     f"{fmt(row['mean'])} ({fmt(row['sd'])}) | {fmt(test['eps2'], 3)} |")
    lines += ["", "### Condiciones que no cambian entre tramos", "", "| Condición | % de paquetes | V de Cramér |",
              "|---|---|---|"]
    for condition, test in similar_conditions.iterrows():
        lines.append(f"| {conditions.loc[condition, 'label']} | {fmt_pct(conditions.loc[condition, 'pct'])} | "
                     f"{fmt(test['cramers_v'], 3)} |")
    lines.append("")


def write_definitions_section(lines, number, tables, bars, thresholds):
    totals = tables["conditions_total"].set_index("condition")
    lines += [f"## {number}. Paquetes triviales y micropaquetes", "",
              "| Definición | Fuente | Criterio original | Cómo se aplicó | Reportado en el paper |",
              "|---|---|---|---|---|"]
    for definition in DEFINITIONS:
        applied = f"{totals.loc[definition['condition'], 'label']}; {definition['not_measured']}"
        lines.append(f"| {definition['name']} | {definition['source']} | {definition['original']} | {applied} | "
                     f"{definition['reported']} |")
    lines += ["", "| Condición | " + " | ".join(header for header, _, _ in bars) + " |",
              "|---|" + "---|" * len(bars)]
    for definition in DEFINITIONS:
        condition = definition["condition"]
        lines.append(f"| {totals.loc[condition, 'label']} | "
                     + " | ".join(fmt_pct(pct.get(condition)) for _, _, pct in bars) + " |")
    lines += ["", f"Umbrales usados: {thresholds['max_lines']} líneas y {thresholds['max_functions']} función.", "",
              "![Definiciones](figures/definitions.png)", ""]


# Figures, tests and results.md of one sample
def report(sample_name, started, labels):
    characterization_dir = CHARACTERIZATION_DIRS[sample_name]
    package_metrics_file = SAMPLES[sample_name] / "package_metrics.csv"
    output_dir = OUTPUT_DIRS[sample_name]
    tables, metadata, packages = read_inputs(characterization_dir, package_metrics_file)
    metrics = metadata["metrics"]
    unknown = [m for m in metrics if m not in METRIC_LABELS]
    if unknown:
        raise SystemExit(f"Metrics without a label: {unknown}")
    columns = report_columns(sample_name, tables, metadata, packages, labels)
    bars = definition_columns(tables, columns)
    condition_labels = tables["conditions_total"].set_index("condition")["label"].to_dict()

    (output_dir / "figures" / "metrics").mkdir(parents=True, exist_ok=True)
    for metric in metrics:
        plot_metric(columns, metric, output_dir / "figures" / "metrics" / f"{metric}.png")
    plot_definitions(bars, condition_labels, output_dir / "figures" / "definitions.png")

    lines = header_lines(sample_name, started, metadata, len(columns), [characterization_dir, package_metrics_file])
    section = iter(range(1, 10))
    write_metrics_section(lines, next(section), tables, metrics, columns)
    write_profile_section(lines, next(section), columns, metadata["thresholds"], condition_labels)
    # Comparison between strata only when the sample has strata
    if len(columns) > 1:
        metric_results = metric_tests(packages, metrics)
        condition_results = condition_tests(tables["package_flags"], list(metadata["conditions"]))
        metric_results.to_csv(str(output_dir / "metric_tests.csv"), index=False, encoding="utf-8")
        condition_results.to_csv(str(output_dir / "condition_tests.csv"), index=False, encoding="utf-8")
        write_sample_profile_section(lines, next(section), tables, metric_results, condition_results,
                                     condition_labels)
    write_definitions_section(lines, next(section), tables, bars, metadata["thresholds"])
    lines += ["## Referencias", ""] + [f"- {reference}" for reference in REFERENCES]
    (output_dir / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_dir


def main():
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    for sample_name, characterization_dir in CHARACTERIZATION_DIRS.items():
        for path in (characterization_dir / "run_metadata.json", SAMPLES[sample_name] / "package_metrics.csv"):
            if not path.exists():
                raise SystemExit(f"{path} not found. Run jtmetrics/sample_metrics.py and "
                                 "jtmetrics/sample_characterization.py first.")
    labels = labels_for(load_edges())
    for sample_name in CHARACTERIZATION_DIRS:
        output_dir = report(sample_name, started, labels)
        print(f"Sample {sample_name}: report in {output_dir / 'results.md'}", flush=True)


if __name__ == "__main__":
    main()
