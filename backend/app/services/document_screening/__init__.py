from .pipeline import DocumentScreeningPipeline

try:
    from .automated_pipeline import (
        AutomatedDocumentAuthenticityPipeline,
        consolidate_evidence_and_decide,
    )
except ImportError:
    AutomatedDocumentAuthenticityPipeline = None  # type: ignore[assignment,misc]
    consolidate_evidence_and_decide = None  # type: ignore[assignment]

__all__ = [
    "DocumentScreeningPipeline",
    "AutomatedDocumentAuthenticityPipeline",
    "consolidate_evidence_and_decide",
]
