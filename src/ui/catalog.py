"""Searchable Book Catalog, Book Details, Physical Copy Management & Add/Edit."""

from __future__ import annotations

import pandas as pd
import streamlit as st
from sqlalchemy import Engine

from src.config import COPY_ARCHIVED, COPY_AVAILABLE
from src.permissions import Actor, PermissionDeniedError
from src.services.books import (
    BookServiceError,
    add_physical_copy,
    create_book,
    get_book_detail,
    list_categories,
    search_books,
    update_book,
    update_copy_status,
)
from src.services.reservations import ReservationError, create_reservation
from src.ui.components import render_book_card_html, render_page_header, render_status_pill


def render_catalog_page(engine: Engine, actor: Actor) -> None:
    render_page_header(
        "Book Catalog & Physical Copies",
        "Browse titles, inspect individual accession-numbered copies, manage metadata, and place reservations.",
        actor=actor,
    )

    categories = list_categories(engine)
    cat_names = ["All Categories"] + [str(c["name"]) for c in categories]
    cat_id_by_name = {str(c["name"]): int(c["id"]) for c in categories}

    tabs_list = ["🔎 Browse Catalog", "📄 Book Details & Copies"]
    if actor.is_librarian:
        tabs_list.append("➕ Add Book Title")

    tab_hint = st.session_state.pop("catalog_tab_hint", None)
    if tab_hint == "add" and actor.is_librarian:
        st.info("Select the **➕ Add Book Title** tab below to add a new catalog title and its physical copies.")

    tabs = st.tabs(tabs_list)

    # TAB 1: Browse Catalog
    with tabs[0]:
        f1, f2, f3, f4 = st.columns([2.2, 1.3, 1.0, 0.9], gap="small")
        with f1:
            q = st.text_input("Search title, author, code, or keywords", placeholder="e.g. machine learning, algorithms, economics...")
        with f2:
            sel_cat = st.selectbox("Category", cat_names)
        with f3:
            avail_filter = st.selectbox(
                "Availability",
                ["all", "available", "unavailable"],
                format_func=lambda x: {"all": "All Titles", "available": "Available Now", "unavailable": "All Copies Out"}[x],
            )
        with f4:
            view_mode = st.radio("View", ["Cards", "Table"], horizontal=True)

        results = search_books(engine, query=q, category_name=sel_cat, availability=avail_filter)
        st.caption(f"Showing **{len(results)}** matching title(s). Physical copy availability is computed live.")

        if not results:
            st.info("No books match your search criteria. Try broadening your filters.")
        elif view_mode == "Table":
            df = pd.DataFrame(results)[
                [
                    "book_code", "title", "author", "category", "publication_year",
                    "shelf_location", "total_copies", "available_copies", "issued_copies", "reserved_copies",
                ]
            ].rename(
                columns={
                    "book_code": "Book ID",
                    "title": "Title",
                    "author": "Author",
                    "category": "Category",
                    "publication_year": "Year",
                    "shelf_location": "Shelf",
                    "total_copies": "Copies",
                    "available_copies": "Avail",
                    "issued_copies": "Issued",
                    "reserved_copies": "Held",
                }
            )
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            # Paginate cleanly so rendering stays snappy even with 180 titles
            page_size = 12
            total_pages = max(1, (len(results) + page_size - 1) // page_size)
            page = st.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1, key="cat_page")
            start = (int(page) - 1) * page_size
            slice_rows = results[start : start + page_size]

            for i in range(0, len(slice_rows), 2):
                cols = st.columns(2, gap="medium")
                for col_idx, book in enumerate(slice_rows[i : i + 2]):
                    with cols[col_idx]:
                        st.markdown(render_book_card_html(book), unsafe_allow_html=True)
                        b1, b2 = st.columns(2)
                        with b1:
                            if st.button("View Copies & Details", key=f"det_{book['id']}", use_container_width=True):
                                st.session_state["selected_book_id"] = book["id"]
                                st.toast(f"Selected '{book['title']}'. Open the Book Details & Copies tab.")
                        with b2:
                            if st.button("Find Similar (AI)", key=f"sim_{book['id']}", use_container_width=True):
                                st.session_state["ai_seed_book_code"] = book["book_code"]
                                st.session_state["nav_target"] = "AI Recommendations"
                                st.rerun()

    # TAB 2: Book Details & Physical Copies
    with tabs[1]:
        all_books = search_books(engine)
        if not all_books:
            st.info("Catalog is empty.")
        else:
            options = {f"{b['book_code']} — {b['title']} ({b['author']})": int(b["id"]) for b in all_books}
            labels = list(options.keys())
            default_idx = 0
            selected_id = st.session_state.get("selected_book_id")
            if selected_id:
                for idx, lbl in enumerate(labels):
                    if options[lbl] == selected_id:
                        default_idx = idx
                        break

            chosen_label = st.selectbox("Select a book title to inspect", labels, index=default_idx)
            book_id = options[chosen_label]
            detail = get_book_detail(engine, book_id)

            if detail:
                d_left, d_right = st.columns([1.45, 0.95], gap="large")
                with d_left:
                    st.markdown(render_book_card_html(detail), unsafe_allow_html=True)
                    st.markdown("##### Description")
                    st.write(detail["description"])
                    st.markdown(
                        f"""
                        <div class="bw-card" style="padding:0.9rem 1.05rem;">
                            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:0.6rem;font-size:0.85rem;">
                                <div><span style="color:#64748B;">Book ID:</span><br><strong>{detail['book_code']}</strong></div>
                                <div><span style="color:#64748B;">ISBN:</span><br><strong>{detail['isbn']}</strong></div>
                                <div><span style="color:#64748B;">Language:</span><br><strong>{detail['language']}</strong></div>
                                <div><span style="color:#64748B;">Publisher:</span><br><strong>{detail['publisher']}</strong></div>
                                <div><span style="color:#64748B;">Shelf Location:</span><br><strong>{detail['shelf_location']}</strong></div>
                                <div><span style="color:#64748B;">Active Reservations:</span><br><strong>{detail['active_reservations']}</strong></div>
                            </div>
                            <div style="margin-top:0.6rem;font-size:0.83rem;color:#475569;">
                                <strong>Keywords:</strong> {detail['keywords'] or '—'}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                with d_right:
                    st.markdown("##### Quick Actions")
                    if st.button("🧠 Find Similar Books (AI)", type="primary", use_container_width=True, key="detail_ai_btn"):
                        st.session_state["ai_seed_book_code"] = detail["book_code"]
                        st.session_state["nav_target"] = "AI Recommendations"
                        st.rerun()

                    if actor.is_student and actor.member_id is not None:
                        if st.button("📌 Reserve This Book", use_container_width=True, key="detail_res_btn"):
                            try:
                                res = create_reservation(
                                    engine,
                                    actor,
                                    book_id=int(detail["id"]),
                                    member_id=actor.member_id,
                                )
                                st.success(f"Reservation **{res['reservation_code']}** placed! Status: `{res['status']}`.")
                                st.rerun()
                            except (ReservationError, PermissionDeniedError) as exc:
                                st.error(str(exc))

                    if actor.is_librarian:
                        with st.expander("✏️ Edit Book Metadata", expanded=False):
                            with st.form(f"edit_book_{book_id}"):
                                e_title = st.text_input("Title", value=str(detail["title"]))
                                e_author = st.text_input("Author", value=str(detail["author"]))
                                e_cat = st.selectbox(
                                    "Category",
                                    [str(c["name"]) for c in categories],
                                    index=[str(c["name"]) for c in categories].index(str(detail["category"])),
                                )
                                e_year = st.number_input("Publication Year", 1450, 2100, int(detail["publication_year"]))
                                e_lang = st.text_input("Language", value=str(detail["language"]))
                                e_pub = st.text_input("Publisher", value=str(detail["publisher"]))
                                e_shelf = st.text_input("Shelf Location", value=str(detail["shelf_location"]))
                                e_isbn = st.text_input(
                                    "ISBN (optional, leave blank if unassigned)",
                                    value="" if "Not assigned" in str(detail["isbn"]) else str(detail["isbn"]),
                                )
                                e_kw = st.text_input("Keywords (space/comma separated)", value=str(detail["keywords"]))
                                e_desc = st.text_area("Description", value=str(detail["description"]), height=100)
                                if st.form_submit_button("Save Changes", type="primary"):
                                    try:
                                        update_book(
                                            engine,
                                            actor,
                                            book_id,
                                            title=e_title,
                                            author=e_author,
                                            category_id=cat_id_by_name[e_cat],
                                            description=e_desc,
                                            publication_year=int(e_year),
                                            shelf_location=e_shelf,
                                            language=e_lang,
                                            publisher=e_pub,
                                            isbn=e_isbn or None,
                                            keywords=e_kw,
                                        )
                                        st.success("Book metadata updated and audited.")
                                        st.rerun()
                                    except (BookServiceError, PermissionDeniedError) as exc:
                                        st.error(str(exc))

                st.markdown("##### Physical Copies Inventory")
                copies = detail["copies"]
                if copies:
                    copies_df = pd.DataFrame(copies).rename(
                        columns={
                            "accession_no": "Accession No.",
                            "shelf_location": "Shelf Location",
                            "status": "Status",
                            "condition": "Condition",
                            "acquired_date": "Acquired",
                            "loan_count": "Historical Loans",
                            "notes": "Notes",
                        }
                    )
                    st.dataframe(
                        copies_df.drop(columns=["id"], errors="ignore"),
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.warning("No physical copies registered for this title.")

                if actor.is_librarian:
                    cp1, cp2 = st.columns(2, gap="large")
                    with cp1:
                        with st.form(f"add_copy_{book_id}", clear_on_submit=True):
                            st.markdown("**Add Physical Copy**")
                            suggested_no = f"BW-{detail['category_code']}-{str(detail['book_code']).split('-')[-1]}-C{len(copies) + 1}"
                            acc_no = st.text_input("Unique Accession Number", value=suggested_no)
                            shelf = st.text_input("Shelf Location", value=str(detail["shelf_location"]))
                            cond = st.selectbox("Condition", ["New", "Good", "Fair"])
                            notes = st.text_input("Notes (optional)")
                            if st.form_submit_button("Add Copy", type="primary"):
                                try:
                                    res = add_physical_copy(
                                        engine, actor, book_id,
                                        accession_no=acc_no, shelf_location=shelf, condition=cond, notes=notes,
                                    )
                                    st.success(f"Added physical copy **{res['accession_no']}**.")
                                    st.rerun()
                                except (BookServiceError, PermissionDeniedError) as exc:
                                    st.error(str(exc))

                    with cp2:
                        with st.form(f"archive_copy_{book_id}"):
                            st.markdown("**Archive / Restore Copy (preserves history)**")
                            copy_opts = {
                                f"{c['accession_no']} — {c['status']} ({c['loan_count']} loans)": int(c["id"])
                                for c in copies
                            }
                            if copy_opts:
                                sel_copy_lbl = st.selectbox("Select Copy", list(copy_opts.keys()))
                                new_st = st.selectbox(
                                    "New Status",
                                    [COPY_ARCHIVED, COPY_AVAILABLE],
                                    format_func=lambda x: "Archived (Withdrawn)" if x == COPY_ARCHIVED else "Available",
                                )
                                reason = st.text_input("Reason / Note", placeholder="e.g. Damaged spine, withdrawn from circulation")
                                if st.form_submit_button("Update Copy Status"):
                                    try:
                                        update_copy_status(engine, actor, copy_opts[sel_copy_lbl], new_st, notes=reason)
                                        st.success("Copy status updated safely; borrowing history preserved.")
                                        st.rerun()
                                    except (BookServiceError, PermissionDeniedError) as exc:
                                        st.error(str(exc))
                            else:
                                st.caption("No copies available to modify.")

                # Compact visual status legend
                st.markdown(
                    f"<div style='margin-top:0.5rem;display:flex;gap:0.4rem;flex-wrap:wrap;'>"
                    f"{render_status_pill('available')} {render_status_pill('issued')} "
                    f"{render_status_pill('reserved')} {render_status_pill('archived')}</div>",
                    unsafe_allow_html=True,
                )

    # TAB 3: Add Book Title (Librarian only)
    if actor.is_librarian:
        with tabs[2]:
            st.markdown("##### Add New Book Title & Initial Physical Copies")
            st.caption("ISBN is intentionally optional — do not invent real ISBNs for demonstration records.")
            with st.form("add_book_form", clear_on_submit=True):
                c1, c2 = st.columns(2)
                with c1:
                    title = st.text_input("Book Title *")
                    author = st.text_input("Author(s) *")
                    cat_name = st.selectbox("Category *", [str(c["name"]) for c in categories])
                    year = st.number_input("Publication Year *", 1450, 2100, 2025)
                with c2:
                    publisher = st.text_input("Publisher", value="Academic Press Demo")
                    language = st.text_input("Language", value="English")
                    shelf = st.text_input("Shelf Location *", value="Zone A1 • Rack 4 • Shelf 2")
                    init_copies = st.number_input("Initial Physical Copies *", min_value=1, max_value=20, value=2)
                isbn = st.text_input("ISBN (leave blank if unverified/demo)")
                keywords = st.text_input("Keywords / Tags (helps TF-IDF AI recommendations)", placeholder="e.g. python distributed-systems architecture testing")
                description = st.text_area("Book Description *", height=110)

                submitted = st.form_submit_button("Add Book to Catalog", type="primary")
                if submitted:
                    try:
                        created = create_book(
                            engine,
                            actor,
                            title=title,
                            author=author,
                            category_id=cat_id_by_name[cat_name],
                            description=description,
                            publication_year=int(year),
                            shelf_location=shelf,
                            language=language,
                            publisher=publisher,
                            isbn=isbn or None,
                            keywords=keywords,
                            initial_copies=int(init_copies),
                        )
                        st.success(
                            f"Added **{created['title']}** (`{created['book_code']}`) with copies: "
                            f"{', '.join(created['accessions'])}."
                        )
                    except (BookServiceError, PermissionDeniedError) as exc:
                        st.error(str(exc))
