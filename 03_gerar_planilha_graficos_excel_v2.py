"""
03_gerar_planilha_graficos_excel.py
Projeto: TCC - Estratégias DevOps em Sistemas de Saneamento
Autor: Rodrigo Crisostomo Pereira
Descrição: Executa as simulações estocásticas e gera a planilha
           TCC_Graficos_Resultados.xlsx com 3 abas formatadas e gráficos
           editáveis (Métricas DORA, Negócio, Estresse de Carga e Curvas
           de Sensibilidade do Fator de Irradiação).
"""

import numpy as np
import pandas as pd

# -----------------------------------------------------------------
# CONSTANTES ESTRUTURAIS ÚNICAS (idênticas aos Scripts 01 e 02)
# -----------------------------------------------------------------
IN013_BASE_SINISA = 31.3
CFR_BASE_REF = 55.0
THETA_PADRAO = 0.55
T_FISICO_HORAS = 0.8
K_ESCALA_HORAS = 240.0


def pert_random(a: float, m: float, b: float, size: int = 5000) -> np.ndarray:
    mu = (a + 4 * m + b) / 6.0
    sigma = (b - a) / 6.0
    alpha = ((mu - a) / (b - a)) * (((mu - a) * (b - mu) / (sigma ** 2)) - 1)
    beta_param = alpha * (b - mu) / (mu - a)
    return a + np.random.beta(alpha, beta_param, size) * (b - a)


def calcular_in013(cfr_arr: np.ndarray, theta: float = THETA_PADRAO, n_iter: int = 5000) -> np.ndarray:
    parcela_estrutural = IN013_BASE_SINISA * (1.0 - theta)
    parcela_ti = IN013_BASE_SINISA * theta * (cfr_arr / CFR_BASE_REF)
    return parcela_estrutural + parcela_ti + np.random.normal(0.0, 0.5, n_iter)


def calcular_qd003(mttr_arr: np.ndarray, inc_arr: np.ndarray) -> np.ndarray:
    return T_FISICO_HORAS + (mttr_arr * inc_arr) / K_ESCALA_HORAS


