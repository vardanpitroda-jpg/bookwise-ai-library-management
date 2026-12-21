"""Reusable HTML/Streamlit UI components for BookWise AI."""

from __future__ import annotations

import html

import streamlit as st

from src.permissions import Actor


def render_page_header(title: str, subtitle: str, actor: Actor | None = None, demo_mode: bool = True) -> None:
    pills = []
    if demo_mode:
        pills.append('<span class="bw-pill bw-pill-demo">● DEMO MODE</span>')
    if actor:
        pills.append(f'<span class="bw-pill bw-pill-navy">{html.escape(actor.display_role)}</span>')
    pills_html = " ".join(pills)
    st.markdown(
        f"""
        <div class="bw-page-header">
            <div>
                <h1 class="bw-page-title">{html.escape(title)}</h1>
                <p class="bw-page-subtitle">{html.escape(subtitle)}</p>
            </div>
            <div style="display:flex; gap:0.45rem; flex-wrap:wrap; align-items:center;">
                {pills_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: int | str,
    note: str,
    icon: str,
    accent_bg: str = "#EEF2FF",
    value_color: str = "#1E3A5F",
) -> None:
    st.markdown(
        f"""
        <div class="bw-kpi-card">
            <div class="bw-kpi-top">
                <span class="bw-kpi-label">{html.escape(label)}</span>
                <span class="bw-kpi-icon" style="background:{accent_bg};">{icon}</span>
            </div>
            <div class="bw-kpi-value" style="color:{value_color};">{html.escape(str(value))}</div>
            <div class="bw-kpi-note">{html.escape(note)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_pill(status: str) -> str:
    s = status.lower().strip()
    mapping = {
        "available": ("bw-pill-success", "Available"),
        "active": ("bw-pill-success", "Active"),
        "returned": ("bw-pill-muted", "Returned"),
        "issued": ("bw-pill-navy", "Issued"),
        "reserved": ("bw-pill-warning", "Reserved"),
        "ready_for_pickup": ("bw-pill-teal", "Ready for Pickup"),
        "waiting": ("bw-pill-warning", "Waiting Queue"),
        "fulfilled": ("bw-pill-success", "Fulfilled"),
        "cancelled": ("bw-pill-muted", "Cancelled"),
        "expired": ("bw-pill-error", "Expired"),
        "archived": ("bw-pill-muted", "Archived"),
        "inactive": ("bw-pill-muted", "Inactive"),
        "suspended": ("bw-pill-error", "Suspended"),
        "overdue": ("bw-pill-error", "Overdue"),
    }
    cls, label = mapping.get(s, ("bw-pill-muted", status.replace("_", " ").title()))
    return f'<span class="bw-pill {cls}">{html.escape(label)}</span>'


def render_book_card_html(book: dict[str, object], similarity_score: float | None = None, explanation: str = "") -> str:
    accent = str(book.get("accent_color") or "#1E3A5F")
    title = html.escape(str(book.get("title", "")))
    author = html.escape(str(book.get("author", "")))
    code = html.escape(str(book.get("book_code", "")))
    category = html.escape(str(book.get("category", "")))
    desc = html.escape(str(book.get("description", "")))
    year = html.escape(str(book.get("publication_year", "")))
    avail = book.get("available_copies")
    total = book.get("total_copies")

    badges = [f'<span class="bw-pill bw-pill-navy">{category}</span>']
    if year and year != "0":
        badges.append(f'<span class="bw-pill bw-pill-muted">{year}</span>')
    if avail is not None and total is not None:
        if int(avail) > 0:
            badges.append(f'<span class="bw-pill bw-pill-success">{avail}/{total} Available</span>')
        else:
            badges.append(f'<span class="bw-pill bw-pill-error">0/{total} Available</span>')
    elif avail is not None:
        if int(avail) > 0:
            badges.append(f'<span class="bw-pill bw-pill-success">{avail} Available</span>')
        else:
            badges.append('<span class="bw-pill bw-pill-warning">Waitlist / Reserved</span>')

    if similarity_score is not None:
        badges.append(
            f'<span class="bw-pill bw-pill-teal">Cosine Similarity: {similarity_score:.3f}</span>'
        )

    expl_html = ""
    if explanation:
        expl_html = (
            f'<div style="font-size:0.79rem;color:#0F766E;background:#F0FDFA;'
            f'border-radius:7px;padding:0.35rem 0.6rem;margin-top:0.35rem;">'
            f'<strong>Why recommended:</strong> {html.escape(explanation)}</div>'
        )

    return (
        f'<div class="bw-book-card">'
        f'  <div class="bw-cover" style="background:linear-gradient(155deg,{accent} 0%,#0F172A 130%);">'
        f'    <div class="bw-cover-code">{code}</div>'
        f'    <div class="bw-cover-title">{title}</div>'
        f'  </div>'
        f'  <div class="bw-book-meta">'
        f'    <div>'
        f'      <div class="bw-book-title">{title}</div>'
        f'      <div class="bw-book-author">by {author}</div>'
        f'      <div class="bw-book-desc">{desc}</div>'
        f'    </div>'
        f'    <div>'
        f'      <div class="bw-tag-row">{"".join(badges)}</div>'
        f'      {expl_html}'
        f'    </div>'
        f'  </div>'
        f'</div>'
    )


def render_info_banner(text_html: str, kind: str = "info") -> None:
    cls = "bw-info-box" if kind == "info" else "bw-warn-box"
    st.markdown(f'<div class="{cls}">{text_html}</div>', unsafe_allow_html=True)
