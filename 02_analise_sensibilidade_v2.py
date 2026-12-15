"""
02_analise_sensibilidade.py
Projeto: TCC - Estratégias DevOps em Sistemas de Saneamento
Autor: Rodrigo Crisostomo Pereira
Descrição: Análise de sensibilidade estocástica sob cenários de estresse de carga
           operacional (Fase 3) e curvas completas de elasticidade do Fator de
           Irradiação (theta de 0,15 a 0,85) para todas as fases do roadmap.
"""

import numpy as np
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 140)

# -----------------------------------------------------------------
# CONSTANTES ESTRUTURAIS ÚNICAS (idênticas ao Script 01)
# -----------------------------------------------------------------
IN013_BASE_SINISA = 31.3
CFR_BASE_REF = 55.0
THETA_PADRAO = 0.55
T_FISICO_HORAS = 0.8
K_ESCALA_HORAS = 240.0


def pert_random(a: float, m: float, b: float, size: int = 5000) -> np.ndarray:
    """Gera amostras aleatórias segundo a distribuição Beta-PERT."""
    mu = (a + 4 * m + b) / 6.0
    sigma = (b - a) / 6.0
    alpha = ((mu - a) / (b - a)) * (((mu - a) * (b - mu) / (sigma ** 2)) - 1)
    beta_param = alpha * (b - mu) / (mu - a)
    return a + np.random.beta(alpha, beta_param, size) * (b - a)


def calcular_in013(cfr_arr: np.ndarray, theta: float = THETA_PADRAO, n_iter: int = 5000) -> np.ndarray:
    """Função estrutural normalizada para Perdas de Faturamento (IN013)."""
    parcela_estrutural = IN013_BASE_SINISA * (1.0 - theta)
    parcela_ti = IN013_BASE_SINISA * theta * (cfr_arr / CFR_BASE_REF)
    ruido = np.random.normal(0.0, 0.5, n_iter)
    return parcela_estrutural + parcela_ti + ruido


def calcular_qd003(mttr_arr: np.ndarray, inc_arr: np.ndarray) -> np.ndarray:
    """Função estrutural única para Duração Média das Paralisações (QD003)."""
    return T_FISICO_HORAS + (mttr_arr * inc_arr) / K_ESCALA_HORAS


def executar_analise_sensibilidade():
    np.random.seed(42)
    n_iter = 5000

    print("=" * 80)
    print("EXECUTANDO ANÁLISE DE SENSIBILIDADE ESTOCÁSTICA (N = 5.000)")
    print("=" * 80)

    # -------------------------------------------------------------
    # PARTE 1: SENSIBILIDADE DE CARGA OPERACIONAL (FASE 3)
    # -------------------------------------------------------------
    mttr_cons = pert_random(a=4.0, m=8.0, b=15.0, size=n_iter)
    cfr_cons = pert_random(a=8.0, m=15.0, b=22.0, size=n_iter)
    inc_cons = np.random.poisson(lam=2.0, size=n_iter)
    in013_cons = calcular_in013(cfr_cons, THETA_PADRAO, n_iter)
    qd003_cons = calcular_qd003(mttr_cons, inc_cons)

    mttr_mod = pert_random(a=2.0, m=4.0, b=6.0, size=n_iter)
    cfr_mod = pert_random(a=5.0, m=10.0, b=15.0, size=n_iter)
    inc_mod = np.random.poisson(lam=1.0, size=n_iter)
    in013_mod = calcular_in013(cfr_mod, THETA_PADRAO, n_iter)
    qd003_mod = calcular_qd003(mttr_mod, inc_mod)

    mttr_otim = pert_random(a=1.0, m=2.0, b=3.0, size=n_iter)
    cfr_otim = pert_random(a=2.0, m=5.0, b=8.0, size=n_iter)
    inc_otim = np.random.poisson(lam=0.5, size=n_iter)
    in013_otim = calcular_in013(cfr_otim, THETA_PADRAO, n_iter)
    qd003_otim = calcular_qd003(mttr_otim, inc_otim)

    tabela_sensibilidade_carga = pd.DataFrame({
        "MTTR (Horas)": [np.mean(mttr_cons), np.mean(mttr_mod), np.mean(mttr_otim)],
        "CFR (%)": [np.mean(cfr_cons), np.mean(cfr_mod), np.mean(cfr_otim)],
        "Perdas IN013 (%)": [np.mean(in013_cons), np.mean(in013_mod), np.mean(in013_otim)],
        "Duração QD003 (Horas)": [np.mean(qd003_cons), np.mean(qd003_mod), np.mean(qd003_otim)]
    }, index=["Cenário Conservador (+50%)", "Cenário Moderado (Fase 3)", "Cenário Otimista (-20%)"])

    print("\nTABELA 1 - ANÁLISE DE SENSIBILIDADE DE CARGA (Fase 3):")
    print(tabela_sensibilidade_carga.round(1))

    # -------------------------------------------------------------
    # PARTE 2: CURVAS DE SENSIBILIDADE DO FATOR DE IRRADIAÇÃO (0.15 a 0.85)
    # -------------------------------------------------------------
    np.random.seed(42)
    cfr_fases = {
        "Baseline": pert_random(45.0, 55.0, 65.0, n_iter),
        "Fase 1 (Observabilidade)": pert_random(40.0, 50.0, 60.0, n_iter),
        "Fase 2 (Automação)": pert_random(10.0, 18.0, 26.0, n_iter),
        "Fase 3 (CI/CD)": pert_random(5.0, 10.0, 15.0, n_iter),
    }

    thetas = [0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85]
    linhas_theta = []
    for th in thetas:
        linha = {
            "Fator de Irradiação (θ)": th,
            "Piso Não-TI (%)": round(IN013_BASE_SINISA * (1.0 - th), 1)
        }
        for fase, arr_cfr in cfr_fases.items():
            linha[fase] = round(float(np.mean(calcular_in013(arr_cfr, th, n_iter))), 1)
        linha["Redução Base->F3 (p.p.)"] = round(linha["Baseline"] - linha["Fase 3 (CI/CD)"], 1)
        linhas_theta.append(linha)

    tabela_sensibilidade_irradiacao = pd.DataFrame(linhas_theta).set_index("Fator de Irradiação (θ)")

    print("\nTABELA 2 - CURVAS DE SENSIBILIDADE DO FATOR DE IRRADIAÇÃO (Todas as Fases):")
    print(tabela_sensibilidade_irradiacao)

    return tabela_sensibilidade_carga, tabela_sensibilidade_irradiacao


if __name__ == "__main__":
    executar_analise_sensibilidade()