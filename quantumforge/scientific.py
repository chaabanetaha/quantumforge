from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Iterable


class ResultClassification(str, Enum):
    """Scientific origin of a result.

    The labels are intentionally explicit so teaching outputs, calibrated
    models, backend calculations, and external reference values cannot be
    silently mixed in the same table or publication claim.
    """

    TEACHING_MODEL = "teaching_model"
    BACKEND_CALCULATION = "backend_calculation"
    CALIBRATED_MODEL = "calibrated_model"
    LITERATURE_REFERENCE = "literature_reference"
    EXPERIMENTAL_REFERENCE = "experimental_reference"
    UNCONVERGED_PILOT = "unconverged_pilot"
    VALIDATED_RESULT = "validated_result"


class ValidationState(str, Enum):
    DEMONSTRATION = "demonstration"
    PILOT = "pilot"
    NUMERICALLY_CONVERGED = "numerically_converged"
    SCIENTIFICALLY_VALIDATED = "scientifically_validated"
    PUBLICATION_READY = "publication_ready"


class ReviewStatus(str, Enum):
    NOT_REQUIRED = "not_required"
    REQUIRED = "required"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass(slots=True)
class ScientificRecord:
    classification: ResultClassification = ResultClassification.TEACHING_MODEL
    validation_state: ValidationState = ValidationState.DEMONSTRATION
    review_status: ReviewStatus = ReviewStatus.NOT_REQUIRED
    computed: bool = True
    converged: bool | None = None
    calibrated: bool = False
    limitations: list[str] = field(default_factory=list)
    review_gates: list[str] = field(default_factory=list)
    references: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["classification"] = self.classification.value
        payload["validation_state"] = self.validation_state.value
        payload["review_status"] = self.review_status.value
        payload["publication_ready"] = self.publication_ready
        return payload

    @property
    def publication_ready(self) -> bool:
        return (
            self.validation_state == ValidationState.PUBLICATION_READY
            and self.review_status in {ReviewStatus.NOT_REQUIRED, ReviewStatus.APPROVED}
            and not self.review_gates
            and self.converged is True
        )

    def validate(self) -> list[str]:
        problems: list[str] = []
        if self.classification == ResultClassification.VALIDATED_RESULT and self.converged is not True:
            problems.append("A validated result must explicitly record converged=True.")
        if self.validation_state == ValidationState.PUBLICATION_READY and not self.publication_ready:
            problems.append(
                "Publication-ready status requires numerical convergence, no unresolved review gates, and an approved or unnecessary review."
            )
        if self.calibrated and self.classification not in {
            ResultClassification.CALIBRATED_MODEL,
            ResultClassification.UNCONVERGED_PILOT,
        }:
            problems.append("Calibrated outputs must be labelled calibrated_model or unconverged_pilot.")
        if self.review_gates and self.review_status == ReviewStatus.NOT_REQUIRED:
            problems.append("Review gates exist but review_status is not 'required'.")
        return problems

    @classmethod
    def teaching(cls, limitations: Iterable[str] = ()) -> "ScientificRecord":
        return cls(
            classification=ResultClassification.TEACHING_MODEL,
            validation_state=ValidationState.DEMONSTRATION,
            review_status=ReviewStatus.NOT_REQUIRED,
            computed=True,
            converged=None,
            limitations=list(limitations),
        )

    @classmethod
    def pilot(
        cls,
        *,
        limitations: Iterable[str] = (),
        review_gates: Iterable[str] = (),
    ) -> "ScientificRecord":
        gates = list(review_gates)
        return cls(
            classification=ResultClassification.UNCONVERGED_PILOT,
            validation_state=ValidationState.PILOT,
            review_status=ReviewStatus.REQUIRED if gates else ReviewStatus.NOT_REQUIRED,
            computed=True,
            converged=False,
            limitations=list(limitations),
            review_gates=gates,
        )


def record_from_mapping(payload: dict[str, Any] | None) -> ScientificRecord:
    if not payload:
        return ScientificRecord.teaching()
    return ScientificRecord(
        classification=ResultClassification(payload.get("classification", ResultClassification.TEACHING_MODEL.value)),
        validation_state=ValidationState(payload.get("validation_state", ValidationState.DEMONSTRATION.value)),
        review_status=ReviewStatus(payload.get("review_status", ReviewStatus.NOT_REQUIRED.value)),
        computed=bool(payload.get("computed", True)),
        converged=payload.get("converged"),
        calibrated=bool(payload.get("calibrated", False)),
        limitations=[str(item) for item in payload.get("limitations", [])],
        review_gates=[str(item) for item in payload.get("review_gates", [])],
        references=[str(item) for item in payload.get("references", [])],
        evidence=[str(item) for item in payload.get("evidence", [])],
    )
