"""Scoped Premium Light Mode CSS design system for BookWise AI."""

from __future__ import annotations

import streamlit as st


def inject_theme_css() -> None:
    """Inject refined, responsive, non-intrusive SaaS CSS tokens."""
    st.markdown(
        """
        <style>
        /* Import Inter cleanly with solid system fallbacks */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        :root {
            --bw-bg: #F8F9FC;
            --bw-card: #FFFFFF;
            --bw-navy: #1E3A5F;
            --bw-navy-dark: #152A46;
            --bw-teal: #0F766E;
            --bw-teal-hover: #0D645D;
            --bw-teal-soft: #ECFDF5;
            --bw-text: #1E293B;
            --bw-muted: #64748B;
            --bw-border: #E2E8F0;
            --bw-success: #16A34A;
            --bw-warning: #D97706;
            --bw-error: #DC2626;
            --bw-radius: 14px;
            --bw-shadow: 0 1px 3px rgba(15, 23, 42, 0.05), 0 4px 14px rgba(15, 23, 42, 0.04);
            --bw-shadow-hover: 0 4px 12px rgba(15, 23, 42, 0.08), 0 8px 24px rgba(30, 58, 95, 0.07);
        }

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            color: var(--bw-text);
        }

        .stApp {
            background-color: var(--bw-bg);
            overflow-x: hidden;
        }

        /* Clean container spacing */
        .main .block-container {
            padding-top: 1.5rem;
            padding-bottom: 3rem;
            max-width: 1380px;
        }

        /* Hide default Streamlit footer/menu clutter while keeping deploy/sidebar controls safe */
        footer {visibility: hidden;}
        #MainMenu {visibility: hidden;}

        /* Refined sidebar */
        section[data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid var(--bw-border);
        }
        section[data-testid="stSidebar"] .block-container {
            padding-top: 1.2rem;
        }

        /* Brand Header in Sidebar */
        .bw-brand {
            display: flex;
            align-items: center;
            gap: 0.65rem;
            padding: 0.3rem 0 0.85rem 0;
            border-bottom: 1px solid var(--bw-border);
            margin-bottom: 0.85rem;
        }
        .bw-brand-mark {
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: linear-gradient(135deg, #1E3A5F 0%, #0F766E 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            color: #FFFFFF;
            font-weight: 700;
            font-size: 1.05rem;
            flex-shrink: 0;
        }
        .bw-brand-title {
            font-weight: 700;
            font-size: 1.02rem;
            color: var(--bw-navy);
            letter-spacing: 0.02em;
            line-height: 1.15;
        }
        .bw-brand-sub {
            font-size: 0.71rem;
            color: var(--bw-muted);
            line-height: 1.2;
        }

        /* Hero / Page Header */
        .bw-page-header {
            background: #FFFFFF;
            border: 1px solid var(--bw-border);
            border-radius: var(--bw-radius);
            padding: 1rem 1.35rem;
            box-shadow: var(--bw-shadow);
            margin-bottom: 1.05rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.75rem;
        }
        .bw-page-header h1.bw-page-title {
            font-size: 1.5rem !important;
            font-weight: 700 !important;
            color: var(--bw-navy) !important;
            margin: 0 !important;
            padding: 0 !important;
            line-height: 1.2 !important;
        }
        .bw-page-header {
            padding: 1rem 1.35rem !important;
        }
        .bw-book-card .bw-cover {
            align-self: flex-start;
            height: 116px;
        }
        .bw-page-subtitle {
            font-size: 0.89rem;
            color: var(--bw-muted);
            margin: 0.25rem 0 0 0;
        }

        /* Demo Mode & Status Pills */
        .bw-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.22rem 0.65rem;
            border-radius: 999px;
            font-size: 0.73rem;
            font-weight: 600;
            letter-spacing: 0.02em;
            white-space: nowrap;
        }
        .bw-pill-demo {
            background: #FEF3C7;
            color: #92400E;
            border: 1px solid #FDE68A;
        }
        .bw-pill-navy {
            background: #EEF2FF;
            color: #1E3A5F;
            border: 1px solid #C7D2FE;
        }
        .bw-pill-success {
            background: #DCFCE7;
            color: #166534;
            border: 1px solid #BBF7D0;
        }
        .bw-pill-warning {
            background: #FEF3C7;
            color: #92400E;
            border: 1px solid #FDE68A;
        }
        .bw-pill-error {
            background: #FEE2E2;
            color: #991B1B;
            border: 1px solid #FECACA;
        }
        .bw-pill-teal {
            background: #CCFBF1;
            color: #115E59;
            border: 1px solid #99F6E4;
        }
        .bw-pill-muted {
            background: #F1F5F9;
            color: #475569;
            border: 1px solid #E2E8F0;
        }

        /* KPI Cards */
        .bw-kpi-card {
            background: var(--bw-card);
            border: 1px solid var(--bw-border);
            border-radius: var(--bw-radius);
            padding: 1rem 1.15rem;
            box-shadow: var(--bw-shadow);
            transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
            height: 100%;
            min-height: 108px;
            min-width: 0;
            overflow: hidden;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .bw-kpi-card:hover {
            transform: translateY(-2px);
            box-shadow: var(--bw-shadow-hover);
            border-color: #CBD5E1;
        }
        .bw-kpi-top {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.4rem;
        }
        .bw-kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            color: var(--bw-muted);
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }
        .bw-kpi-icon {
            width: 32px;
            height: 32px;
            border-radius: 9px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.98rem;
            flex-shrink: 0;
        }
        .bw-kpi-value {
            font-size: 1.75rem;
            font-weight: 700;
            color: var(--bw-navy);
            line-height: 1.15;
            margin-top: 0.35rem;
        }
        .bw-kpi-note {
            font-size: 0.76rem;
            color: var(--bw-muted);
            margin-top: 0.2rem;
        }

        /* Surface Cards */
        .bw-card {
            background: var(--bw-card);
            border: 1px solid var(--bw-border);
            border-radius: var(--bw-radius);
            padding: 1.15rem 1.25rem;
            box-shadow: var(--bw-shadow);
            margin-bottom: 1rem;
        }
        .bw-section-title {
            font-size: 1.02rem;
            font-weight: 700;
            color: var(--bw-navy);
            margin: 0 0 0.65rem 0;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.5rem;
        }

        /* Book Cards */
        .bw-book-card {
            background: #FFFFFF;
            border: 1px solid var(--bw-border);
            border-radius: var(--bw-radius);
            padding: 1rem;
            box-shadow: var(--bw-shadow);
            transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
            display: flex;
            gap: 0.95rem;
            align-items: stretch;
            margin-bottom: 0.5rem;
        }
        .bw-book-card:hover {
            transform: translateY(-2px);
            box-shadow: var(--bw-shadow-hover);
            border-color: #99F6E4;
        }
        .bw-cover {
            width: 72px;
            min-width: 72px;
            border-radius: 9px;
            padding: 0.55rem 0.45rem;
            color: #FFFFFF;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            position: relative;
            overflow: hidden;
            box-shadow: inset -4px 0 10px rgba(0, 0, 0, 0.16);
        }
        .bw-cover-code {
            font-size: 0.6rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            opacity: 0.88;
        }
        .bw-cover-title {
            font-size: 0.64rem;
            font-weight: 600;
            line-height: 1.2;
            overflow-wrap: anywhere;
            hyphens: auto;
            display: -webkit-box;
            -webkit-line-clamp: 4;
            -webkit-box-orient: vertical;
            overflow: hidden;
        }
        .bw-book-meta {
            flex: 1;
            min-width: 0;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            gap: 0.3rem;
        }
        .bw-book-title {
            font-size: 0.96rem;
            font-weight: 700;
            color: var(--bw-navy);
            line-height: 1.28;
            word-wrap: break-word;
        }
        .bw-book-author {
            font-size: 0.82rem;
            color: var(--bw-muted);
        }
        .bw-book-desc {
            font-size: 0.81rem;
            color: #475569;
            line-height: 1.38;
            display: -webkit-box;
            -webkit-line-clamp: 2;
            -webkit-box-orient: vertical;
            overflow: hidden;
        }
        .bw-tag-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.32rem;
            margin-top: 0.25rem;
        }

        /* Welcome hero */
        .bw-hero {
            background: linear-gradient(135deg, #1E3A5F 0%, #164E63 55%, #0F766E 100%);
            color: #FFFFFF;
            border-radius: 20px;
            padding: 2.3rem 2.2rem;
            box-shadow: 0 12px 32px rgba(30, 58, 95, 0.16);
            margin-bottom: 1.5rem;
        }
        .bw-hero h1 {
            color: #FFFFFF;
            font-size: 2.15rem;
            font-weight: 700;
            margin: 0.5rem 0 0.4rem 0;
            letter-spacing: -0.015em;
            line-height: 1.15;
        }
        .bw-hero p {
            color: #E2E8F0;
            font-size: 1.02rem;
            line-height: 1.55;
            max-width: 720px;
            margin: 0;
        }
        .bw-feature-tile {
            background: #FFFFFF;
            border: 1px solid var(--bw-border);
            border-radius: var(--bw-radius);
            padding: 1.1rem 1.15rem;
            box-shadow: var(--bw-shadow);
            height: 100%;
        }
        .bw-feature-tile h4 {
            margin: 0.35rem 0 0.25rem 0;
            color: var(--bw-navy);
            font-size: 0.96rem;
            font-weight: 700;
        }
        .bw-feature-tile p {
            margin: 0;
            color: var(--bw-muted);
            font-size: 0.83rem;
            line-height: 1.45;
        }

        /* Policy / Info Banner */
        .bw-info-box {
            background: #F0FDFA;
            border: 1px solid #99F6E4;
            border-left: 4px solid #0F766E;
            border-radius: 10px;
            padding: 0.8rem 1rem;
            font-size: 0.84rem;
            color: #134E4A;
            margin-bottom: 0.9rem;
        }
        .bw-warn-box {
            background: #FFFBEB;
            border: 1px solid #FDE68A;
            border-left: 4px solid #D97706;
            border-radius: 10px;
            padding: 0.8rem 1rem;
            font-size: 0.84rem;
            color: #78350F;
            margin-bottom: 0.9rem;
        }

        /* Buttons polish */
        .stButton > button {
            border-radius: 9px;
            font-weight: 600;
            border: 1px solid var(--bw-border);
            transition: all 0.14s ease;
        }
        .stButton > button[kind="primary"] {
            background-color: var(--bw-teal);
            border-color: var(--bw-teal);
            color: #FFFFFF;
        }
        .stButton > button[kind="primary"]:hover {
            background-color: var(--bw-teal-hover);
            border-color: var(--bw-teal-hover);
        }

        /* Dataframe polish */
        div[data-testid="stDataFrame"] {
            border: 1px solid var(--bw-border);
            border-radius: 12px;
            overflow: hidden;
            background: #FFFFFF;
        }

        /* Mobile / Tablet responsiveness */
        @media (max-width: 900px) {
            .main .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
            }
            .bw-hero {
                padding: 1.5rem 1.25rem;
            }
            .bw-hero h1 {
                font-size: 1.65rem;
            }
            .bw-page-title {
                font-size: 1.25rem;
            }
            .bw-kpi-value {
                font-size: 1.45rem;
            }
        }
        @media (max-width: 520px) {
            .bw-book-card {
                flex-direction: column;
            }
            .bw-cover {
                width: 100%;
                min-width: unset;
                height: 54px;
                flex-direction: row;
                align-items: center;
                gap: 0.6rem;
            }
            .bw-cover-title {
                -webkit-line-clamp: 2;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
