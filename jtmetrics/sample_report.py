import json
import time
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, kruskal
from sample_metrics import SAMPLE, STRATA_CONFIG, STRATA_META, labels_for

plt.switch_backend("Agg")

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
CHARACTERIZATION_DIR = BASE / "data" / "strata_jtmetrics_characterization"
OUTPUT_DIR = BASE / "data" / "strata_jtmetrics_report"
FIGURES_DIR = OUTPUT_DIR / "figures"
SECTION_1_DIR = FIGURES_DIR / "section_1"
PACKAGE_METRICS_FILE = SAMPLE / "package_metrics.csv"

ALPHA = 0.05
LOG_SCALE_ABOVE = 100
STRATUM_COLORS = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95"]
DEFINITION_COLORS = ["#2a78d6", "#eb6834"]
TEXT_COLOR = "#52514e"

METRIC_LABELS = {
    "n_files": "Cantidad de archivos",
    "loc": "Líneas de código totales",
    "loc_file_mean": "Líneas por archivo (media del paquete)",
    "loc_file_max": "Líneas del archivo más largo",
    "n_functions": "Cantidad de funciones",
    "n_classes": "Cantidad de clases",
    "n_methods": "Cantidad de métodos",
    "func_length_mean": "Largo de las funciones (media del paquete)",
    "func_length_median": "Largo de las funciones (mediana del paquete)",
    "func_length_max": "Largo de la función más larga",
    "params_mean": "Parámetros por función (media del paquete)",
    "params_max": "Parámetros de la función con más parámetros",
    "file_edges": "Importaciones internas totales",
    "edges_per_file": "Importaciones internas por archivo",
    "density": "Densidad de importaciones",
    "coupled_files_pct": "% de archivos conectados",
    "max_fan_in": "Importaciones recibidas por el archivo más importado",
    "max_fan_out": "Importaciones hechas por el archivo que más importa",
    "components": "Grupos de archivos desconectados",
    "largest_component_pct": "% de archivos en el grupo más grande",
    "cyclic_files_pct": "% de archivos en ciclos de importación",
    "instability_mean": "Inestabilidad media",
    "stable_pct": "% de archivos estables",
    "unstable_pct": "% de archivos inestables",
    "centrality_max": "Centralidad del archivo más central",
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
    ("metric", "centrality_max", "Centralidad del archivo más central (mediana)"),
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


def read_inputs():
    files = {name: CHARACTERIZATION_DIR / f"{name}.csv" for name in
             ("metrics_by_stratum", "metrics_total", "conditions_by_stratum", "conditions_total", "package_flags")}
    missing = [path for path in [*files.values(), CHARACTERIZATION_DIR / "run_metadata.json", PACKAGE_METRICS_FILE]
               if not path.exists()]
    if missing:
        names = [str(path) for path in missing]
        raise SystemExit(f"Missing inputs: {names}. Run jtmetrics/sample_characterization.py first.")
    tables = {name: pd.read_csv(str(path)) for name, path in files.items()}
    with open(str(CHARACTERIZATION_DIR / "run_metadata.json"), encoding="utf-8") as f:
        metadata = json.load(f)
    packages = pd.read_csv(str(PACKAGE_METRICS_FILE))
    packages = packages[packages["n_files"].notna()]
    return tables, metadata, packages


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


# One boxplot per metric with the strata side by side
def plot_metric(packages, metric, strata, labels, path):
    groups = [packages.loc[packages["tramo"] == stratum, metric].dropna().to_numpy(float) for stratum in strata]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    boxes = ax.boxplot(groups, showfliers=False, patch_artist=True, widths=0.55,
                       medianprops={"color": "#0b0b0b", "linewidth": 1.6})
    for box, color in zip(boxes["boxes"], STRATUM_COLORS):
        box.set_facecolor(color)
        box.set_edgecolor(TEXT_COLOR)
    log_scale = packages[metric].max() > LOG_SCALE_ABOVE
    if log_scale:
        ax.set_yscale("symlog", linthresh=1)
    ax.set_xticks(range(1, len(groups) + 1))
    ax.set_xticklabels([f"T{stratum}\n{label}\nn = {values.size}"
                        for stratum, label, values in zip(strata, labels, groups)], fontsize=9)
    ax.set_title(METRIC_LABELS[metric], loc="left", fontsize=13, pad=20)
    note = "Sin valores extremos" + ("; escala logarítmica" if log_scale else "")
    ax.text(0, 1.02, note, transform=ax.transAxes, fontsize=9, color=TEXT_COLOR, va="bottom")
    style_axes(ax)
    fig.tight_layout()
    fig.savefig(str(path), dpi=150)
    plt.close(fig)


# Share of packages meeting each definition, total and per stratum
def plot_definitions(conditions_by_stratum, conditions_total, strata, labels, path):
    groups = ["Total\n(ponderado)"] + [f"T{stratum}\n{label}" for stratum, label in zip(strata, labels)]
    positions = np.arange(len(groups))
    width = 0.38
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for offset, definition, color in zip((-width / 2, width / 2), DEFINITIONS, DEFINITION_COLORS):
        condition = definition["condition"]
        total = conditions_total.loc[conditions_total["condition"] == condition, "pct"].iloc[0]
        by_stratum = conditions_by_stratum[conditions_by_stratum["condition"] == condition].set_index("tramo")["pct"]
        values = [total] + [by_stratum.get(stratum, np.nan) for stratum in strata]
        label = conditions_total.loc[conditions_total["condition"] == condition, "label"].iloc[0]
        bars = ax.bar(positions + offset, values, width, color=color, label=f"{definition['name']}: {label}")
        ax.bar_label(bars, labels=[fmt(v, 1) for v in values], fontsize=8, padding=2)
    ax.set_xticks(positions)
    ax.set_xticklabels(groups, fontsize=9)
    ax.set_ylabel("% de paquetes")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.15)
    ax.set_title("Paquetes que cumplen cada definición", loc="left", fontsize=13)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    style_axes(ax)
    fig.tight_layout()
    fig.savefig(str(path), dpi=150)
    plt.close(fig)


