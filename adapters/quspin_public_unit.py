"""Neutral protocol and completeness checks for QuSpin AD unit evaluation.

This module deliberately contains no Candidate import, release number, public
surface inventory, or numerical expected value.  A versioned public-surface
contract supplies the operation denominator and an explicitly registered thin
adapter supplies calls to one immutable Candidate artifact.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from typing import Any, Callable, Mapping, Protocol, Sequence


DERIVATIVE_PRODUCTS = frozenset({"jvp", "vjp", "gradient"})
STRUCTURAL_PROTOCOL_SUFFIXES = (
    ".protocol.value",
    ".protocol.all-coordinates-five-steps",
    ".protocol.mixed-jvp-five-steps",
    ".protocol.vjp-all-coordinates-five-steps",
    ".protocol.gradient-all-coordinates-five-steps",
    ".protocol.jit-value",
    ".protocol.jit-jvp",
    ".protocol.jit-vjp",
    ".protocol.jit-gradient",
    ".protocol.active-coordinate-partition",
)
LEDGER_KINDS = frozenset(
    {
        "operation-value",
        "valid-domain",
        "error-boundary",
        "stratum",
        "active-input-product",
        "jit-product",
    }
)
OUTCOME_DIMENSIONS = (
    "scientific_numerical",
    "public_interface_validation",
)
SUPPLEMENTAL_CHECK_KINDS = frozenset(
    {
        "finite-difference-stability",
        "reference-call-accounting",
        "evaluator-case-check",
        "helper-protocol-member",
    }
)


class ContractError(ValueError):
    """Raised when a public-surface contract or result ledger is incomplete."""


@dataclass(frozen=True)
class OperatorFamilyHandle:
    """Candidate-neutral view of an affine operator family.

    ``native`` is passed back only to the adapter that created the handle.  The
    remaining fields are public metadata that scientific cases may inspect
    without depending on a Candidate object's concrete Python layout.
    """

    native: Any = field(repr=False, compare=False)
    terms: Any = field(repr=False, compare=False)
    constant: Any = field(repr=False, compare=False)
    names: tuple[str, ...]
    dimension: int
    n_parameters: int


class QuSpinPublicUnitAdapter(Protocol):
    """Public-only operation protocol consumed by the neutral scientific cases."""

    @classmethod
    def public_names(cls) -> tuple[str, ...]: ...

    def version(self) -> str: ...
    def distribution_version(self) -> str: ...
    def operator_family(self, terms: Any, constant: Any = None, names: Any = None) -> OperatorFamilyHandle: ...
    def matrix(self, family: OperatorFamilyHandle, coefficients: Any) -> Any: ...
    def family_pytree(self, family: OperatorFamilyHandle) -> Any: ...
    def matrix_from_family_pytree(self, family: Any, coefficients: Any) -> Any: ...
    def matvec(self, family: OperatorFamilyHandle, coefficients: Any, state: Any) -> Any: ...
    def from_quspin(self, operator: Any, parameter_names: Any = None, constant: Any = None) -> OperatorFamilyHandle: ...
    def eigensystem(self, matrix: Any) -> Any: ...
    def expectation(self, state: Any, operator: Any) -> Any: ...
    def variance(self, state: Any, operator: Any) -> Any: ...
    def fidelity(self, state: Any, target: Any) -> Any: ...
    def reduced_density_matrix(self, state: Any, subsystem: Any, dimensions: Any) -> Any: ...
    def entanglement_entropy(self, state: Any, subsystem: Any, dimensions: Any, *, truncation_eps: Any = ...) -> Any: ...
    def thermal_expectation(self, matrix: Any, operator: Any, beta: Any) -> Any: ...
    def evolve(self, matrix: Any, state: Any, times: Any) -> Any: ...
    def piecewise_evolve(self, family: OperatorFamilyHandle, controls: Any, state: Any, durations: Any, *, return_trajectory: bool = ...) -> Any: ...
    def lindblad_evolve(self, family: OperatorFamilyHandle, controls: Any, density_matrix: Any, durations: Any, *, jump_operators: Any = ..., rates: Any = ..., return_trajectory: bool = ...) -> Any: ...
    def call_counts(self) -> dict[str, int]: ...
    def artifact_execution_identity(self) -> dict[str, Any]: ...


AdapterFactory = Callable[..., QuSpinPublicUnitAdapter]
_ADAPTER_REGISTRY: dict[str, tuple[tuple[str, ...], AdapterFactory]] = {}


def register_adapter(
    adapter_id: str,
    operation_names: Sequence[str],
    factory: AdapterFactory,
) -> None:
    """Register one explicit public adapter without importing a Candidate."""

    if not adapter_id or not isinstance(adapter_id, str):
        raise ContractError("adapter_id must be a nonempty string")
    names = tuple(operation_names)
    if not names or len(names) != len(set(names)):
        raise ContractError("registered adapter operations must be nonempty and unique")
    existing = _ADAPTER_REGISTRY.get(adapter_id)
    registration = (names, factory)
    if existing is not None and existing != registration:
        raise ContractError(f"adapter id is already registered: {adapter_id}")
    _ADAPTER_REGISTRY[adapter_id] = registration


def build_adapter(
    adapter_id: str,
    required_operation_names: Sequence[str],
    **factory_arguments: Any,
) -> QuSpinPublicUnitAdapter:
    """Construct a registered adapter and enforce the contract mapping exactly."""

    try:
        registered_names, factory = _ADAPTER_REGISTRY[adapter_id]
    except KeyError as exc:
        raise ContractError(f"adapter is not registered: {adapter_id}") from exc
    required = tuple(required_operation_names)
    if registered_names != required:
        raise ContractError(
            "registered adapter operation mapping differs from the supplied contract"
        )
    adapter = factory(**factory_arguments)
    if tuple(adapter.public_names()) != required:
        raise ContractError("constructed adapter reports a different operation mapping")
    return adapter


def validate_contract_against_schema(
    contract: Mapping[str, Any], schema: Mapping[str, Any]
) -> None:
    """Apply the actual Draft 2020-12 schema; do not merely hash the schema file."""

    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:  # pragma: no cover - formal environment failure
        raise ContractError(
            "jsonschema is required for a formal contract validation"
        ) from exc
    errors = sorted(
        Draft202012Validator(schema).iter_errors(contract),
        key=lambda error: tuple(str(item) for item in error.absolute_path),
    )
    if errors:
        rendered = "; ".join(
            f"{list(error.absolute_path)}: {error.message}" for error in errors[:8]
        )
        raise ContractError(f"contract does not satisfy its JSON Schema: {rendered}")


def _expected_ledger_targets(interface: Mapping[str, Any]) -> set[tuple[str, str]]:
    expected: set[tuple[str, str]] = {("operation-value", "value")}
    expected.update(
        ("valid-domain", f"valid_domain:{index}")
        for index in range(len(interface["valid_domain"]))
    )
    expected.update(
        ("error-boundary", f"error_boundary:{index}")
        for index in range(len(interface["error_boundaries"]))
    )
    expected.update(
        ("stratum", f"stratum:{item['id']}") for item in interface["case_strata"]
    )
    for item in interface["inputs"]:
        if item.get("role") != "active":
            continue
        for product in item.get("products", ()):
            expected.add(
                ("active-input-product", f"active_input:{item['name']}:{product}")
            )
    if interface["jit_contract"] == "required":
        for product in interface["declared_products"]:
            expected.add(("jit-product", f"jit:{product}"))
    return expected


def validate_contract(contract: Mapping[str, Any]) -> dict[str, Any]:
    """Validate scope consistency and the exact required-evidence ledger."""

    if contract.get("schema_version") != "quspin-ad-public-operations-v1":
        raise ContractError("unexpected contract schema_version")
    if contract.get("contract_id") != "QUSPIN-AD-OPERATIONS-V1":
        raise ContractError("unexpected contract_id")
    authority = contract.get("scope_authority")
    if not isinstance(authority, Mapping):
        raise ContractError("scope_authority must distinguish the release-specific denominator")
    if authority.get("denominator_kind") != "candidate-documented-public-surface":
        raise ContractError("the 15-operation denominator must be labelled Candidate-specific")
    if authority.get("mathematical_references_candidate_independent") is not True:
        raise ContractError("mathematical references must be explicitly Candidate-independent")
    if authority.get("future_candidate_requires_new_inventory") is not True:
        raise ContractError("future Candidates must require a fresh public-surface inventory")
    readiness = contract.get("readiness")
    if not isinstance(readiness, Mapping):
        raise ContractError("contract readiness state is required")
    if readiness.get("status") not in {"pending_calibration", "calibrated"}:
        raise ContractError("unknown contract readiness state")
    if readiness.get("candidate_accessed") is not False:
        raise ContractError("Candidate-independent calibration must not access a Candidate")
    if readiness["status"] == "pending_calibration" and readiness.get(
        "calibration_receipt"
    ) is not None:
        raise ContractError("pending calibration cannot bind a completed receipt")
    blockers = readiness.get("blocking_requirements")
    if not isinstance(blockers, list):
        raise ContractError("calibration blocking_requirements must be a list")
    if readiness["status"] == "pending_calibration" and not blockers:
        raise ContractError("pending calibration must state unresolved requirements")
    if readiness["status"] == "calibrated" and not isinstance(
        readiness.get("calibration_receipt"), Mapping
    ):
        raise ContractError("calibrated status requires a calibration receipt")
    if readiness["status"] == "calibrated" and blockers:
        raise ContractError("calibrated status cannot retain unresolved requirements")

    coverage = contract.get("coverage")
    interfaces = contract.get("interfaces")
    if not isinstance(coverage, Mapping) or not isinstance(interfaces, list):
        raise ContractError("coverage and interfaces must be present")
    denominator = coverage.get("operation_denominator")
    numerator = coverage.get("mapped_numerator")
    names = coverage.get("operation_names")
    if not isinstance(denominator, int) or denominator <= 0:
        raise ContractError("operation denominator must be a positive integer")
    if numerator != denominator:
        raise ContractError("mapped numerator must equal the frozen denominator")
    if not isinstance(names, list) or len(names) != denominator or len(set(names)) != denominator:
        raise ContractError("coverage.operation_names must exactly realize the denominator")
    if len(interfaces) != denominator:
        raise ContractError("interface count differs from the operation denominator")
    if [item.get("name") for item in interfaces] != names:
        raise ContractError("interfaces do not cover operation_names in order")

    interface_ids = [item.get("interface_id") for item in interfaces]
    if len(set(interface_ids)) != denominator:
        raise ContractError("interface_id values must be unique")
    all_case_ids: list[str] = []
    all_requirement_ids: list[str] = []
    all_evidence_check_ids: set[str] = set()
    required_evidence_by_case_id: dict[str, set[str]] = {}
    requirement_count = 0
    for interface in interfaces:
        name = interface.get("name", "<unnamed>")
        for required in (
            "declared_products",
            "valid_domain",
            "error_boundaries",
            "case_strata",
            "independent_references",
            "evaluator_case_ids",
            "execution_ledger",
        ):
            value = interface.get(required)
            if not isinstance(value, list) or not value:
                raise ContractError(f"{name} lacks nonempty {required}")
        inputs = interface.get("inputs")
        if not isinstance(inputs, list):
            raise ContractError(f"{name} inputs must be a list")
        case_ids = interface["evaluator_case_ids"]
        all_case_ids.extend(case_ids)
        if len(case_ids) != 1:
            raise ContractError(f"{name} must bind exactly one aggregate case")
        active = [item for item in inputs if item.get("role") == "active"]
        declared = set(interface["declared_products"])
        if active and not (declared & DERIVATIVE_PRODUCTS):
            raise ContractError(f"{name} has active inputs but no derivative")
        for item in active:
            products = set(item.get("products", ()))
            if not products:
                raise ContractError(f"{name} active input {item.get('name')} has no products")
            if not products <= declared:
                raise ContractError(f"{name} active-input products exceed operation products")
            if not (products & DERIVATIVE_PRODUCTS):
                raise ContractError(
                    f"{name} active input {item.get('name')} lacks a derivative product"
                )

        observed_targets: set[tuple[str, str]] = set()
        for row in interface["execution_ledger"]:
            if not isinstance(row, Mapping):
                raise ContractError(f"{name} execution-ledger row must be an object")
            requirement_id = row.get("requirement_id")
            kind = row.get("requirement_kind")
            target = row.get("target")
            case_id = row.get("case_id")
            evidence = row.get("evidence_check_ids")
            if not isinstance(requirement_id, str) or not requirement_id:
                raise ContractError(f"{name} has an invalid requirement_id")
            if kind not in LEDGER_KINDS or not isinstance(target, str):
                raise ContractError(f"{name} has an invalid ledger kind or target")
            if case_id not in case_ids:
                raise ContractError(f"{name} ledger row names an undeclared case")
            if not isinstance(evidence, list) or not evidence or len(evidence) != len(set(evidence)):
                raise ContractError(f"{requirement_id} needs unique evidence_check_ids")
            observed_targets.add((kind, target))
            all_requirement_ids.append(requirement_id)
            all_evidence_check_ids.update(evidence)
            required_evidence_by_case_id.setdefault(case_id, set()).update(evidence)
            requirement_count += 1
        expected_targets = _expected_ledger_targets(interface)
        if observed_targets != expected_targets:
            missing = sorted(expected_targets - observed_targets)
            extra = sorted(observed_targets - expected_targets)
            raise ContractError(f"{name} execution-ledger mismatch: missing={missing}, extra={extra}")

    if len(all_case_ids) != len(set(all_case_ids)) or len(all_case_ids) != denominator:
        raise ContractError("aggregate case identifiers must be globally unique and complete")
    if len(all_requirement_ids) != len(set(all_requirement_ids)):
        raise ContractError("execution-ledger requirement identifiers must be globally unique")
    if coverage.get("execution_requirement_denominator") != requirement_count:
        raise ContractError("coverage execution-requirement denominator is stale")
    if coverage.get("required_evidence_check_denominator") != len(all_evidence_check_ids):
        raise ContractError("coverage required-evidence-check denominator is stale")
    if sum(len(items) for items in required_evidence_by_case_id.values()) != len(
        all_evidence_check_ids
    ):
        raise ContractError(
            "each execution-ledger evidence check identifier must belong to one case"
        )

    jit_declared = set(contract["numerical_policy"]["jit_required_for"])
    jit_from_interfaces = {
        item["name"] for item in interfaces if item["jit_contract"] == "required"
    }
    if jit_declared != jit_from_interfaces:
        raise ContractError("JIT operation list differs from per-interface declarations")
    steps = contract["numerical_policy"].get("finite_difference_steps")
    if not isinstance(steps, list) or len(steps) < 5:
        raise ContractError("at least five frozen finite-difference steps are required")
    if any(not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0 for value in steps):
        raise ContractError("finite-difference steps must be positive numbers")
    if any(left <= right for left, right in zip(steps, steps[1:])):
        raise ContractError("finite-difference steps must be strictly decreasing")

    structural_members_by_case: dict[str, set[str]] = {
        case_id: set() for case_id in all_case_ids
    }
    structural_member_owner: dict[str, str] = {}
    for case_id, anchor_ids in required_evidence_by_case_id.items():
        for check_id in anchor_ids:
            if not check_id.endswith(STRUCTURAL_PROTOCOL_SUFFIXES):
                continue
            members = _expected_structural_member_ids(check_id, len(steps))
            if members is None:
                continue
            for member_id in members:
                if member_id in all_evidence_check_ids:
                    raise ContractError(
                        f"structural member collides with a ledger anchor: {member_id}"
                    )
                if member_id in structural_member_owner:
                    raise ContractError(
                        f"structural member is generated more than once: {member_id}"
                    )
                structural_member_owner[member_id] = check_id
                structural_members_by_case[case_id].add(member_id)

    manifest = contract.get("formal_result_manifest")
    manifest_fields = {
        "denominator_definition",
        "formal_check_denominator",
        "ledger_anchor_check_count",
        "structural_member_check_count",
        "supplemental_check_count",
        "structural_expansion_policy",
        "early_termination_policy",
        "supplemental_checks",
    }
    if not isinstance(manifest, Mapping) or set(manifest) != manifest_fields:
        raise ContractError("formal-result check manifest is missing or malformed")
    for field in (
        "denominator_definition",
        "structural_expansion_policy",
        "early_termination_policy",
    ):
        value = manifest.get(field)
        if not isinstance(value, str) or len(value.strip()) < 80:
            raise ContractError(f"formal-result manifest {field} is incomplete")

    supplemental_rows = manifest.get("supplemental_checks")
    if not isinstance(supplemental_rows, list):
        raise ContractError("formal-result supplemental checks must be a list")
    supplemental_by_case: dict[str, set[str]] = {
        case_id: set() for case_id in all_case_ids
    }
    supplemental_ids: set[str] = set()
    supplemental_pairs: set[tuple[str, str]] = set()
    for index, row in enumerate(supplemental_rows):
        if not isinstance(row, Mapping) or set(row) != {"case_id", "check_id", "kind"}:
            raise ContractError(f"supplemental check row {index} is malformed")
        case_id = row.get("case_id")
        check_id = row.get("check_id")
        kind = row.get("kind")
        if case_id not in required_evidence_by_case_id:
            raise ContractError(f"supplemental check row {index} has an unknown case_id")
        if not isinstance(check_id, str) or not check_id:
            raise ContractError(f"supplemental check row {index} has an invalid check_id")
        if kind not in SUPPLEMENTAL_CHECK_KINDS:
            raise ContractError(f"supplemental check {check_id} has an invalid kind")
        pair = (case_id, check_id)
        if pair in supplemental_pairs or check_id in supplemental_ids:
            raise ContractError(f"supplemental check identifier is repeated: {check_id}")
        if check_id in all_evidence_check_ids or check_id in structural_member_owner:
            raise ContractError(
                f"supplemental check collides with an anchor or member: {check_id}"
            )
        supplemental_pairs.add(pair)
        supplemental_ids.add(check_id)
        supplemental_by_case[case_id].add(check_id)

    anchor_count = len(all_evidence_check_ids)
    structural_member_count = sum(
        len(items) for items in structural_members_by_case.values()
    )
    supplemental_count = len(supplemental_pairs)
    expected_formal_by_case = {
        case_id: (
            set(required_evidence_by_case_id[case_id])
            | structural_members_by_case[case_id]
            | supplemental_by_case[case_id]
        )
        for case_id in all_case_ids
    }
    expected_formal_pairs = {
        (case_id, check_id)
        for case_id, check_ids in expected_formal_by_case.items()
        for check_id in check_ids
    }
    expected_formal_ids = {check_id for _, check_id in expected_formal_pairs}
    formal_check_count = len(expected_formal_pairs)
    if len(expected_formal_ids) != formal_check_count:
        raise ContractError("formal-result check identifiers must be globally unique")
    expected_manifest_counts = {
        "ledger_anchor_check_count": anchor_count,
        "structural_member_check_count": structural_member_count,
        "supplemental_check_count": supplemental_count,
        "formal_check_denominator": formal_check_count,
    }
    for field, expected in expected_manifest_counts.items():
        observed = manifest.get(field)
        if not isinstance(observed, int) or isinstance(observed, bool) or observed != expected:
            raise ContractError(
                f"formal-result manifest {field} is stale: expected {expected}, found {observed}"
            )

    classification = contract.get("outcome_dimension_classification")
    if not isinstance(classification, Mapping):
        raise ContractError("outcome-dimension classification is required")
    if set(classification) != {"policy", "allowed_dimensions", "check_classifications"}:
        raise ContractError("outcome-dimension classification has unexpected fields")
    policy = classification.get("policy")
    if not isinstance(policy, str) or len(policy.strip()) < 80:
        raise ContractError("outcome-dimension classification policy is incomplete")
    allowed_dimensions = classification.get("allowed_dimensions")
    if allowed_dimensions != list(OUTCOME_DIMENSIONS):
        raise ContractError("outcome-dimension names or order differ from the contract")
    classification_rows = classification.get("check_classifications")
    if not isinstance(classification_rows, list):
        raise ContractError("outcome-dimension check classifications must be a list")
    if len(classification_rows) != formal_check_count:
        raise ContractError(
            "every planned formal-result check must have exactly one classification row"
        )

    classification_by_pair: dict[tuple[str, str], tuple[str, ...]] = {}
    classified_ids: set[str] = set()
    for index, row in enumerate(classification_rows):
        if not isinstance(row, Mapping) or set(row) != {"case_id", "check_id", "dimensions"}:
            raise ContractError(
                f"outcome-dimension classification row {index} is malformed"
            )
        case_id = row.get("case_id")
        check_id = row.get("check_id")
        dimensions = row.get("dimensions")
        if case_id not in required_evidence_by_case_id:
            raise ContractError(
                f"outcome-dimension classification row {index} has an unknown case_id"
            )
        if not isinstance(check_id, str) or not check_id:
            raise ContractError(
                f"outcome-dimension classification row {index} has an invalid check_id"
            )
        pair = (case_id, check_id)
        if pair in classification_by_pair or check_id in classified_ids:
            raise ContractError(
                f"outcome-dimension classification repeats check_id: {check_id}"
            )
        if (
            not isinstance(dimensions, list)
            or not dimensions
            or len(dimensions) != len(set(dimensions))
            or any(dimension not in OUTCOME_DIMENSIONS for dimension in dimensions)
        ):
            raise ContractError(
                f"outcome-dimension classification for {check_id} is invalid"
            )
        classification_by_pair[pair] = tuple(dimensions)
        classified_ids.add(check_id)

    classified_pairs = set(classification_by_pair)
    missing_classifications = sorted(expected_formal_pairs - classified_pairs)
    unknown_classifications = sorted(classified_pairs - expected_formal_pairs)
    if missing_classifications or unknown_classifications:
        raise ContractError(
            "outcome-dimension classification does not match the formal-result manifest: "
            f"missing={missing_classifications}, unknown={unknown_classifications}"
        )

    ledger_digest = hashlib.sha256(
        json.dumps(
            [row for interface in interfaces for row in interface["execution_ledger"]],
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    classification_digest = hashlib.sha256(
        json.dumps(
            classification,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    manifest_digest = hashlib.sha256(
        json.dumps(
            manifest,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    return {
        "operation_denominator": denominator,
        "covered_numerator": numerator,
        "operation_names": list(names),
        "case_ids": all_case_ids,
        "jit_operations": sorted(jit_declared),
        "finite_difference_step_count": len(steps),
        "execution_requirement_count": requirement_count,
        "required_evidence_count": len(all_evidence_check_ids),
        "formal_result_check_denominator": formal_check_count,
        "formal_result_ledger_anchor_check_count": anchor_count,
        "formal_result_structural_member_check_count": structural_member_count,
        "formal_result_supplemental_check_count": supplemental_count,
        "execution_ledger_sha256": ledger_digest,
        "formal_result_manifest_sha256": manifest_digest,
        "outcome_dimension_classification_sha256": classification_digest,
        "outcome_dimension_classified_check_count": len(classification_by_pair),
        "scientific_numerical_classified_check_count": sum(
            "scientific_numerical" in dimensions
            for dimensions in classification_by_pair.values()
        ),
        "public_interface_validation_classified_check_count": sum(
            "public_interface_validation" in dimensions
            for dimensions in classification_by_pair.values()
        ),
        "dual_dimension_classified_check_count": sum(
            len(dimensions) == 2 for dimensions in classification_by_pair.values()
        ),
        "scope_denominator_kind": authority["denominator_kind"],
        "readiness_status": readiness["status"],
    }


def required_evidence_by_case(contract: Mapping[str, Any]) -> dict[str, set[str]]:
    validate_contract(contract)
    result: dict[str, set[str]] = {}
    for interface in contract["interfaces"]:
        for row in interface["execution_ledger"]:
            result.setdefault(row["case_id"], set()).update(row["evidence_check_ids"])
    return result


def required_structural_protocol_ids(contract: Mapping[str, Any]) -> set[str]:
    """Return every ledger-required protocol group that needs structural proof."""

    return {
        check_id
        for check_ids in required_evidence_by_case(contract).values()
        for check_id in check_ids
        if check_id.endswith(STRUCTURAL_PROTOCOL_SUFFIXES)
    }


def _expected_structural_member_ids(
    check_id: str, finite_difference_step_count: int
) -> tuple[str, ...] | None:
    """Derive protocol members from the protocol identifier, not its report."""

    marker = ".protocol."
    if marker not in check_id:
        raise ContractError(f"structural protocol identifier is malformed: {check_id}")
    label, protocol = check_id.rsplit(marker, 1)
    if not label:
        raise ContractError(f"structural protocol identifier lacks a label: {check_id}")
    if protocol == "active-coordinate-partition":
        return None
    if protocol == "value":
        return (f"{label}.value", f"{label}.finite-value")
    step_templates = {
        "all-coordinates-five-steps": "all-coordinates.step-{index}",
        "mixed-jvp-five-steps": "mixed-jvp.step-{index}",
        "vjp-all-coordinates-five-steps": "vjp.step-{index}",
        "gradient-all-coordinates-five-steps": "gradient.step-{index}",
    }
    if protocol in step_templates:
        return tuple(
            f"{label}.{step_templates[protocol].format(index=index)}"
            for index in range(1, finite_difference_step_count + 1)
        )
    fixed = {
        "jit-value": (f"{label}.jit-value",),
        "jit-jvp": (f"{label}.jit-derivative", f"{label}.jit-jvp"),
        "jit-vjp": (f"{label}.jit-vjp",),
        "jit-gradient": (f"{label}.jit-gradient",),
    }
    try:
        return fixed[protocol]
    except KeyError as exc:
        raise ContractError(f"unknown structural protocol identifier: {check_id}") from exc


def expected_formal_checks_by_case(
    contract: Mapping[str, Any],
) -> dict[str, set[str]]:
    """Return the complete pre-Candidate formal-result check manifest by case."""

    validate_contract(contract)
    anchor_by_case: dict[str, set[str]] = {}
    for interface in contract["interfaces"]:
        for row in interface["execution_ledger"]:
            anchor_by_case.setdefault(row["case_id"], set()).update(
                row["evidence_check_ids"]
            )
    step_count = len(contract["numerical_policy"]["finite_difference_steps"])
    result = {case_id: set(check_ids) for case_id, check_ids in anchor_by_case.items()}
    for case_id, anchor_ids in anchor_by_case.items():
        for check_id in anchor_ids:
            if not check_id.endswith(STRUCTURAL_PROTOCOL_SUFFIXES):
                continue
            members = _expected_structural_member_ids(check_id, step_count)
            if members is not None:
                result[case_id].update(members)
    for row in contract["formal_result_manifest"]["supplemental_checks"]:
        result[row["case_id"]].add(row["check_id"])
    return result


def _validate_structural_member_group(
    *,
    case_id: str,
    check_id: str,
    check: Mapping[str, Any],
    checks: Mapping[str, Mapping[str, Any]],
    finite_difference_step_count: int,
) -> bool:
    """Recompute group membership, counts, completeness, and scientific outcome."""

    expected_members = _expected_structural_member_ids(
        check_id, finite_difference_step_count
    )
    if expected_members is None:
        raise ContractError(f"case {case_id} protocol {check_id} is not a member group")
    reported_members = check.get("member_check_ids")
    if (
        not isinstance(reported_members, list)
        or any(not isinstance(item, str) or not item for item in reported_members)
        or len(reported_members) != len(set(reported_members))
        or tuple(reported_members) != expected_members
    ):
        raise ContractError(
            f"case {case_id} structural member identifiers differ for {check_id}"
        )
    expected_count = len(expected_members)
    reported_expected = check.get("expected_member_count")
    reported_observed = check.get("observed_member_count")
    if (
        not isinstance(reported_expected, int)
        or isinstance(reported_expected, bool)
        or reported_expected != expected_count
    ):
        raise ContractError(
            f"case {case_id} structural member expected count differs for {check_id}"
        )
    present_members = tuple(item for item in expected_members if item in checks)
    if (
        not isinstance(reported_observed, int)
        or isinstance(reported_observed, bool)
        or reported_observed != len(present_members)
    ):
        raise ContractError(
            f"case {case_id} structural member observed count differs for {check_id}"
        )
    complete = len(present_members) == expected_count
    if check.get("structural_coverage") is not True or check.get(
        "structural_complete"
    ) is not complete:
        raise ContractError(
            f"case {case_id} has incomplete required protocol member execution: {check_id}"
        )
    expected_outcome = (
        "pass"
        if complete
        and all(checks[item].get("outcome") == "pass" for item in expected_members)
        else "fail"
    )
    if check.get("outcome") != expected_outcome:
        raise ContractError(
            f"case {case_id} structural member outcome is inconsistent for {check_id}"
        )
    if not complete:
        raise ContractError(
            f"case {case_id} has incomplete required protocol member execution: {check_id}"
        )
    return complete


def _validate_active_coordinate_partition(
    *,
    case_id: str,
    check_id: str,
    check: Mapping[str, Any],
    expected_active_names: Sequence[str],
) -> bool:
    """Recompute a positive, gap-free half-open coordinate partition.

    JSON object member order is not part of the receipt contract.  The physical
    input order is therefore reconstructed from the half-open intervals, then
    compared with the active-input order frozen by the operation contract.
    """

    blocks = check.get("active_coordinate_blocks")
    if not isinstance(blocks, Mapping) or set(blocks) != set(expected_active_names):
        raise ContractError(
            f"case {case_id} coordinate partition does not name every active input"
        )
    total = check.get("active_real_coordinates")
    if type(total) is not int or total <= 0:
        raise ContractError(
            f"case {case_id} coordinate partition has an invalid total coordinate count"
        )

    physical_blocks: list[tuple[int, int, str]] = []
    for name, bounds in blocks.items():
        if (
            not isinstance(bounds, (list, tuple))
            or len(bounds) != 2
            or any(type(item) is not int for item in bounds)
        ):
            raise ContractError(
                f"case {case_id} coordinate partition has invalid bounds for {name}"
            )
        start, stop = bounds
        if stop <= start:
            raise ContractError(
                f"case {case_id} coordinate partition overlaps, has a gap, or is empty"
            )
        physical_blocks.append((start, stop, name))

    physical_blocks.sort(key=lambda item: item[0])
    if tuple(name for _, _, name in physical_blocks) != tuple(expected_active_names):
        raise ContractError(
            f"case {case_id} coordinate partition order differs from active inputs"
        )

    cursor = 0
    for start, stop, _ in physical_blocks:
        if start != cursor:
            raise ContractError(
                f"case {case_id} coordinate partition overlaps, has a gap, or is empty"
            )
        cursor = stop
    complete = cursor == total
    if (
        check.get("structural_coverage") is not True
        or check.get("structural_complete") is not complete
        or check.get("outcome") != ("pass" if complete else "fail")
    ):
        raise ContractError(
            f"case {case_id} has incomplete required protocol coordinate partition: {check_id}"
        )
    if not complete:
        raise ContractError(
            f"case {case_id} has incomplete required protocol coordinate partition: {check_id}"
        )
    return complete


def aggregate_interface_outcomes(
    contract: Mapping[str, Any], case_results: Sequence[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """Reject missing evidence and derive operation outcomes from actual checks."""

    validate_contract(contract)
    by_case: dict[str, Mapping[str, Any]] = {}
    for result in case_results:
        case_id = result.get("case_id")
        if not isinstance(case_id, str) or not case_id:
            raise ContractError("every case result needs a nonempty case_id")
        if case_id in by_case:
            raise ContractError(f"duplicate case result {case_id}")
        checks = result.get("checks")
        if not isinstance(checks, list):
            raise ContractError(f"case {case_id} checks must be a list")
        check_ids = [check.get("check_id") for check in checks]
        if any(not isinstance(item, str) or not item for item in check_ids):
            raise ContractError(f"case {case_id} has an invalid check_id")
        if len(check_ids) != len(set(check_ids)):
            raise ContractError(f"case {case_id} has duplicate check identifiers")
        derived = "pass" if checks and all(check.get("outcome") == "pass" for check in checks) else "fail"
        if result.get("outcome") != derived:
            raise ContractError(f"case {case_id} outcome is inconsistent with its checks")
        by_case[case_id] = result

    expected_cases = {
        case_id
        for interface in contract["interfaces"]
        for case_id in interface["evaluator_case_ids"]
    }
    missing_cases = sorted(expected_cases - set(by_case))
    extra_cases = sorted(set(by_case) - expected_cases)
    if missing_cases or extra_cases:
        raise ContractError(
            f"case-result mismatch: missing={missing_cases}, extra={extra_cases}"
        )

    expected_formal = expected_formal_checks_by_case(contract)
    observed_global_ids: set[str] = set()
    for case_id in sorted(expected_cases):
        result = by_case[case_id]
        checks = result["checks"]
        observed_ids = {check["check_id"] for check in checks}
        missing_formal = sorted(expected_formal[case_id] - observed_ids)
        unexpected_formal = sorted(observed_ids - expected_formal[case_id])
        if missing_formal or unexpected_formal:
            raise ContractError(
                f"case {case_id} differs from the formal-result check manifest: "
                f"missing={missing_formal}, unexpected={unexpected_formal}"
            )
        repeated_across_cases = sorted(observed_global_ids & observed_ids)
        if repeated_across_cases:
            raise ContractError(
                "formal-result check identifiers repeat across cases: "
                f"{repeated_across_cases}"
            )
        observed_global_ids.update(observed_ids)
        if any(check.get("outcome") not in {"pass", "fail"} for check in checks):
            raise ContractError(f"case {case_id} has an invalid check outcome")
        terminated_early = result.get("candidate_case_terminated_early")
        if terminated_early is not None and terminated_early is not True:
            raise ContractError(
                f"case {case_id} has an invalid early-termination marker"
            )
        if terminated_early is True:
            if not isinstance(result.get("exception"), Mapping) or any(
                check.get("outcome") != "fail" for check in checks
            ):
                raise ContractError(
                    f"case {case_id} early termination must fail every planned check"
                )
        elif "exception" in result:
            raise ContractError(
                f"case {case_id} records an exception without early termination"
            )
    if len(observed_global_ids) != contract["formal_result_manifest"][
        "formal_check_denominator"
    ]:
        raise ContractError("formal-result check denominator was not preserved")

    outcomes: list[dict[str, Any]] = []
    for interface in contract["interfaces"]:
        case_id = interface["evaluator_case_ids"][0]
        result = by_case[case_id]
        checks = {check["check_id"]: check for check in result["checks"]}
        required_ids = {
            check_id
            for row in interface["execution_ledger"]
            for check_id in row["evidence_check_ids"]
        }
        missing_checks = sorted(required_ids - set(checks))
        if missing_checks:
            raise ContractError(
                f"case {case_id} is missing required evidence checks: {missing_checks}"
            )
        required_structural = {
            check_id
            for check_id in required_ids
            if check_id.endswith(STRUCTURAL_PROTOCOL_SUFFIXES)
        }

        expected_active_names = [
            item["name"]
            for item in interface["inputs"]
            if item.get("role") == "active"
        ]
        step_count = len(contract["numerical_policy"]["finite_difference_steps"])
        for check_id in sorted(required_structural):
            check = checks[check_id]
            if (
                result.get("candidate_case_terminated_early") is True
                and check.get("outcome") == "fail"
            ):
                # The required identifier is explicitly accounted for as
                # blocked by a Candidate exception.  It remains a scientific
                # failure and cannot contribute structural-completeness claims.
                continue
            if check_id.endswith(".protocol.active-coordinate-partition"):
                _validate_active_coordinate_partition(
                    case_id=case_id,
                    check_id=check_id,
                    check=check,
                    expected_active_names=expected_active_names,
                )
            else:
                _validate_structural_member_group(
                    case_id=case_id,
                    check_id=check_id,
                    check=check,
                    checks=checks,
                    finite_difference_step_count=step_count,
                )
        if expected_active_names:
            partition_ids = sorted(
                check_id
                for check_id in required_ids
                if check_id.endswith(".protocol.active-coordinate-partition")
            )
            if not partition_ids:
                raise ContractError(
                    f"case {case_id} has active inputs but no coordinate-partition evidence"
                )
            for check_id in partition_ids:
                blocks = checks[check_id].get("active_coordinate_blocks")
                if (
                    result.get("candidate_case_terminated_early") is True
                    and checks[check_id].get("outcome") == "fail"
                    and blocks is None
                ):
                    continue
                if not isinstance(blocks, Mapping) or set(blocks) != set(
                    expected_active_names
                ):
                    raise ContractError(
                        f"case {case_id} coordinate partition does not name every active input"
                    )
        failed_checks = sorted(
            check_id for check_id, check in checks.items() if check.get("outcome") != "pass"
        )
        passed_requirements = sum(
            all(checks[check_id].get("outcome") == "pass" for check_id in row["evidence_check_ids"])
            for row in interface["execution_ledger"]
        )
        outcomes.append(
            {
                "interface_id": interface["interface_id"],
                "operation": interface["name"],
                "outcome": "pass" if not failed_checks else "fail",
                "case_ids": [case_id],
                "check_count": len(checks),
                "required_check_count": len(required_ids),
                "formal_result_check_count": len(expected_formal[case_id]),
                "requirement_count": len(interface["execution_ledger"]),
                "requirements_passed": passed_requirements,
                "failed_checks": [f"{case_id}:{item}" for item in failed_checks],
            }
        )
    if len(outcomes) != contract["coverage"]["operation_denominator"]:
        raise ContractError("aggregation did not preserve the operation denominator")
    return outcomes
