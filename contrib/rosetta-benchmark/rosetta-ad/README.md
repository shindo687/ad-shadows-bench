# `rosetta-ad` — bounded Flex ddG score-weight AD

`rosetta_ad` is a dependency-light forward-mode AD adapter for one continuous
piece of the public Rosetta Flex ddG workflow. Given Rosetta-exported,
**unweighted** score-term energies for the four states
`[bound_wt, unbound_wt, bound_mut, unbound_mut]`, it computes the upstream
four-state `ddG`, a mean least-squares calibration loss, and gradients with
respect to score-term weights.

The implementation is pure Python/NumPy and works on the Python 3.6 ECS images
used for validation. It does not import Rosetta or PyRosetta and does not
produce Rosetta energies. The current repository has no licensed runtime or
SQLite output, so this is a clearly bounded score-table surrogate rather than a
claim of Rosetta package support or paper reproduction.

## API

```python
from rosetta_ad import flex_ddg_value_and_grad, calibration_loss_and_grad

# energies.shape == (trajectories, 4, terms)
ddg = flex_ddg_value_and_grad(energies, weights)

# batch.shape == (cases, trajectories, 4, terms)
loss = calibration_loss_and_grad(batch, weights, experimental_ddg)
print(ddg["value"], ddg["gradient"])
print(loss["value"], loss["gradient"], loss["predictions"])
```

Inputs cross the boundary as NumPy arrays or array-like finite real values.
The adapter validates dimensions and never changes state ordering. The public
benchmark under `public-v1/` provides a frozen case, an independent oracle,
and a remote-only runner.