def calcular_tabelas_dinamicas():
    """Roda a simulação com seed fixa (42) garantindo 100% de sincronia com os Scripts 01 e 02."""
    n_iter = 5000

    # --- 1. Roadmap (mesma sequência de sorteios do Script 01) ---
    np.random.seed(42)
    fases_cfg = [
        ("Baseline (Legado)",        (168.0, 336.0, 504.0), (45.0, 55.0, 65.0), (90.0, 120.0, 150.0), 5.0),
        ("Fase 1 (Observabilidade)", (24.0, 48.0, 72.0),    (40.0, 50.0, 60.0), (70.0, 90.0, 110.0),  4.0),
        ("Fase 2 (Automação)",       (12.0, 24.0, 36.0),    (10.0, 18.0, 26.0), (30.0, 45.0, 60.0),   2.0),
        ("Fase 3 (CI/CD)",           (2.0, 4.0, 6.0),       (5.0, 10.0, 15.0),  (3.0, 7.0, 11.0),     1.0),
    ]
    linhas_roadmap = []
    for nome, p_mttr, p_cfr, p_ltc, lam in fases_cfg:
        mttr = pert_random(*p_mttr, n_iter)
        cfr = pert_random(*p_cfr, n_iter)
        _ = pert_random(*p_ltc, n_iter)  # mantém exatamente a mesma sequência aleatória do Script 01
        inc = np.random.poisson(lam=lam, size=n_iter)
        in013 = calcular_in013(cfr, THETA_PADRAO, n_iter)
        qd003 = calcular_qd003(mttr, inc)
        linhas_roadmap.append({
            "Fase de Maturidade": nome,
            "MTTR (Horas)": round(float(np.mean(mttr)), 1),
            "CFR": round(float(np.mean(cfr)), 1) / 100.0,
            "QD003 (Horas)": round(float(np.mean(qd003)), 1),
            "IN013": round(float(np.mean(in013)), 1) / 100.0,
        })
    df_roadmap = pd.DataFrame(linhas_roadmap)

    # --- 2. Sensibilidade de Carga (mesma sequência do Script 02 - Parte 1) ---
    np.random.seed(42)
    carga_cfg = [
        ("Cenário Conservador (+50%)", (4.0, 8.0, 15.0), (8.0, 15.0, 22.0), 2.0),
        ("Cenário Moderado (Fase 3)",  (2.0, 4.0, 6.0),  (5.0, 10.0, 15.0), 1.0),
        ("Cenário Otimista (-20%)",    (1.0, 2.0, 3.0),  (2.0, 5.0, 8.0),   0.5),
    ]
    linhas_carga = []
    for nome, p_mttr, p_cfr, lam in carga_cfg:
        mttr = pert_random(*p_mttr, n_iter)
        cfr = pert_random(*p_cfr, n_iter)
        inc = np.random.poisson(lam=lam, size=n_iter)
        in013 = calcular_in013(cfr, THETA_PADRAO, n_iter)
        qd003 = calcular_qd003(mttr, inc)
        linhas_carga.append({
            "Cenário de Carga": nome,
            "MTTR (Horas)": round(float(np.mean(mttr)), 1),
            "CFR": round(float(np.mean(cfr)), 1) / 100.0,
            "IN013": round(float(np.mean(in013)), 1) / 100.0,
            "QD003 (Horas)": round(float(np.mean(qd003)), 1),
        })
    df_carga = pd.DataFrame(linhas_carga)

    # --- 3. Curvas de Irradiação (mesma sequência do Script 02 - Parte 2) ---
    np.random.seed(42)
    cfr_fases = {
        "Baseline": pert_random(45.0, 55.0, 65.0, n_iter),
        "Fase 1 (Observabilidade)": pert_random(40.0, 50.0, 60.0, n_iter),
        "Fase 2 (Automação)": pert_random(10.0, 18.0, 26.0, n_iter),
        "Fase 3 (CI/CD)": pert_random(5.0, 10.0, 15.0, n_iter),
    }
    thetas = [0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85]
    linhas_sens = []
    for th in thetas:
        linha = {
            "Fator de Irradiação (θ)": th,
            "Piso Não-TI": round(IN013_BASE_SINISA * (1.0 - th), 1) / 100.0,
        }
        for fase, arr_cfr in cfr_fases.items():
            linha[fase] = round(float(np.mean(calcular_in013(arr_cfr, th, n_iter))), 1) / 100.0
        linha["Ganho Base->F3 (p.p.)"] = round((linha["Baseline"] - linha["Fase 3 (CI/CD)"]) * 100.0, 1)
        linhas_sens.append(linha)
    df_sens = pd.DataFrame(linhas_sens)

    return df_roadmap, df_carga, df_sens


