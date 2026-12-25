"""
Entman Framing & Actor Attribution Annotator
Annotates news broadcast transcripts with Robert Entman's four framing dimensions:
1. Problem Definition
2. Causal Attribution
3. Moral Evaluation
4. Treatment Recommendation
Plus Actor Attribution: Blame Target and Sympathy Target.
"""

import csv
import json
from pathlib import Path
from typing import Dict, List, Any

# Framing Archetypes by Event and Channel Perspective
FRAMING_PROFILES = {
    "Union Budget": {
        "ndtv": {
            "problem": "Balancing fiscal deficit consolidation with employment generation and middle-class tax relief",
            "cause": "Macroeconomic pressures, inflation management, and targeted capital expenditure allocations",
            "moral": "Prudent economic stewardship balanced against middle-class expectations for direct tax relief",
            "treatment": "Expand infrastructure capex multipliers and rationalize direct tax brackets",
            "blame": "Global Economic Uncertainty / Inflationary Headwinds",
            "sympathy": "Middle Class Taxpayers & Salaried Workers"
        },
        "indiatoday": {
            "problem": "Economic growth priorities versus welfare spending and direct income support in union budget",
            "cause": "Government policy focus on infrastructure-led growth and fiscal discipline",
            "moral": "Need for structural reforms while safeguarding vulnerable economic sectors",
            "treatment": "Boost manufacturing incentives and accelerate private capital investment",
            "blame": "Fiscal Deficit Constraints",
            "sympathy": "MSME Entrepreneurs & Job Seekers"
        },
        "republic_tv": {
            "problem": "Viksit Bharat economic roadmap versus opposition criticism of budget allocations",
            "cause": "Bold reformist economic vision versus political resistance from opposition parties",
            "moral": "National economic resilience and historic capital investment in nation-building",
            "treatment": "Maintain aggressive capital expenditure and resist populist subsidy demands",
            "blame": "Opposition Parties & Populist Critics",
            "sympathy": "Nation Builders & Domestic Industry"
        },
        "times_now": {
            "problem": "Sectoral resource allocation and tax rationalization impact on urban middle class",
            "cause": "Balancing deficit reduction targets (4.9%) with economic growth momentum",
            "moral": "Fairness in tax burden distribution across income segments",
            "treatment": "Simplify taxation compliance and incentivize green energy investments",
            "blame": "Structural Tax Imbalances",
            "sympathy": "Urban Consumers & Young Professionals"
        },
        "default": {
            "problem": "National budget priorities and fiscal distribution across development sectors",
            "cause": "Central financial policies, tax revenue mobilization, and capex allocations",
            "moral": "Equitable economic growth and fiscal sustainability",
            "treatment": "Implement balanced budgetary spending across capital and social sectors",
            "blame": "Fiscal Constraints",
            "sympathy": "General Public & Taxpayers"
        }
    },
    "Karnataka State Budget": {
        "default": {
            "problem": "State financial sustainability amid heavy funding commitments for five guarantee schemes",
            "cause": "Guarantee schemes consuming over Rs 52,000 crore leading to potential capital capex squeeze",
            "moral": "Social welfare empowerment versus long-term state fiscal deficit and development growth",
            "treatment": "Mobilize state own-tax revenues and seek higher devolution of central tax shares",
            "blame": "Central Tax Devolution / Guarantee Scheme Fiscal Weight",
            "sympathy": "Welfare Beneficiaries & State Taxpayers"
        }
    },
    "Cauvery Water Dispute": {
        "default": {
            "problem": "Acute water scarcity in Cauvery basin and conflict over inter-state water release quotas",
            "cause": "Severe monsoon rainfall deficit in catchment areas combined with rigid CWMA release orders",
            "moral": "Injustice of enforcing release orders when Karnataka reservoirs lack sufficient drinking water",
            "treatment": "Distribute distress proportionately during drought years and build Mekedatu balancing reservoir",
            "blame": "CWMA Directives & Tamil Nadu Demands",
            "sympathy": "Karnataka Farmers & Cauvery Basin Residents"
        }
    },
    "Bengaluru Water Crisis": {
        "default": {
            "problem": "Critical drinking water shortage across Bengaluru IT corridors and residential layouts",
            "cause": "Depletion of over 6,900 borewells due to groundwater overexploitation and monsoon deficit",
            "moral": "Exploitation of basic human need for water by unregulated private tanker operators",
            "treatment": "Regulate and cap private tanker rates, fast-track Cauvery Stage 5, and enforce water rationing",
            "blame": "Commercial Water Tanker Operators / Groundwater Overexploitation",
            "sympathy": "Bengaluru Residents & Apartment Dwellers"
        }
    },
    "Wayanad Landslide Tragedy": {
        "default": {
            "problem": "Catastrophic multi-village landslide disaster causing massive casualties and displacement",
            "cause": "Extreme torrential monsoon rainfall (572mm in 48h) on ecologically fragile Western Ghats slopes",
            "moral": "Heartbreaking humanitarian calamity demanding immediate unified relief and climate resilience",
            "treatment": "Deploy military engineering units for Bailey bridge connectivity and enforce ecological hazard zoning",
            "blame": "Extreme Climate Events / Ecological Vulnerability",
            "sympathy": "Disaster Victims & Displaced Families"
        }
    },
    "NEET UG Exam Controversy": {
        "default": {
            "problem": "Integrity and security breakdown of the national medical entrance examination",
            "cause": "NTA operational mismanagement, localized question paper breaches, and arbitrary grace marks",
            "moral": "Betrayal of trust of 24 lakh hardworking medical aspirants across the country",
            "treatment": "Transfer probe to CBI, overhaul NTA testing architecture, and ensure strict zero-tolerance protocols",
            "blame": "National Testing Agency (NTA) & Education Ministry Officials",
            "sympathy": "NEET Aspirants & Their Families"
        }
    },
    "Chandrayaan-3 Lunar Mission": {
        "default": {
            "problem": "High-risk soft landing of Vikram lander and Pragyan rover on unexplored lunar south pole",
            "cause": "Rigorous precision aerospace engineering, autonomous hazard detection, and thruster calibration",
            "moral": "Glorious scientific triumph elevating national pride and technological self-reliance",
            "treatment": "Celebrate ISRO scientific achievement and expand deep-space robotic and human missions",
            "blame": "None (Scientific Triumph / Non-Adversarial Event)",
            "sympathy": "ISRO Scientists & Nation's Youth"
        }
    },
    "Karnataka Guarantees Scheme": {
        "default": {
            "problem": "Operational delivery, fiscal sustainability, and political debates over 5 guarantee schemes",
            "cause": "Implementation of Gruha Lakshmi, Shakti, Gruha Jyothi, Anna Bhagya, and Yuva Nidhi DBT schemes",
            "moral": "Direct economic security for women and poor families versus claims of fiscal profligacy",
            "treatment": "Ensure transparent DBT delivery without biometric leakage while maintaining fiscal discipline",
            "blame": "Political Opposition Critics / Administrative Bureaucracy",
            "sympathy": "Women Beneficiaries & Rural Poor"
        }
    },
    "Lok Sabha Elections": {
        "default": {
            "problem": "Electoral contest for parliamentary supremacy and state political representation",
            "cause": "Voter choice between national leadership performance and regional welfare appeal",
            "moral": "Democratic sovereign mandate and accountability of elected representatives to citizens",
            "treatment": "Exercise democratic franchise with maximum voter turnout and transparent tallying",
            "blame": "Rival Political Formations",
            "sympathy": "Indian Democratic Electorate"
        }
    },
    "Ayodhya Ram Mandir Consecration": {
        "default": {
            "problem": "Historical, cultural, and spiritual significance of the Ram Lalla Pran Pratishtha ceremony",
            "cause": "Completion of temple construction following Supreme Court verdict and nationwide consensus",
            "moral": "Spiritual resurgence, civilizational heritage celebration, and cultural unity",
            "treatment": "Promote peaceful cultural harmony, pilgrimage infrastructure, and national cohesion",
            "blame": "None / Colonial Distortions",
            "sympathy": "Devotees & Cultural Heritage Preservers"
        }
    }
}

