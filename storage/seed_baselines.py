from sqlalchemy.orm import Session
from storage.models import HistoricalBaseline


def seed_initial_baselines(db: Session) -> None:
    if db.query(HistoricalBaseline).count() > 0:
        return

    samples = [
        HistoricalBaseline(
            target_url="https://example.com",
            avg_load_ms=420.0,
            avg_dom_nodes=48,
            known_issue_summary="Hero CTA button overlaps navigation bar on narrow viewports.",
            past_fix_patch="/* Fix overlap */ .nav-header { position: sticky; z-index: 50; } .hero-cta { margin-top: 2rem; }",
        ),
        HistoricalBaseline(
            target_url="https://httpbin.org",
            avg_load_ms=650.0,
            avg_dom_nodes=35,
            known_issue_summary="Unbounded text container causes horizontal overflow and clipped typography.",
            past_fix_patch="/* Prevent overflow */ body, main { max-width: 100%; overflow-x: hidden; word-wrap: break-word; }",
        ),
        HistoricalBaseline(
            target_url="default",
            avg_load_ms=850.0,
            avg_dom_nodes=320,
            known_issue_summary="Broken image asset or stalled async spinner leaves blank rectangular region.",
            past_fix_patch="/* Fallback & timeout */ img { min-height: 48px; background: #f3f4f6; } .spinner { animation-iteration-count: 10; }",
        ),
    ]
    db.add_all(samples)
    db.commit()
