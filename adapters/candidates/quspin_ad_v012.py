"""Public adapter for the frozen QuSpin AD 0.1.2 wheel artifact.

The adapter intentionally knows only the symbols documented in README.md and
exported from ``quspin_ad.__all__``.  It never imports a Candidate-internal
module.  The exact wheel is the executed package; the supplied source checkout
is used only to verify the reviewed Git commit/tree provenance.
"""

from __future__ import annotations

from collections import Counter
from email.parser import Parser
from importlib import import_module
from pathlib import Path
import subprocess
import sys
from typing import Any, Sequence
import zipfile

from adapters.quspin_public_unit import OperatorFamilyHandle, register_adapter


ADAPTER_ID = "quspin-ad-v012-wheel"
CANDIDATE_REPOSITORY_CONTRACT = (
    "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/quspin-ad-package.git"
)
ENGINEERING_REVIEW_CONTRACT = {
    "path": "review/engineering-5d763957-20260827/ENGINEERING_REVIEW_RECEIPT.md",
    "reviewed_source_commit": "5d7639572ce5bc3a4265fd2d59bac9b1123a2881",
    "source_tree": "477dbb06645b935512e2c4b74bf94fe4a409bb27",
    "review_commit": "4f6ab9f7cc94d51184292c070723f2b98d59c68f",
    "review_tree": "2608cf95f73df6ae4918e75a3074fd3ff9d25dc7",
    "review_blob": "6b6884e718f65bd7d5389d7c7b1acacc4c7ef818",
    "sha256": "2583a27d13c4cfa4427a807c35b32d641b573ae48cd4420f453c99b58aaaf2ba",
    "size_bytes": 12741,
}

ARTIFACT_MANIFEST_CONTRACT = {
    "manifest_sha256": "a9544a03df7a4e7f8fb31042bbd7134aeffe2002bf76a121512ac5dcce0d9200",
    "manifest_size_bytes": 1106,
    "schema_version": 1,
    "package": "quspin-ad",
    "version": "0.1.2",
    "source": {
        "commit": "5d7639572ce5bc3a4265fd2d59bac9b1123a2881",
        "tree": "477dbb06645b935512e2c4b74bf94fe4a409bb27",
    },
    "gitlab": {
        "job_id": "913",
        "pipeline_id": "714",
        "job_url": "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/quspin-ad-package/-/jobs/913",
        "pipeline_url": "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/quspin-ad-package/-/pipelines/714",
        "artifact_download_url": "https://git.gewu-lab.ai/matrixlab/sci-ad-shadows/quspin-ad-package/-/jobs/913/artifacts/download",
    },
    "build": {
        "build_count": 2,
        "byte_for_byte_reproducible": True,
        "clean_source_archives": True,
        "source_date_epoch": 1787822867,
    },
    "artifacts": (
        {
            "basename": "quspin_ad-0.1.2-py3-none-any.whl",
            "sha256": "366f534eaec0a9155ca087a8f521c44eb3e5d9f029f3ab0e11a2914bd79a05a3",
            "size": 16066,
        },
        {
            "basename": "quspin_ad-0.1.2.tar.gz",
            "sha256": "d2f186bdf8be72e4266c91f56b033e7013bba65434123d3e5504f36fc242a163",
            "size": 41836,
        },
    ),
}

V012_PUBLIC_EXPORTS = (
    "__version__",
    "OperatorFamily",
    "eigensystem",
    "entanglement_entropy",
    "evolve",
    "expectation",
    "fidelity",
    "lindblad_evolve",
    "piecewise_evolve",
    "reduced_density_matrix",
    "thermal_expectation",
    "variance",
)

V012_PUBLIC_METHODS = (
    "OperatorFamily.matrix",
    "OperatorFamily.matvec",
    "OperatorFamily.from_quspin",
)

V012_PUBLIC_OPERATIONS = (
    "__version__",
    "OperatorFamily",
    "OperatorFamily.matrix",
    "OperatorFamily.matvec",
    "OperatorFamily.from_quspin",
    "eigensystem",
    "expectation",
    "variance",
    "fidelity",
    "reduced_density_matrix",
    "entanglement_entropy",
    "thermal_expectation",
    "evolve",
    "piecewise_evolve",
    "lindblad_evolve",
)


def _git(repo: Path, *arguments: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(repo), *arguments],
        check=True,
        text=True,
        capture_output=True,
    )
    return completed.stdout.strip()


class CandidateIdentityError(RuntimeError):
    """Raised when the supplied checkout is not the explicitly bound artifact."""


