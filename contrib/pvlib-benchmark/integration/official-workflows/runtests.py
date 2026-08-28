#!/usr/bin/env python3
"""Three assertion-bearing replays of pinned official pvlib examples."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from replay_support import (  # noqa: E402
    compare_reviewed_json,
    dumps_strict,
    load_json_strict,
    verify_replay_environment,
)

import numpy as np
import pandas as pd
import pvlib
from pvlib import irradiance, location, pvsystem


FLOAT_ULP_BUDGETS = {
    ("cases", "irradiance_transposition", "summer_ghi_sum"): 2,
    ("cases", "irradiance_transposition", "summer_poa_sum"): 2,
    ("cases", "irradiance_transposition", "summer_poa_to_ghi_ratio"): 2,
    ("cases", "irradiance_transposition", "winter_ghi_sum"): 2,
    ("cases", "irradiance_transposition", "winter_poa_sum"): 2,
    ("cases", "irradiance_transposition", "winter_poa_to_ghi_ratio"): 2,
    ("cases", "modelchain_temperature_variants", "faiman_ac_energy_wh"): 2,
    ("cases", "modelchain_temperature_variants", "maximum_ac_difference_w"): 2,
    (
        "cases",
        "modelchain_temperature_variants",
        "maximum_cell_temperature_difference_c",
    ): 2,
    ("cases", "modelchain_temperature_variants", "sapm_ac_energy_wh"): 2,
    ("cases", "singlediode_iv_curves", "i_sc", "*"): 2,
    ("cases", "singlediode_iv_curves", "maximum_pmp_identity_error_w"): 2,
    ("cases", "singlediode_iv_curves", "p_mp", "*"): 2,
    ("cases", "singlediode_iv_curves", "v_oc", "*"): 2,
}


def check_identity() -> dict[str, object]:
    return verify_replay_environment(pvlib)


def modelchain_temperature_variants() -> dict[str, float | int]:
    site = location.Location(32.2, -110.9, tz="Etc/GMT+7")
    times = pd.date_range(
        "2019-06-01 00:00", "2019-06-07 23:00", freq="1h", tz=site.tz
    )
    weather = site.get_clearsky(times)
    weather["temp_air"] = 20 + 10 * np.sin(2 * np.pi * (times.hour - 6) / 24)
    weather["wind_speed"] = 1.0
    module = {"pdc0": 5000.0, "gamma_pdc": -0.003}
    inverter = {"pdc0": 4000.0}

    def run(temp_model: str, parameters: dict[str, float]):
        system = pvsystem.PVSystem(
            surface_tilt=30,
            surface_azimuth=180,
            module_parameters=module,
            inverter_parameters=inverter,
            temperature_model_parameters=parameters,
        )
        chain = pvlib.modelchain.ModelChain(
            system,
            site,
            dc_model="pvwatts",
            ac_model="pvwatts",
            temperature_model=temp_model,
            aoi_model="no_loss",
        )
        chain.run_model(weather)
        return np.asarray(chain.results.cell_temperature), np.asarray(chain.results.ac)

    sapm_parameters = pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS["sapm"][
        "open_rack_glass_glass"
    ]
    sapm_temp, sapm_ac = run("sapm", sapm_parameters)
    faiman_temp, faiman_ac = run("faiman", {"u0": 25.0, "u1": 6.84})
    if not all(np.all(np.isfinite(value)) for value in (sapm_temp, sapm_ac, faiman_temp, faiman_ac)):
        raise AssertionError("ModelChain produced non-finite values")
    if np.min(sapm_ac) < 0 or np.min(faiman_ac) < 0:
        raise AssertionError("ModelChain AC power became negative")
    ac_delta = float(np.max(np.abs(sapm_ac - faiman_ac)))
    temp_delta = float(np.max(np.abs(sapm_temp - faiman_temp)))
    if ac_delta <= 1.0 or temp_delta <= 0.1:
        raise AssertionError("temperature-model swap did not affect the workflow")
    return {
        "sample_count": len(times),
        "sapm_ac_energy_wh": float(np.sum(sapm_ac)),
        "faiman_ac_energy_wh": float(np.sum(faiman_ac)),
        "maximum_ac_difference_w": ac_delta,
        "maximum_cell_temperature_difference_c": temp_delta,
    }


def singlediode_iv_curves() -> dict[str, object]:
    parameters = {
        "alpha_sc": 0.004539,
        "a_ref": 2.6373,
        "I_L_ref": 5.114,
        "I_o_ref": 8.196e-10,
        "R_sh_ref": 381.68,
        "R_s": 1.065,
    }
    conditions = pd.DataFrame(
        [(1000, 55), (800, 55), (600, 55), (400, 25), (400, 40), (400, 55)],
        columns=["Geff", "Tcell"],
    )
    diode = pvsystem.calcparams_desoto(
        conditions["Geff"],
        conditions["Tcell"],
        **parameters,
        EgRef=1.121,
        dEgdT=-0.0002677,
    )
    curve = pvsystem.singlediode(*diode, method="lambertw")
    voltage = pd.DataFrame(np.linspace(0.0, curve["v_oc"], 100))
    current = pd.DataFrame(pvsystem.i_from_v(voltage, *diode, method="lambertw"))
    if np.min(np.asarray(current)) < -1.0e-10:
        raise AssertionError("IV current became negative inside [0,Voc]")
    if not np.all(np.diff(np.asarray(current), axis=0) <= 1.0e-10):
        raise AssertionError("IV curves are not monotonically decreasing")
    pmp_error = np.max(np.abs(curve["p_mp"] - curve["v_mp"] * curve["i_mp"]))
    if pmp_error > 1.0e-10:
        raise AssertionError("reported MPP power is inconsistent")
    return {
        "case_count": len(conditions),
        "i_sc": np.asarray(curve["i_sc"]).tolist(),
        "v_oc": np.asarray(curve["v_oc"]).tolist(),
        "p_mp": np.asarray(curve["p_mp"]).tolist(),
        "maximum_pmp_identity_error_w": float(pmp_error),
    }


def irradiance_transposition() -> dict[str, float | int]:
    site = location.Location(39.755, -105.221, tz="MST")

    def day(date: str):
        times = pd.date_range(date, freq="10min", periods=6 * 24, tz=site.tz)
        clear = site.get_clearsky(times)
        solar = site.get_solarposition(times=times)
        poa = irradiance.get_total_irradiance(
            surface_tilt=25,
            surface_azimuth=180,
            dni=clear["dni"],
            ghi=clear["ghi"],
            dhi=clear["dhi"],
            solar_zenith=solar["apparent_zenith"],
            solar_azimuth=solar["azimuth"],
        )["poa_global"]
        ghi = np.asarray(clear["ghi"], dtype=np.float64)
        poa = np.asarray(poa, dtype=np.float64)
        if np.min(ghi) < -1.0e-12 or np.min(poa) < -1.0e-12:
            raise AssertionError("clear-sky irradiance became negative")
        return ghi, poa

    summer_ghi, summer_poa = day("2020-06-20")
    winter_ghi, winter_poa = day("2020-12-21")
    summer_ratio = float(np.sum(summer_poa) / np.sum(summer_ghi))
    winter_ratio = float(np.sum(winter_poa) / np.sum(winter_ghi))
    if winter_ratio <= summer_ratio:
        raise AssertionError("tilt gain is not larger in winter than summer")
    return {
        "samples_per_day": 144,
        "summer_ghi_sum": float(np.sum(summer_ghi)),
        "summer_poa_sum": float(np.sum(summer_poa)),
        "summer_poa_to_ghi_ratio": summer_ratio,
        "winter_ghi_sum": float(np.sum(winter_ghi)),
        "winter_poa_sum": float(np.sum(winter_poa)),
        "winter_poa_to_ghi_ratio": winter_ratio,
    }


def compare_expected(fresh: dict[str, object], expected_path: Path) -> None:
    if not expected_path.is_file():
        raise FileNotFoundError(f"frozen expected artifact is missing: {expected_path}")
    expected = load_json_strict(expected_path)
    compare_reviewed_json(fresh, expected, FLOAT_ULP_BUDGETS)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected", type=Path, default=HERE / "expected.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    identity = check_identity()
    result = {
        "schema_version": "pvlib-official-workflow-replay-v2",
        "status": "PASS",
        "source": identity["source"],
        "comparison_policy": {
            "floats": "only the reviewed case fields; finite binary64 values; maximum 2 ULP",
            "integers_strings_booleans_and_structure": "exact",
            "scope": "pinned original replay only; never a derivative or Candidate tolerance",
        },
        "ground_truth_policy": "pinned original pvlib only; Candidate imports/calls are zero",
        "cases": {
            "modelchain_temperature_variants": modelchain_temperature_variants(),
            "singlediode_iv_curves": singlediode_iv_curves(),
            "irradiance_transposition": irradiance_transposition(),
        },
        "candidate": {"imports": 0, "calls": 0},
    }
    compare_expected(result, args.expected)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(dumps_strict(result, indent=2, sort_keys=True) + "\n")
    print(dumps_strict({
        "status": "PASS",
        "case_ids": list(result["cases"]),
        "output": str(args.output) if args.output is not None else None,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
