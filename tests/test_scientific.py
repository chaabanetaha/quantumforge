from quantumforge.models import MethodResult
from quantumforge.scientific import (
    ResultClassification,
    ReviewStatus,
    ScientificRecord,
    ValidationState,
)


def test_method_results_are_explicitly_teaching_by_default():
    result = MethodResult(method="demo", title="Demo", summary={}, data={}).to_dict()
    assert result["scientific"]["classification"] == "teaching_model"
    assert result["scientific"]["publication_ready"] is False


def test_publication_ready_requires_convergence_and_review_resolution():
    record = ScientificRecord(
        classification=ResultClassification.VALIDATED_RESULT,
        validation_state=ValidationState.PUBLICATION_READY,
        review_status=ReviewStatus.APPROVED,
        converged=True,
    )
    assert record.publication_ready is True
    assert record.validate() == []


def test_calibrated_result_cannot_be_mislabeled():
    record = ScientificRecord(
        classification=ResultClassification.VALIDATED_RESULT,
        validation_state=ValidationState.NUMERICALLY_CONVERGED,
        converged=True,
        calibrated=True,
    )
    assert any("Calibrated" in item for item in record.validate())