def stratum_headers(strata, labels):
    return " | ".join(f"T{stratum} ({label})" for stratum, label in zip(strata, labels))


def write_section_1(lines, tables, metrics, strata, labels):
    by_stratum = tables["metrics_by_stratum"].set_index(["metric", "tramo"])
    lines += ["## 1. Métricas por tramo", "",
              "Valores sin ponderar. Las cajas van de Q1 a Q3, la línea es la mediana y los bigotes llegan hasta el "
              "dato más lejano dentro de 1,5 veces el rango intercuartílico. Las métricas con valores sobre "
              f"{LOG_SCALE_ABOVE} se grafican en escala logarítmica.", ""]
    metric_groups = tables["metrics_by_stratum"].drop_duplicates("metric").set_index("metric")["group"]
    for group in metric_groups.unique():
        lines += [f"### {group}", ""]
        for metric in [m for m in metrics if metric_groups[m] == group]:
            stats = [by_stratum.loc[(metric, stratum)] for stratum in strata]
            lines += [f"#### {METRIC_LABELS[metric]}", "",
                      f"| | {stratum_headers(strata, labels)} |", "|---|" + "---|" * len(strata),
                      "| n | " + " | ".join(fmt(s["n"], 0) for s in stats) + " |",
                      "| Mediana (Q1 a Q3) | " + " | ".join(
                          f"{fmt(s['median'])} ({fmt(s['q1'])} a {fmt(s['q3'])})" for s in stats) + " |",
                      "| Promedio (DE) | " + " | ".join(f"{fmt(s['mean'])} ({fmt(s['sd'])})" for s in stats) + " |",
                      "| % en 0 | " + " | ".join(fmt_pct(s["pct_zero"]) for s in stats) + " |", "",
                      f"![{METRIC_LABELS[metric]}](figures/section_1/{metric}.png)", ""]


def profile_value(kind, key, stratum, tables):
    if kind == "metric":
        table = tables["metrics_by_stratum"]
        return table.loc[(table["metric"] == key) & (table["tramo"] == stratum), "median"].iloc[0]
    table = tables["conditions_by_stratum"]
    return table.loc[(table["condition"] == key) & (table["tramo"] == stratum), "pct"].iloc[0]