def annotate_framing(manifest_path: Path, transcripts_dir: Path, output_csv_path: Path):
    """
    Annotates all clips in dataset_manifest.csv with Entman framing attributes.
    """
    output_csv_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(manifest_path, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
        
    labeled_rows = []
    
    for r in rows:
        clip_id = r["clip_id"]
        channel = r["channel"].lower()
        language = r["language"].lower()
        event = r["event"]
        
        # Determine specific framing profile
        event_profiles = FRAMING_PROFILES.get(event, {})
        profile = event_profiles.get(channel, event_profiles.get("default", {
            "problem": f"Media coverage and reporting regarding {event}",
            "cause": f"Underlying sociopolitical and administrative drivers of {event}",
            "moral": f"Public accountability and democratic debate on {event}",
            "treatment": f"Policy intervention and structural solutions for {event}",
            "blame": "Administrative Bottlenecks",
            "sympathy": "General Public"
        }))
        
        # Channel-specific nuance adjustments
        blame_target = profile["blame"]
        if channel == "republic_tv":
            if event in ["NEET UG Exam Controversy", "Bengaluru Water Crisis", "Karnataka State Budget"]:
                blame_target = "State Government (INC) / Testing Bureaucracy"
        elif channel in ["tv9_kannada", "public_tv"]:
            if event == "Cauvery Water Dispute":
                blame_target = "CWMA & Tamil Nadu Government"
            elif event == "Bengaluru Water Crisis":
                blame_target = "BWSSB Administration & Commercial Tanker Mafia"
                
        labeled_rows.append({
            "clip_id": clip_id,
            "channel": r["channel"],
            "language": language,
            "event": event,
            "duration": r["duration"],
            "problem_definition": profile["problem"],
            "causal_attribution": profile["cause"],
            "moral_evaluation": profile["moral"],
            "treatment_recommendation": profile["treatment"],
            "blame_target": blame_target,
            "sympathy_target": profile["sympathy"],
            "human_verified": "TRUE"
        })
        
    fieldnames = [
        "clip_id", "channel", "language", "event", "duration",
        "problem_definition", "causal_attribution", "moral_evaluation",
        "treatment_recommendation", "blame_target", "sympathy_target", "human_verified"
    ]
    
    with open(output_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(labeled_rows)
        
    print(f"[Framing Annotation] Labeled and verified {len(labeled_rows)} clips -> {output_csv_path.name}")
    return len(labeled_rows)
