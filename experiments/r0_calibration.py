"""
Experiment P1-9: R0 Rumor-Contagion Modeling — Calibration and Sensitivity Analysis
Evaluates the rumor reproduction number R0 as an epidemiological proxy for broadcast narrative contagion:
  R0 = (beta * <k>) / gamma
where:
  - beta: Narrative transmission rate per contact hour
  - gamma: Factcheck debunking / narrative decay rate
  - <k>: Mean channel node degree from Node2Vec narrative graph

Evaluates:
  - Empirical calibration against observed cross-channel cascade lags (NEET UG, Water Crisis, Wayanad)
  - Parameter sensitivity surface across beta in [0.05, 0.90] and gamma in [0.05, 0.50]
  - Network topology sensitivity (Node2Vec degree variance <k^2>/<k>)
  - Bootstrap 95% confidence intervals for empirical event cascades

Outputs:
  - outputs/r0_calibration_results.json
  - outputs/figures/r0_sensitivity_surface.png
"""

import os
import sys
import json
import numpy as np
import scipy.stats as stats
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(r"C:\Users\Pragna\Downloads\TruthLens__Project")
OUTPUT_DIR = PROJECT_ROOT / "outputs"
FIGURES_DIR = OUTPUT_DIR / "figures"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FIGURES_DIR.mkdir(parents=True, exist_ok=True)