class QuSpinADV012Adapter:
    """Call only the frozen package's documented public surface."""

    def __init__(
        self,
        candidate_repo: str | Path,
        wheel_path: str | Path,
        *,
        expected_commit: str,
        expected_tree: str,
        expected_version: str = "0.1.2",
    ) -> None:
        repo = Path(candidate_repo).expanduser().resolve()
        source_root = (repo / "src").resolve()
        wheel = Path(wheel_path).expanduser().resolve()
        if not (source_root / "quspin_ad" / "__init__.py").is_file():
            raise CandidateIdentityError(
                f"candidate source package is absent under {source_root}"
            )

        commit = _git(repo, "rev-parse", "HEAD^{commit}")
        tree = _git(repo, "rev-parse", "HEAD^{tree}")
        if commit != expected_commit or tree != expected_tree:
            raise CandidateIdentityError(
                "candidate Git identity mismatch: "
                f"expected {expected_commit}/{expected_tree}, found {commit}/{tree}"
            )
        status = _git(
            repo,
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
            "--",
            "src",
            "pyproject.toml",
        )
        if status:
            raise CandidateIdentityError(
                "candidate implementation or package metadata has uncommitted changes"
            )

        if not wheel.is_file() or wheel.suffix != ".whl":
            raise CandidateIdentityError("the verified Candidate wheel is absent")
        if "quspin_ad" in sys.modules:
            raise CandidateIdentityError(
                "quspin_ad was imported before the exact wheel could be selected"
            )
        with zipfile.ZipFile(wheel) as archive:
            bad_member = archive.testzip()
            if bad_member is not None:
                raise CandidateIdentityError("Candidate wheel has a corrupt member")
            names = set(archive.namelist())
            if "quspin_ad/__init__.py" not in names:
                raise CandidateIdentityError("Candidate wheel lacks quspin_ad/__init__.py")
            metadata_names = sorted(
                name
                for name in names
                if name.endswith(".dist-info/METADATA")
                and name.startswith("quspin_ad-")
            )
            if len(metadata_names) != 1:
                raise CandidateIdentityError(
                    "Candidate wheel must contain exactly one quspin_ad METADATA record"
                )
            metadata = Parser().parsestr(
                archive.read(metadata_names[0]).decode("utf-8")
            )
            distribution_version = metadata.get("Version")
            distribution_name = metadata.get("Name")
        if distribution_name not in {"quspin-ad", "quspin_ad"}:
            raise CandidateIdentityError("wheel distribution name is not quspin-ad")
        if distribution_version != expected_version:
            raise CandidateIdentityError(
                f"expected wheel metadata version {expected_version}, found {distribution_version}"
            )

        # A wheel is zip-importable.  Keeping it first on sys.path ensures any
        # lazily imported public submodule also comes from these exact bytes.
        sys.path.insert(0, str(wheel))
        package = import_module("quspin_ad")
        loaded_file = str(package.__file__)
        wheel_prefix = str(wheel) + "/"
        if not loaded_file.startswith(wheel_prefix):
            raise CandidateIdentityError(
                "quspin_ad did not resolve inside the explicitly supplied wheel"
            )
        if package.__version__ != expected_version:
            raise CandidateIdentityError(
                f"expected public version {expected_version}, found {package.__version__}"
            )
        if tuple(package.__all__) != V012_PUBLIC_EXPORTS:
            raise CandidateIdentityError(
                "public __all__ differs from the frozen 0.1.2 contract: "
                f"{tuple(package.__all__)!r}"
            )
        for method_name in ("matrix", "matvec", "from_quspin"):
            if not callable(getattr(package.OperatorFamily, method_name, None)):
                raise CandidateIdentityError(
                    f"documented public method OperatorFamily.{method_name} is absent"
                )

        self.repo = repo
        self.source_root = source_root
        self.wheel = wheel
        self.commit = commit
        self.tree = tree
        self.package = package
        self._distribution_version = str(distribution_version)
        self.calls: Counter[str] = Counter()

    def _count(self, name: str) -> None:
        self.calls[name] += 1

    def version(self) -> str:
        self._count("__version__")
        return self.package.__version__

    def distribution_version(self) -> str:
        return self._distribution_version

    @staticmethod
    def _handle(native: Any) -> OperatorFamilyHandle:
        return OperatorFamilyHandle(
            native=native,
            terms=native.terms,
            constant=native.constant,
            names=tuple(native.names),
            dimension=int(native.dimension),
            n_parameters=int(native.n_parameters),
        )

    def operator_family(
        self,
        terms: Any,
        constant: Any | None = None,
        names: Sequence[str] | None = None,
    ) -> OperatorFamilyHandle:
        self._count("OperatorFamily")
        return self._handle(
            self.package.OperatorFamily(terms, constant=constant, names=names)
        )

    def matrix(self, family: OperatorFamilyHandle, coefficients: Any) -> Any:
        self._count("OperatorFamily.matrix")
        return family.native.matrix(coefficients)

    @staticmethod
    def family_pytree(family: OperatorFamilyHandle) -> Any:
        """Expose the documented public object only for neutral pytree checks."""

        return family.native

    def matrix_from_family_pytree(self, family: Any, coefficients: Any) -> Any:
        """Invoke the documented method with the family as a JIT argument."""

        self._count("OperatorFamily.matrix")
        return family.matrix(coefficients)

    def matvec(
        self, family: OperatorFamilyHandle, coefficients: Any, state: Any
    ) -> Any:
        self._count("OperatorFamily.matvec")
        return family.native.matvec(coefficients, state)

    def from_quspin(
        self,
        operator: Any,
        parameter_names: Sequence[str] | None = None,
        constant: Any | None = None,
    ) -> OperatorFamilyHandle:
        self._count("OperatorFamily.from_quspin")
        return self._handle(
            self.package.OperatorFamily.from_quspin(
                operator, parameter_names=parameter_names, constant=constant
            )
        )

    def eigensystem(self, matrix: Any) -> Any:
        self._count("eigensystem")
        return self.package.eigensystem(matrix)

    def expectation(self, state: Any, operator: Any) -> Any:
        self._count("expectation")
        return self.package.expectation(state, operator)

    def variance(self, state: Any, operator: Any) -> Any:
        self._count("variance")
        return self.package.variance(state, operator)

    def fidelity(self, state: Any, target: Any) -> Any:
        self._count("fidelity")
        return self.package.fidelity(state, target)

    def reduced_density_matrix(
        self, state: Any, subsystem: Sequence[int], dimensions: Sequence[int]
    ) -> Any:
        self._count("reduced_density_matrix")
        return self.package.reduced_density_matrix(state, subsystem, dimensions)

    def entanglement_entropy(
        self,
        state: Any,
        subsystem: Sequence[int],
        dimensions: Sequence[int],
        *,
        truncation_eps: Any = 1e-12,
    ) -> Any:
        self._count("entanglement_entropy")
        return self.package.entanglement_entropy(
            state,
            subsystem,
            dimensions,
            truncation_eps=truncation_eps,
        )

    def thermal_expectation(self, matrix: Any, operator: Any, beta: Any) -> Any:
        self._count("thermal_expectation")
        return self.package.thermal_expectation(matrix, operator, beta)

    def evolve(self, matrix: Any, state: Any, times: Any) -> Any:
        self._count("evolve")
        return self.package.evolve(matrix, state, times)

    def piecewise_evolve(
        self,
        family: Any,
        controls: Any,
        state: Any,
        durations: Any,
        *,
        return_trajectory: bool = False,
    ) -> Any:
        # Valid neutral handles are unwrapped once.  An invalid object must be
        # passed through unchanged so the Candidate public function, rather
        # than this adapter, owns and reports its input-validation behavior.
        native_family = (
            family.native if isinstance(family, OperatorFamilyHandle) else family
        )
        self._count("piecewise_evolve")
        return self.package.piecewise_evolve(
            native_family,
            controls,
            state,
            durations,
            return_trajectory=return_trajectory,
        )

    def lindblad_evolve(
        self,
        family: Any,
        controls: Any,
        density_matrix: Any,
        durations: Any,
        *,
        jump_operators: Sequence[Any] = (),
        rates: Any = (),
        return_trajectory: bool = False,
    ) -> Any:
        native_family = (
            family.native if isinstance(family, OperatorFamilyHandle) else family
        )
        self._count("lindblad_evolve")
        return self.package.lindblad_evolve(
            native_family,
            controls,
            density_matrix,
            durations,
            jump_operators=jump_operators,
            rates=rates,
            return_trajectory=return_trajectory,
        )

    def call_counts(self) -> dict[str, int]:
        return {name: int(self.calls.get(name, 0)) for name in self.public_names()}

    @staticmethod
    def public_names() -> tuple[str, ...]:
        return V012_PUBLIC_OPERATIONS

    def artifact_execution_identity(self) -> dict[str, Any]:
        return {
            "adapter_id": ADAPTER_ID,
            "artifact_kind": "wheel",
            "filename": self.wheel.name,
            "distribution_name": "quspin-ad",
            "distribution_version": self._distribution_version,
            "package_origin_in_artifact": "quspin_ad/__init__.py",
            "executed_from_supplied_wheel": True,
            "source_checkout_used_for_execution": False,
        }


def register_public_unit_adapter() -> None:
    """Make this one reviewed mapping available to the neutral registry."""

    register_adapter(ADAPTER_ID, V012_PUBLIC_OPERATIONS, QuSpinADV012Adapter)


# Backward-compatible descriptive alias for existing local orchestration.
register_v012_adapter = register_public_unit_adapter
