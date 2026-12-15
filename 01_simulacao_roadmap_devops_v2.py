"""
01_simulacao_roadmap_devops.py
Projeto: TCC - Estratégias DevOps em Sistemas de Saneamento
Autor: Rodrigo Crisostomo Pereira
Descrição: Simulação estocástica de Monte Carlo (5.000 iterações) para
           avaliação de maturidade DevOps e reflexo nos indicadores de saneamento,
           utilizando equações estruturais com constantes únicas em todas as fases.
"""

import numpy as np
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 120)

# -----------------------------------------------------------------
# CONSTANTES ESTRUTURAIS ÚNICAS (inalteradas em todas as fases)
# -----------------------------------------------------------------
IN013_BASE_SINISA = 31.3   # Mediana real SINISA 2024 (estrato 100k-600k hab.)
CFR_BASE_REF = 55.0        # Moda Low Performer (DORA 2024)
THETA_PADRAO = 0.55        # Fator de Irradiação base (parcela sensível à TI)
T_FISICO_HORAS = 0.8       # Piso físico/hidráulico irredutível pela TI (h)
K_ESCALA_HORAS = 240.0     # Base de escala mensal: 1 turno operacional (8h x 30 dias)


def pert_random(a: float, m: float, b: float, size: int = 5000) -> np.ndarray:
    """Gera amostras aleatórias segundo a distribuição Beta-PERT."""
    mu = (a + 4 * m + b) / 6.0
    sigma = (b - a) / 6.0
    alpha = ((mu - a) / (b - a)) * (((mu - a) * (b - mu) / (sigma ** 2)) - 1)
    beta_param = alpha * (b - mu) / (mu - a)
    return a + np.random.beta(alpha, beta_param, size) * (b - a)


def calcular_in013(cfr_arr: np.ndarray, theta: float = THETA_PADRAO, n_iter: int = 5000) -> np.ndarray:
    """
    Função estrutural normalizada para Perdas de Faturamento (IN013):
      IN013 = IN013_base * [(1 - theta) + theta * (CFR / CFR_base)] + ruído
    Mantém fixa a parcela estrutural não-TI: IN013_base * (1 - theta).
    """
    parcela_estrutural = IN013_BASE_SINISA * (1.0 - theta)
    parcela_ti = IN013_BASE_SINISA * theta * (cfr_arr / CFR_BASE_REF)
    ruido = np.random.normal(0.0, 0.5, n_iter)
    return parcela_estrutural + parcela_ti + ruido


def calcular_qd003(mttr_arr: np.ndarray, inc_arr: np.ndarray) -> np.ndarray:
    """
    Função estrutural única para Duração Média das Paralisações (QD003):
      QD003 = T_fisico + (MTTR * lambda_inc) / K_escala
    """
    return T_FISICO_HORAS + (mttr_arr * inc_arr) / K_ESCALA_HORAS