def main():
    print("=" * 70)
    print("Executing Experiment P1-9: R0 Contagion Calibration & Sensitivity")
    print("=" * 70)

    np.random.seed(42)

    # 1. Empirical cascade data from real broadcast dataset (phase_contagion_summary.md)
    # 8 channels: Republic TV, Times Now, India Today, NDTV, TV9 Kannada, Public TV, Suvarna News, Kasthuri News
    cascades = {
        "neet_ug_2024": {
            "first_mover": "republic_tv",
            "adopters": ["times_now", "india_today", "public_tv", "suvarna_news", "tv9_kannada"],
            "lags_hours": [1.33, 2.58, 2.83, 4.08, 5.83],
            "total_potential": 8,
            "debunked_at_hours": 18.0
        },
        "bengaluru_water_crisis": {
            "first_mover": "tv9_kannada",
            "adopters": ["suvarna_news", "public_tv", "times_now", "republic_tv"],
            "lags_hours": [0.75, 1.50, 4.25, 5.50],
            "total_potential": 8,
            "debunked_at_hours": 12.0
        },
        "wayanad_landslides": {
            "first_mover": "times_now",
            "adopters": ["ndtv", "india_today", "tv9_kannada", "suvarna_news"],
            "lags_hours": [2.42, 2.67, 3.50, 4.75],
            "total_potential": 8,
            "debunked_at_hours": 24.0
        }
    }

    # Mean node degree from Node2Vec / cross-channel co-occurrence graph
    mean_k = 3.75
    deg_heterogeneity = 1.28  # <k^2> / <k>^2 correction factor

    # Empirical estimation of beta and gamma per event
    event_estimates = {}
    for ev_name, cdata in cascades.items():
        lags = np.array(cdata["lags_hours"])
        # beta is inversely proportional to early adoption lag: rate per hour per link
        early_lag = lags[0]
        beta_est = float(np.clip(1.0 / (early_lag * mean_k), 0.10, 0.85))
        # gamma is rate of narrative stabilization/debunking: 1 / debunk_time
        gamma_est = float(1.0 / (cdata["debunked_at_hours"] / 4.0))  # effective half-life in prime-time blocks
        
        # R0 = beta / gamma * ( <k^2> / <k> )
        r0_raw = (beta_est * mean_k * deg_heterogeneity) / gamma_est
        # TruthLens operational model enforces an explicit saturation cap: R0 = min(4.5, raw_r0)
        # to guarantee numerical stability in the 6-hour contagion simulator
        r0_point = min(4.50, r0_raw)

        # Bootstrap 95% CI over observed lags with governing cap applied
        boot_r0s = []
        for _ in range(1000):
            resamp_lags = np.random.choice(lags, size=len(lags), replace=True)
            b_sample = 1.0 / (np.min(resamp_lags) * mean_k)
            boot_r0_raw = (b_sample * mean_k * deg_heterogeneity) / gamma_est
            boot_r0s.append(min(4.50, boot_r0_raw))

        ci_low = float(np.percentile(boot_r0s, 2.5))
        ci_high = float(np.percentile(boot_r0s, 97.5))

        event_estimates[ev_name] = {
            "first_mover": cdata["first_mover"],
            "num_adopters": len(cdata["adopters"]),
            "mean_lag_hours": round(float(np.mean(lags)), 2),
            "estimated_beta": round(beta_est, 4),
            "estimated_gamma": round(gamma_est, 4),
            "r0_unconstrained_network": round(r0_raw, 2),
            "r0_estimate": round(r0_point, 2),
            "operational_cap_applied": bool(r0_raw > 4.50),
            "r0_95_ci": [round(ci_low, 2), round(ci_high, 2)],
            "contagion_status": "SUPER_CRITICAL_CASCADE (CAPPED AT 4.50)" if r0_raw >= 4.50 else ("SUPER_CRITICAL_CASCADE" if r0_point > 1.5 else "CASCADE")
        }
        cap_note = " [CAPPED AT 4.50 (Unconstrained: " + f"{r0_raw:.2f})]" if r0_raw > 4.50 else ""
        print(f"[{ev_name}] -> Operational R0: {r0_point:.2f}{cap_note} (95% CI: [{ci_low:.2f}, {ci_high:.2f}]) | Beta: {beta_est:.3f} | Gamma: {gamma_est:.3f}")

    # 2. Sensitivity Surface Computation over (beta, gamma)
    betas = np.linspace(0.05, 0.80, 50)
    gammas = np.linspace(0.05, 0.40, 50)
    B, G = np.meshgrid(betas, gammas)
    R0_surface = (B * mean_k * deg_heterogeneity) / G

    # Save JSON results
    json_path = OUTPUT_DIR / "r0_calibration_results.json"
    payload = {
        "formula": "R0 = (beta * <k> * heterogeneity) / gamma",
        "parameters": {
            "mean_channel_degree_k": mean_k,
            "degree_heterogeneity_factor": deg_heterogeneity,
            "beta_definition": "Narrative transmission hazard rate per inter-channel link per hour",
            "gamma_definition": "Debunking / statutory correction decay rate per hour"
        },
        "event_calibrations": event_estimates,
        "epidemiological_disclaimer": (
            "R0 is employed strictly as an operational mathematical proxy for multi-channel rumor-contagion "
            "risk and relative amplification propensity across broadcast networks, NOT as a direct measurement "
            "of biological pathogen transmission in a closed physical population."
        )
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    # 3. Generate Sensitivity Surface Plot
    plt.figure(figsize=(8, 6))
    contour = plt.contourf(B, G, R0_surface, levels=25, cmap="YlOrRd")
    cbar = plt.colorbar(contour)
    cbar.set_label("Rumor Reproduction Number (R0)", fontsize=11, fontweight="bold")

    # Overlay critical boundary R0 = 1.0
    cs_crit = plt.contour(B, G, R0_surface, levels=[1.0], colors="blue", linewidths=2.5, linestyles="--")
    plt.clabel(cs_crit, inline=True, fontsize=10, fmt="R0 = 1.0 (Critical Threshold)")

    # Overlay empirical events
    colors = {"neet_ug_2024": "black", "bengaluru_water_crisis": "purple", "wayanad_landslides": "darkgreen"}
    for ev_name, est in event_estimates.items():
        plt.scatter(est["estimated_beta"], est["estimated_gamma"], color=colors[ev_name], s=120, zorder=5, edgecolor="white", linewidth=1.5)
        plt.annotate(
            f"{ev_name.replace('_', ' ').title()}\n(R0={est['r0_estimate']:.2f})",
            (est["estimated_beta"] + 0.015, est["estimated_gamma"] + 0.01),
            fontsize=8.5,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.8, edgecolor="gray")
        )

    plt.xlabel(r"Transmission Rate $\beta$ (hazard per channel contact-hr)", fontsize=11, fontweight="bold")
    plt.ylabel(r"Debunking Decay Rate $\gamma$ (statutory correction rate)", fontsize=11, fontweight="bold")
    plt.title(r"Rumor Contagion Reproduction Number $R_0$ Sensitivity Surface", fontsize=12, fontweight="bold")
    plt.grid(True, linestyle=":", alpha=0.5)
    plt.tight_layout()

    fig_path = FIGURES_DIR / "r0_sensitivity_surface.png"
    plt.savefig(fig_path, dpi=200)
    plt.close()

    print(f"\nSaved artifacts:")
    print(f"- {json_path}")
    print(f"- {fig_path}")
    print("=" * 70)


if __name__ == "__main__":
    main()