def gerar_dashboard_excel(nome_arquivo: str = "TCC_Graficos_Resultados.xlsx"):
    df, df_carga, df_sens = calcular_tabelas_dinamicas()

    with pd.ExcelWriter(nome_arquivo, engine="xlsxwriter") as writer:
        workbook = writer.book

        # Formatação das Células
        header_fmt = workbook.add_format({
            "bold": True, "font_color": "white", "bg_color": "#2B547E",
            "border": 1, "align": "center", "valign": "vcenter"
        })
        cell_fmt = workbook.add_format({"border": 1, "align": "center", "valign": "vcenter"})
        dec_fmt = workbook.add_format({"border": 1, "align": "center", "valign": "vcenter", "num_format": "0.0"})
        theta_fmt = workbook.add_format({"border": 1, "align": "center", "valign": "vcenter", "num_format": "0.00"})
        pct_fmt = workbook.add_format({"border": 1, "align": "center", "valign": "vcenter", "num_format": "0.0%"})

        # =========================================================
        # ABA 1: DASHBOARD DE RESULTADOS (TABELA 4 + FIGURAS 1 E 2)
        # =========================================================
        df.to_excel(writer, sheet_name="Dashboard_Resultados", index=False, startrow=1, startcol=1)
        ws1 = writer.sheets["Dashboard_Resultados"]
        ws1.hide_gridlines(2)
        ws1.set_column("B:B", 28, cell_fmt)
        ws1.set_column("C:C", 18, dec_fmt)
        ws1.set_column("D:D", 18, pct_fmt)
        ws1.set_column("E:E", 18, dec_fmt)
        ws1.set_column("F:F", 18, pct_fmt)
        for col_num, value in enumerate(df.columns.values):
            ws1.write(1, col_num + 1, value, header_fmt)

        # Gráfico 1: MTTR vs CFR
        chart_dora = workbook.add_chart({"type": "column"})
        chart_dora.add_series({
            "name": ["Dashboard_Resultados", 1, 2],
            "categories": ["Dashboard_Resultados", 2, 1, 5, 1],
            "values": ["Dashboard_Resultados", 2, 2, 5, 2],
            "fill": {"color": "#4A90E2"},
            "data_labels": {"value": True, "num_format": "0.0"},
        })
        line_cfr = workbook.add_chart({"type": "line"})
        line_cfr.add_series({
            "name": ["Dashboard_Resultados", 1, 3],
            "categories": ["Dashboard_Resultados", 2, 1, 5, 1],
            "values": ["Dashboard_Resultados", 2, 3, 5, 3],
            "y2_axis": True,
            "line": {"color": "#E67E22", "width": 2.5},
            "marker": {"type": "circle", "size": 7, "fill": {"color": "#E67E22"}},
            "data_labels": {"value": True, "num_format": "0.0%"},
        })
        chart_dora.combine(line_cfr)
        chart_dora.set_title({"name": "Métricas Técnicas (DORA): MTTR vs CFR"})
        chart_dora.set_x_axis({"name": "Fases do Roadmap DevOps"})
        chart_dora.set_y_axis({"name": "MTTR (Horas)"})
        chart_dora.set_y2_axis({"name": "Taxa de Falhas - CFR (%)"})
        chart_dora.set_size({"width": 720, "height": 380})
        ws1.insert_chart("H2", chart_dora)

        # Gráfico 2: QD003 vs IN013
        chart_neg = workbook.add_chart({"type": "column"})
        chart_neg.add_series({
            "name": ["Dashboard_Resultados", 1, 4],
            "categories": ["Dashboard_Resultados", 2, 1, 5, 1],
            "values": ["Dashboard_Resultados", 2, 4, 5, 4],
            "fill": {"color": "#27AE60"},
            "data_labels": {"value": True, "num_format": "0.0"},
        })
        line_in013 = workbook.add_chart({"type": "line"})
        line_in013.add_series({
            "name": ["Dashboard_Resultados", 1, 5],
            "categories": ["Dashboard_Resultados", 2, 1, 5, 1],
            "values": ["Dashboard_Resultados", 2, 5, 5, 5],
            "y2_axis": True,
            "line": {"color": "#C0392B", "width": 2.5},
            "marker": {"type": "circle", "size": 7, "fill": {"color": "#C0392B"}},
            "data_labels": {"value": True, "num_format": "0.0%"},
        })
        chart_neg.combine(line_in013)
        chart_neg.set_title({"name": "Métricas de Negócio: Paralisações (QD003) vs Perdas (IN013)"})
        chart_neg.set_x_axis({"name": "Fases do Roadmap DevOps"})
        chart_neg.set_y_axis({"name": "Paralisações - QD003 (Horas)"})
        chart_neg.set_y2_axis({"name": "Perda de Faturamento - IN013 (%)"})
        chart_neg.set_size({"width": 720, "height": 380})
        ws1.insert_chart("H22", chart_neg)

        # =========================================================
        # ABA 2: SENSIBILIDADE DE CARGA (TABELA 5)
        # =========================================================
        df_carga.to_excel(writer, sheet_name="Sensibilidade_Carga", index=False, startrow=1, startcol=1)
        ws2 = writer.sheets["Sensibilidade_Carga"]
        ws2.hide_gridlines(2)
        ws2.set_column("B:B", 30, cell_fmt)
        ws2.set_column("C:C", 18, dec_fmt)
        ws2.set_column("D:E", 18, pct_fmt)
        ws2.set_column("F:F", 18, dec_fmt)
        for col_num, value in enumerate(df_carga.columns.values):
            ws2.write(1, col_num + 1, value, header_fmt)

        chart_carga = workbook.add_chart({"type": "column"})
        chart_carga.add_series({
            "name": ["Sensibilidade_Carga", 1, 4],
            "categories": ["Sensibilidade_Carga", 2, 1, 4, 1],
            "values": ["Sensibilidade_Carga", 2, 4, 4, 4],
            "fill": {"color": "#2B547E"},
            "data_labels": {"value": True, "num_format": "0.0%"},
        })
        chart_carga.set_title({"name": "Análise de Sensibilidade de Carga (Fase 3) — Perdas IN013"})
        chart_carga.set_x_axis({"name": "Cenário Operacional"})
        chart_carga.set_y_axis({"name": "Perdas de Faturamento IN013 (%)", "num_format": "0%"})
        chart_carga.set_legend({"none": True})
        chart_carga.set_size({"width": 680, "height": 360})
        ws2.insert_chart("H2", chart_carga)

        # =========================================================
        # ABA 3: CURVAS DE SENSIBILIDADE DO FATOR DE IRRADIAÇÃO (TABELA 6 + FIGURA 3)
        # =========================================================
        df_sens.to_excel(writer, sheet_name="Sensibilidade_Irradiacao", index=False, startrow=1, startcol=1)
        ws3 = writer.sheets["Sensibilidade_Irradiacao"]
        ws3.hide_gridlines(2)
        ws3.set_column("B:B", 24, theta_fmt)
        ws3.set_column("C:G", 22, pct_fmt)
        ws3.set_column("H:H", 24, dec_fmt)
        for col_num, value in enumerate(df_sens.columns.values):
            ws3.write(1, col_num + 1, value, header_fmt)

        chart_sens = workbook.add_chart({"type": "line"})
        cores = ["#7F8C8D", "#E67E22", "#2980B9", "#27AE60"]
        for idx, cor in enumerate(cores):
            col_excel = 3 + idx  # Colunas D, E, F, G (Baseline, Fase 1, Fase 2, Fase 3)
            chart_sens.add_series({
                "name": ["Sensibilidade_Irradiacao", 1, col_excel],
                "categories": ["Sensibilidade_Irradiacao", 2, 1, 9, 1],
                "values": ["Sensibilidade_Irradiacao", 2, col_excel, 9, col_excel],
                "line": {"color": cor, "width": 2.5},
                "marker": {"type": "circle", "size": 6, "fill": {"color": cor}},
            })
        chart_sens.set_title({"name": "Curvas de Sensibilidade: Perdas IN013 em Função do Fator de Irradiação (θ)"})
        chart_sens.set_x_axis({"name": "Fator de Irradiação (θ) — Parcela do IN013 Sensível à TI"})
        chart_sens.set_y_axis({"name": "Perdas de Faturamento IN013 (%)", "num_format": "0%"})
        chart_sens.set_size({"width": 760, "height": 420})
        ws3.insert_chart("B13", chart_sens)

    print(f"Planilha '{nome_arquivo}' gerada com sucesso!")


if __name__ == "__main__":
    gerar_dashboard_excel()