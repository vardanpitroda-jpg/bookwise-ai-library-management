"""Application configuration, library policy constants, and paths."""

from __future__ import annotations

from pathlib import Path

APP_NAME = "BOOKWISE AI"
APP_SUBTITLE = "Smart Library Management & Personalized Book Discovery"
APP_VERSION = "1.0.0"

ROOT_DIR = Path(__file__).resolve().parent.parent
CATALOG_CSV_PATH = ROOT_DIR / "library_recommendation_dataset.csv"
INTERACTIONS_CSV_PATH = ROOT_DIR / "member_interactions_dataset.csv"
SCREENSHOTS_DIR = ROOT_DIR / "docs" / "screenshots"

# Configurable library circulation policy (clearly displayed in UI)
LOAN_PERIOD_DAYS = 14
MAX_ACTIVE_LOANS_PER_MEMBER = 4
MAX_ACTIVE_RESERVATIONS_PER_MEMBER = 3
DAILY_OVERDUE_FINE_INR = 10.0  # Academic demo ledger only (not real payment)
FINE_CURRENCY_SYMBOL = "₹"
RESERVATION_HOLD_DAYS = 3

# Role constants
ROLE_LIBRARIAN = "librarian"
ROLE_STUDENT = "student"

ROLE_LABELS = {
    ROLE_LIBRARIAN: "Demo Librarian",
    ROLE_STUDENT: "Demo Student",
}

# Design tokens (Premium Light Mode)
COLORS = {
    "bg": "#F8F9FC",
    "card": "#FFFFFF",
    "navy": "#1E3A5F",
    "teal": "#0F766E",
    "teal_light": "#CCFBF1",
    "text": "#1E293B",
    "muted": "#64748B",
    "border": "#E2E8F0",
    "success": "#16A34A",
    "success_bg": "#DCFCE7",
    "warning": "#D97706",
    "warning_bg": "#FEF3C7",
    "error": "#DC2626",
    "error_bg": "#FEE2E2",
    "info": "#2563EB",
    "info_bg": "#DBEAFE",
}

# Copy statuses
COPY_AVAILABLE = "available"
COPY_ISSUED = "issued"
COPY_RESERVED = "reserved"
COPY_ARCHIVED = "archived"

COPY_STATUSES = (COPY_AVAILABLE, COPY_ISSUED, COPY_RESERVED, COPY_ARCHIVED)

# Loan statuses
LOAN_ACTIVE = "active"
LOAN_RETURNED = "returned"

# Reservation statuses
RES_WAITING = "waiting"
RES_READY = "ready_for_pickup"
RES_FULFILLED = "fulfilled"
RES_CANCELLED = "cancelled"
RES_EXPIRED = "expired"

ACTIVE_RES_STATUSES = (RES_WAITING, RES_READY)

# Member statuses
MEMBER_ACTIVE = "active"
MEMBER_INACTIVE = "inactive"
MEMBER_SUSPENDED = "suspended"

# Departments & academic years
DEPARTMENTS = [
    "Computer Science",
    "Data Science & AI",
    "Electronics & Comm.",
    "Mechanical Engg.",
    "Mathematics",
    "Physics",
    "Economics & Business",
    "Psychology",
]

ACADEMIC_YEARS = ["1st Year", "2nd Year", "3rd Year", "4th Year", "Postgraduate"]

# Session DB isolation settings
SESSION_DB_TTL_HOURS = 6
DEFAULT_DEMO_STUDENT_CODE = "MEM-0001"