def stratum_summary(stratum, label, n, tables, thresholds):
    value = {key: profile_value(kind, key, stratum, tables) for kind, key, _ in PROFILE_ROWS}
    files, functions = value["n_files"], value["n_functions"]
    return (f"**T{stratum} (Fan-In {label}, {n} paquetes).** El paquete típico tiene {fmt(files)} "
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


def write_section_2(lines, tables, strata, labels, sample_sizes, thresholds, condition_labels):
    lines += ["## 2. Paquete típico de cada tramo", "",
              "Medianas y porcentajes de cada tramo, sin ponderar.", "",
              f"| | {stratum_headers(strata, labels)} |", "|---|" + "---|" * len(strata)]
    for kind, key, label in PROFILE_ROWS:
        values = [profile_value(kind, key, stratum, tables) for stratum in strata]
        cells = [fmt_pct(v) if kind == "condition" else fmt(v) for v in values]
        lines.append(f"| {profile_row_label(kind, key, label, condition_labels)} | " + " | ".join(cells) + " |")
    lines.append("")
    for stratum, label in zip(strata, labels):
        lines += [stratum_summary(stratum, label, sample_sizes[stratum], tables, thresholds), ""]


def write_section_3(lines, tables, metric_results, condition_results, condition_labels):
    totals = tables["metrics_total"].set_index("metric")
    conditions = tables["conditions_total"].set_index("condition")
    similar_metrics = metric_results[metric_results["similar"]].set_index("metric")
    similar_conditions = condition_results[condition_results["similar"]].set_index("condition")
    lines += ["## 3. Paquete típico de la muestra", "",
              "Solo se usan las métricas y condiciones que no cambian entre tramos. Una métrica no cambia si la "
              "prueba de Kruskal-Wallis entre los 6 tramos no es significativa (α = 0,05) después de la corrección "
              f"de Bonferroni por las {len(metric_results)} métricas. Para las condiciones se usa chi-cuadrado, "
              f"corregido por las {len(condition_results)} condiciones. Como referencia se muestra ε² (parte de la "
              "variación que explica el tramo, de 0 a 1) y la V de Cramér.", "",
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


def write_section_4(lines, tables, strata, labels, thresholds):
    by_stratum = tables["conditions_by_stratum"]
    totals = tables["conditions_total"].set_index("condition")
    lines += ["## 4. Paquetes triviales y micropaquetes", "",
              "| Definición | Fuente | Criterio original | Cómo se aplicó | Reportado en el paper |",
              "|---|---|---|---|---|"]
    for definition in DEFINITIONS:
        applied = f"{totals.loc[definition['condition'], 'label']}; {definition['not_measured']}"
        lines.append(f"| {definition['name']} | {definition['source']} | {definition['original']} | {applied} | "
                     f"{definition['reported']} |")
    lines += ["", f"| Condición | Total (ponderado) | {stratum_headers(strata, labels)} |",
              "|---|---|" + "---|" * len(strata)]
    for definition in DEFINITIONS:
        condition = definition["condition"]
        pct = by_stratum[by_stratum["condition"] == condition].set_index("tramo")["pct"]
        lines.append(f"| {totals.loc[condition, 'label']} | {fmt_pct(totals.loc[condition, 'pct'])} | "
                     + " | ".join(fmt_pct(pct.get(stratum)) for stratum in strata) + " |")
    lines += ["", f"Umbrales usados: {thresholds['max_lines']} líneas y {thresholds['max_functions']} función.", "",
              "![Definiciones](figures/section_4.png)", ""]


def write_report(path, started, tables, metadata, metric_results, condition_results, strata, labels):
    sample_sizes = {s["tramo"]: s["sample"] for s in metadata["strata"]}
    thresholds = metadata["thresholds"]
    condition_labels = tables["conditions_total"].set_index("condition")["label"].to_dict()
    lines = ["# Caracterización de la muestra JTMetrics", "", f"Generado: {started}", "",
             f"- Muestra: {fmt(metadata['packages'], 0)} paquetes en {len(strata)} tramos de Fan-In "
             f"({STRATA_CONFIG}); población: {fmt(metadata['population'], 0)} paquetes",
             f"- Datos: `{CHARACTERIZATION_DIR.relative_to(BASE).as_posix()}` y "
             f"`{PACKAGE_METRICS_FILE.relative_to(BASE).as_posix()}`",
             f"- Métricas: {len(metadata['metrics'])} métricas de JTMetrics por paquete", ""]
    write_section_1(lines, tables, metadata["metrics"], strata, labels)
    write_section_2(lines, tables, strata, labels, sample_sizes, thresholds, condition_labels)
    write_section_3(lines, tables, metric_results, condition_results, condition_labels)
    write_section_4(lines, tables, strata, labels, thresholds)
    lines += ["## Referencias", ""] + [f"- {reference}" for reference in REFERENCES]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    tables, metadata, packages = read_inputs()
    with open(str(STRATA_META), encoding="utf-8") as f:
        labels = labels_for(json.load(f)["edges"][STRATA_CONFIG])
    strata = [s["tramo"] for s in metadata["strata"]]
    metrics = metadata["metrics"]
    unknown = [m for m in metrics if m not in METRIC_LABELS]
    if unknown:
        raise SystemExit(f"Metrics without a label: {unknown}")

    SECTION_1_DIR.mkdir(parents=True, exist_ok=True)
    metric_results = metric_tests(packages, metrics)
    condition_results = condition_tests(tables["package_flags"], list(metadata["conditions"]))
    metric_results.to_csv(str(OUTPUT_DIR / "metric_tests.csv"), index=False, encoding="utf-8")
    condition_results.to_csv(str(OUTPUT_DIR / "condition_tests.csv"), index=False, encoding="utf-8")

    for metric in metrics:
        plot_metric(packages, metric, strata, labels, SECTION_1_DIR / f"{metric}.png")
    plot_definitions(tables["conditions_by_stratum"], tables["conditions_total"], strata, labels,
                     FIGURES_DIR / "section_4.png")
    write_report(OUTPUT_DIR / "results.md", started, tables, metadata, metric_results, condition_results,
                 strata, labels)
    print(f"Done. Report in {OUTPUT_DIR / 'results.md'}")


if __name__ == "__main__":
    main()