def executar_simulacao_roadmap():
    np.random.seed(42)
    n_iter = 5000

    print("=" * 80)
    print("EXECUTANDO SIMULAÇÃO MONTE CARLO - ROADMAP DEVOPS (N = 5.000)")
    print("=" * 80)

    # -------------------------------------------------------------
    # 1. BASELINE (Perfil Low Performer - MTTR em 1, 2 e 3 semanas)
    # -------------------------------------------------------------
    mttr_base = pert_random(a=168.0, m=336.0, b=504.0, size=n_iter)
    cfr_base = pert_random(a=45.0, m=55.0, b=65.0, size=n_iter)
    df_base = np.full(n_iter, 0.33)
    ltc_base = pert_random(a=90.0, m=120.0, b=150.0, size=n_iter)
    inc_base = np.random.poisson(lam=5.0, size=n_iter)

    in013_base = calcular_in013(cfr_base, THETA_PADRAO, n_iter)
    qd003_base = calcular_qd003(mttr_base, inc_base)

    # -------------------------------------------------------------
    # 2. FASE 1 (Observabilidade - MTTR em 1, 2 e 3 dias)
    # -------------------------------------------------------------
    mttr_f1 = pert_random(a=24.0, m=48.0, b=72.0, size=n_iter)
    cfr_f1 = pert_random(a=40.0, m=50.0, b=60.0, size=n_iter)
    df_f1 = np.full(n_iter, 0.50)
    ltc_f1 = pert_random(a=70.0, m=90.0, b=110.0, size=n_iter)
    inc_f1 = np.random.poisson(lam=4.0, size=n_iter)

    in013_f1 = calcular_in013(cfr_f1, THETA_PADRAO, n_iter)
    qd003_f1 = calcular_qd003(mttr_f1, inc_f1)

    # -------------------------------------------------------------
    # 3. FASE 2 (Automação da Qualidade - MTTR em 12h, 24h e 36h)
    # -------------------------------------------------------------
    mttr_f2 = pert_random(a=12.0, m=24.0, b=36.0, size=n_iter)
    cfr_f2 = pert_random(a=10.0, m=18.0, b=26.0, size=n_iter)
    df_f2 = np.full(n_iter, 1.00)
    ltc_f2 = pert_random(a=30.0, m=45.0, b=60.0, size=n_iter)
    inc_f2 = np.random.poisson(lam=2.0, size=n_iter)

    in013_f2 = calcular_in013(cfr_f2, THETA_PADRAO, n_iter)
    qd003_f2 = calcular_qd003(mttr_f2, inc_f2)

    # -------------------------------------------------------------
    # 4. FASE 3 (Continuous Delivery - Perfil High/Elite DORA)
    # -------------------------------------------------------------
    mttr_f3 = pert_random(a=2.0, m=4.0, b=6.0, size=n_iter)
    cfr_f3 = pert_random(a=5.0, m=10.0, b=15.0, size=n_iter)
    df_f3 = np.full(n_iter, 4.00)
    ltc_f3 = pert_random(a=3.0, m=7.0, b=11.0, size=n_iter)
    inc_f3 = np.random.poisson(lam=1.0, size=n_iter)

    in013_f3 = calcular_in013(cfr_f3, THETA_PADRAO, n_iter)
    qd003_f3 = calcular_qd003(mttr_f3, inc_f3)

    # -------------------------------------------------------------
    # CÁLCULO DE PROBABILIDADE (Teste de Hipótese Estocástica)
    # -------------------------------------------------------------
    reducao_mttr_percentual = ((mttr_base - mttr_f3) / mttr_base) * 100
    reducao_cfr_percentual = ((cfr_base - cfr_f3) / cfr_base) * 100

    prob_mttr_95_reducao = np.mean(reducao_mttr_percentual >= 95.0) * 100
    prob_cfr_75_reducao = np.mean(reducao_cfr_percentual >= 75.0) * 100

    print("\nANÁLISE DE PROBABILIDADE (Teste de Hipótese Estocástica):")
    print(f"P(Redução MTTR >= 95%): {prob_mttr_95_reducao:.1f}% de chance estatística")
    print(f"P(Redução CFR  >= 75%): {prob_cfr_75_reducao:.1f}% de chance estatística")

    # -------------------------------------------------------------
    # CONSOLIDAÇÃO DOS RESULTADOS (Tabela 4)
    # -------------------------------------------------------------
    tabela_consolidada = pd.DataFrame({
        "MTTR (Horas)": [np.mean(mttr_base), np.mean(mttr_f1), np.mean(mttr_f2), np.mean(mttr_f3)],
        "CFR (%)": [np.mean(cfr_base), np.mean(cfr_f1), np.mean(cfr_f2), np.mean(cfr_f3)],
        "DF (Impl./mês)": [np.mean(df_base), np.mean(df_f1), np.mean(df_f2), np.mean(df_f3)],
        "LTC (Dias)": [np.mean(ltc_base), np.mean(ltc_f1), np.mean(ltc_f2), np.mean(ltc_f3)],
        "QD003 (Horas)": [np.mean(qd003_base), np.mean(qd003_f1), np.mean(qd003_f2), np.mean(qd003_f3)],
        "IN013 (%)": [np.mean(in013_base), np.mean(in013_f1), np.mean(in013_f2), np.mean(in013_f3)]
    }, index=["Baseline", "Fase 1 (Observabilidade)", "Fase 2 (Automação)", "Fase 3 (CI/CD)"])

    print("\nTABELA DE RESULTADOS CONSOLIDADOS (Médias das 5.000 iterações):")
    print(tabela_consolidada.round(1))

    # -------------------------------------------------------------
    # INTERVALOS DE CONFIANÇA (IC 95% - Percentis 2,5 e 97,5)
    # -------------------------------------------------------------
    print("\nINTERVALOS DE CONFIANÇA (IC 95% - Percentis 2,5 e 97,5):")
    for label, arr in [
        ("Baseline MTTR (h)", mttr_base),
        ("Baseline LTC (d)", ltc_base),
        ("Baseline IN013 (%)", in013_base),
        ("Fase 3 MTTR (h)", mttr_f3),
        ("Fase 3 LTC (d)", ltc_f3),
        ("Fase 3 IN013 (%)", in013_f3),
    ]:
        p_low, p_high = np.percentile(arr, [2.5, 97.5])
        print(f"  {label:20s}: [{p_low:.1f} ; {p_high:.1f}]")

    return tabela_consolidada


if __name__ == "__main__":
    executar_simulacao_roadmap()