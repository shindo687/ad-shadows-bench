#!/usr/bin/env python3
"""LKM-paper-derived integrations executed only with original OpenPNM."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np
import openpnm as op


def describe(value):
    array = np.asarray(value, dtype=np.float64)
    return {
        "shape": list(array.shape), "min": float(array.min()), "max": float(array.max()),
        "mean": float(array.mean()), "finite": bool(np.all(np.isfinite(array))),
        "sha256_float64_le": hashlib.sha256(array.astype("<f8").tobytes()).hexdigest(),
    }


def charged_and_salinity_transport():
    # The low-salinity paper validates on a 1-D 10-pore network. The charged-
    # transport paper couples flow, advection/diffusion and charge transport.
    network = op.network.Cubic(shape=[10, 1, 1], spacing=1.0)
    network["pore.volume"] = 1.0
    phase = op.phase.Phase(network=network)
    phase["throat.hydraulic_conductance"] = 1.0
    phase["throat.diffusive_conductance"] = 0.05
    phase["throat.electrical_conductance"] = 0.2

    flow = op.algorithms.StokesFlow(network=network, phase=phase)
    flow.set_value_BC(pores=network.pores("left"), values=1.0)
    flow.set_value_BC(pores=network.pores("right"), values=0.0)
    flow.run(solver=op.solvers.ScipySpsolve())
    phase.update(flow.soln)
    phase.add_model(
        "throat.ad_dif_conductance",
        op.models.physics.ad_dif_conductance.ad_dif,
        s_scheme="powerlaw",
    )
    phase.regenerate_models()

    transient = op.algorithms.TransientAdvectionDiffusion(network=network, phase=phase)
    transient.set_value_BC(pores=network.pores("left"), values=1.0)
    transient.set_outflow_BC(pores=network.pores("right"))
    transient.run(
        x0=0.0,
        tspan=(0.0, 20.0),
        saveat=0.5,
        integrator=op.integrators.ScipyRK45(rtol=1e-8, atol=1e-10),
    )
    concentration = transient.soln["pore.concentration"]
    terminal = np.asarray(concentration(20.0))
    assert np.all(np.diff(terminal) <= 1e-12) and terminal[0] > 0.999 and terminal[-1] > 0

    steady = op.algorithms.AdvectionDiffusion(network=network, phase=phase)
    steady.set_value_BC(pores=network.pores("left"), values=1.0)
    steady.set_outflow_BC(pores=network.pores("right"))
    steady.run(solver=op.solvers.ScipySpsolve())

    diffusion_limit = op.algorithms.TransientFickianDiffusion(network=network, phase=phase)
    diffusion_limit.set_value_BC(pores=network.pores("left"), values=1.0)
    diffusion_limit.set_value_BC(pores=network.pores("right"), values=0.0)
    diffusion_limit.run(x0=0.0, tspan=(0.0, 20.0), saveat=1.0)

    voltage = op.algorithms.OhmicConduction(network=network, phase=phase)
    voltage.set_value_BC(pores=network.pores("left"), values=0.1)
    voltage.set_value_BC(pores=network.pores("right"), values=0.0)
    voltage.run(solver=op.solvers.ScipySpsolve())
    voltage_profile = np.asarray(voltage.soln["pore.voltage"])
    np.testing.assert_allclose(voltage_profile, np.linspace(0.1, 0.0, 10), rtol=0, atol=2e-14)

    return {
        "transient_times": describe(concentration.t),
        "transient_concentration": describe(concentration),
        "terminal_concentration": terminal.tolist(),
        "steady_concentration": describe(steady.soln["pore.concentration"]),
        "diffusion_limit": describe(diffusion_limit.soln["pore.concentration"]),
        "voltage_profile": voltage_profile.tolist(),
    }


def fuel_cell_drainage_and_invasion():
    # The compressed-fuel-cell paper explicitly combines image/network geometry,
    # capillary invasion, Stokes flow, and Fickian diffusion in OpenPNM.
    network = op.network.Cubic(shape=[12, 8, 1], spacing=1e-4)
    geometry = copy.deepcopy(op.models.collections.geometry.spheres_and_cylinders)
    geometry["pore.seed"]["seed"] = 13
    network.add_model_collection(geometry)
    network.regenerate_models()
    mercury = op.phase.Mercury(network=network)
    mercury.add_model(
        "throat.entry_pressure", op.models.physics.capillary_pressure.washburn
    )
    mercury.regenerate_models()

    drainage = op.algorithms.Drainage(network=network, phase=mercury)
    drainage.set_inlet_BC(pores=network.pores("left"))
    drainage.set_outlet_BC(pores=network.pores("right"))
    drainage.run(pressures=30)
    drainage_curve = drainage.pc_curve()
    drainage.apply_trapping()
    assert np.all(np.diff(drainage_curve.pc) >= 0)
    assert np.all((drainage_curve.snwp >= 0) & (drainage_curve.snwp <= 1.00001))

    invasion = op.algorithms.InvasionPercolation(network=network, phase=mercury)
    invasion.set_inlet_BC(pores=network.pores("left"))
    invasion.set_outlet_BC(pores=network.pores("right"))
    invasion.run()
    invasion_curve = invasion.pc_curve()
    invasion.apply_trapping()
    assert np.all(np.diff(invasion_curve.snwp) >= -1e-14)

    # Exercise the public reset routes after preserving the scientific outputs.
    drainage.reset()
    invasion.reset()
    return {
        "entry_pressure_pa": describe(mercury["throat.entry_pressure"]),
        "drainage_pc_pa": describe(drainage_curve.pc),
        "drainage_saturation": drainage_curve.snwp.tolist(),
        "invasion_pc_pa": describe(invasion_curve.pc),
        "invasion_saturation": describe(invasion_curve.snwp),
    }


def reaction_diffusion():
    # Channelled porous-catalyst and hierarchical-particle papers use OpenPNM
    # reaction/diffusion. A 1-D reduction gives a deterministic integration test.
    network = op.network.Cubic(shape=[10, 1, 1], spacing=1.0)
    phase = op.phase.Phase(network=network)
    phase["throat.diffusive_conductance"] = 1.0
    phase["pore.concentration"] = 0.0
    phase.add_model(
        "pore.reaction",
        op.models.physics.source_terms.standard_kinetics,
        X="pore.concentration",
        prefactor=-0.1,
        exponent=1.0,
        regen_mode="deferred",
    )
    solver = op.algorithms.FickianDiffusion(network=network, phase=phase)
    solver.set_value_BC(pores=network.pores("left"), values=1.0)
    solver.set_value_BC(pores=network.pores("right"), values=0.0)
    solver.set_source(pores=np.arange(1, 9), propname="pore.reaction")
    solver.run(solver=op.solvers.ScipySpsolve())
    profile = np.asarray(solver.soln["pore.concentration"])
    power_law = op.models.physics.source_terms.power_law(
        phase, X="pore.concentration", A1=-0.1, A2=1.0, A3=0.0
    )
    standard = op.models.physics.source_terms.standard_kinetics(
        phase, X="pore.concentration", prefactor=-0.1, exponent=1.0
    )
    np.testing.assert_allclose(power_law["rate"], standard["rate"], rtol=0, atol=0)
    assert np.all(np.diff(profile) < 0) and np.all(profile >= 0)
    rate = float(solver.rate(pores=network.pores("left"))[0])
    solver.set_source(pores=np.arange(1, 9), propname="pore.reaction", mode="remove")
    solver.clear_value_BCs()
    solver.clear_rate_BCs()
    solver.clear_BCs()
    return {
        "concentration": profile.tolist(), "inlet_rate": rate,
        "power_law_first_order_rate": describe(power_law["rate"]),
    }


def thermal_and_knudsen_transport():
    # The MPL paper reports thermal/mass transport, while the hierarchical
    # particle paper combines bulk and Knudsen diffusion with reaction.
    network = op.network.Cubic(shape=[8, 2, 1], spacing=1e-6)
    network["pore.diameter"] = 0.4e-6
    network["throat.diameter"] = 0.2e-6
    network["throat.diffusive_size_factors"] = (
        op.models.geometry.diffusive_size_factors.spheres_and_cylinders(network)
    )
    network["pore.volume"] = op.models.geometry.pore_volume.sphere(network)
    phase = op.phase.Phase(network=network)
    phase["pore.diffusivity"] = 1e-5
    phase["throat.diffusivity"] = 1e-5
    phase["pore.temperature"] = 300.0
    phase["throat.temperature"] = 300.0
    phase["pore.molecular_weight"] = 0.032
    phase["pore.thermal_conductivity"] = 0.6
    phase["throat.thermal_conductivity"] = 0.6
    mixed_conductance = op.models.physics.diffusive_conductance.mixed_diffusion(phase)
    thermal_conductance = op.models.physics.thermal_conductance.generic_thermal(phase)
    thermal_series = op.models.physics.thermal_conductance.series_resistors(phase)
    np.testing.assert_allclose(thermal_conductance, thermal_series, rtol=0, atol=0)
    phase["throat.thermal_conductance"] = thermal_conductance

    steady = op.algorithms.FourierConduction(network=network, phase=phase)
    steady.set_value_BC(pores=network.pores("left"), values=350.0)
    steady.set_value_BC(pores=network.pores("right"), values=300.0)
    steady.run(solver=op.solvers.ScipySpsolve())
    steady_temperature = np.asarray(steady.soln["pore.temperature"])
    assert np.all((steady_temperature >= 300) & (steady_temperature <= 350))

    # Normalized transient preserves the same resistor-network equation while
    # avoiding an unnecessarily stiff physical-volume timescale.
    network["pore.volume"] = 1.0
    phase["throat.thermal_conductance"] = 1.0
    transient = op.algorithms.TransientFourierConduction(network=network, phase=phase)
    transient.set_value_BC(pores=network.pores("left"), values=350.0)
    transient.set_value_BC(pores=network.pores("right"), values=300.0)
    transient.run(x0=300.0, tspan=(0.0, 10.0), saveat=0.5)
    transient_temperature = transient.soln["pore.temperature"]
    assert np.all(np.isfinite(transient_temperature))
    return {
        "mixed_bulk_knudsen_conductance": describe(mixed_conductance),
        "thermal_conductance": describe(thermal_conductance),
        "thermal_series_conductance": describe(thermal_series),
        "steady_temperature": steady_temperature.tolist(),
        "transient_temperature": describe(transient_temperature),
    }


def redox_flow_battery_electrochemistry():
    # paper:812541461558984708 explicitly couples Hagen-Poiseuille flow,
    # advection/diffusion, Butler-Volmer reaction and electrical conduction.
    network = op.network.Cubic(shape=[8, 3, 1], spacing=50e-6)
    network["pore.diameter"] = 20e-6
    network["throat.diameter"] = 10e-6
    network["throat.diffusive_size_factors"] = (
        op.models.geometry.diffusive_size_factors.spheres_and_cylinders(network)
    )
    network["throat.hydraulic_size_factors"] = (
        op.models.geometry.hydraulic_size_factors.spheres_and_cylinders(network)
    )
    network["pore.reaction_area"] = np.pi * (20e-6) ** 2
    phase = op.phase.Phase(network=network)
    phase["pore.viscosity"] = 3e-3
    phase["throat.viscosity"] = 3e-3
    phase["pore.electrical_conductivity"] = 4.0
    phase["throat.electrical_conductivity"] = 4.0
    phase["pore.diffusivity"] = 1e-9
    phase["throat.diffusivity"] = 1e-9
    phase["pore.temperature"] = 298.0
    phase["pore.solid_voltage"] = 0.1
    phase["pore.electrolyte_voltage"] = 0.0
    phase["pore.open_circuit_voltage"] = 0.0
    phase["pore.concentration"] = 1000.0
    phase["pore.electrolyte_concentration"] = 1000.0

    hydraulic = op.models.physics.hydraulic_conductance.hagen_poiseuille(phase)
    electrical = op.models.physics.electrical_conductance.generic_electrical(phase)
    electrical_series = op.models.physics.electrical_conductance.series_resistors(phase)
    ordinary_diffusion = op.models.physics.diffusive_conductance.ordinary_diffusion(phase)
    np.testing.assert_allclose(electrical, electrical_series, rtol=0, atol=0)
    phase["throat.hydraulic_conductance"] = hydraulic
    phase["throat.electrical_conductance"] = electrical
    phase["throat.diffusive_conductance"] = ordinary_diffusion
    phase["throat.electrical_resistance"] = op.models.misc.invert(
        phase, prop="throat.electrical_conductance"
    )
    phase["throat.membrane_resistance"] = 0.05 * phase["throat.electrical_resistance"]
    total_resistance = op.models.misc.summation(
        phase,
        props=["throat.electrical_resistance", "throat.membrane_resistance"],
    )

    flow = op.algorithms.StokesFlow(network=network, phase=phase)
    flow.set_value_BC(pores=network.pores("left"), values=2e5)
    flow.set_value_BC(pores=network.pores("right"), values=1e5)
    flow.run(solver=op.solvers.ScipySpsolve())

    voltage = op.algorithms.OhmicConduction(network=network, phase=phase)
    voltage.set_value_BC(pores=network.pores("left"), values=0.1)
    voltage.set_rate_BC(pores=network.pores("right"), rates=1e-9)
    voltage.run(solver=op.solvers.ScipySpsolve())

    bv_conc = op.models.physics.source_terms.butler_volmer_conc(
        phase, X="pore.electrolyte_concentration", n=1, i0_ref=375.0,
        c_ref=1000.0, beta=0.5,
    )
    bv_voltage = op.models.physics.source_terms.butler_volmer_voltage(
        phase, X="pore.electrolyte_voltage", n=1, i0_ref=375.0,
        c_ref=1000.0, beta=0.5,
    )
    linearized_voltage_source = op.models.physics.source_terms.linear(
        phase,
        X="pore.electrolyte_voltage",
        A1=bv_voltage["S1"],
        A2=bv_voltage["S2"],
    )
    phase.add_model(
        "pore.bv_conc",
        op.models.physics.source_terms.butler_volmer_conc,
        X="pore.concentration", n=1, i0_ref=-0.01, c_ref=1000.0,
        beta=0.5, regen_mode="deferred",
    )
    concentration = op.algorithms.FickianDiffusion(network=network, phase=phase)
    concentration.set_value_BC(pores=network.pores("left"), values=1000.0)
    concentration.set_value_BC(pores=network.pores("right"), values=800.0)
    boundary = np.r_[network.pores("left"), network.pores("right")]
    internal = network.pores("all")[~np.isin(network.pores("all"), boundary)]
    concentration.set_source(pores=internal, propname="pore.bv_conc")
    concentration.run(solver=op.solvers.ScipySpsolve())
    profile = np.asarray(concentration.soln["pore.concentration"])
    assert np.all((profile >= 800) & (profile <= 1000))
    return {
        "hydraulic_conductance": describe(hydraulic),
        "electrical_conductance": describe(electrical),
        "total_series_resistance": describe(total_resistance),
        "ordinary_diffusive_conductance": describe(ordinary_diffusion),
        "flow_rate_m3_s": float(flow.rate(pores=network.pores("left"))[0]),
        "voltage": describe(voltage.soln["pore.voltage"]),
        "butler_volmer_concentration_rate": describe(bv_conc["rate"]),
        "butler_volmer_voltage_rate": describe(bv_voltage["rate"]),
        "linearized_voltage_source_rate": describe(linearized_voltage_source["rate"]),
        "reactant_concentration": profile.tolist(),
    }


def purcell_toroid_invasion():
    # paper:814508946856345601 uses Purcell-toroid throat sizing and
    # quasi-static invasion justified by Ca ~ 5e-5.
    network = op.network.Cubic(shape=[12, 6, 1], spacing=20e-6)
    network["pore.diameter"] = 16e-6
    network["throat.diameter"] = np.linspace(7e-6, 13e-6, network.Nt)
    network["throat.length"] = 8e-6
    network["throat.touch_length"] = 2e-6
    network["throat.scale_a"] = 5e-6
    network["throat.scale_b"] = 5e-6
    network["pore.volume"] = op.models.geometry.pore_volume.sphere(network)
    network["throat.volume"] = op.models.geometry.throat_volume.cylinder(network)
    acid = op.phase.Phase(network=network)
    acid["throat.surface_tension"] = 0.070
    acid["throat.contact_angle"] = 110.0
    capillary = op.models.physics.capillary_pressure.purcell(
        acid, r_toroid=5e-6
    )
    meniscus_max = op.models.physics.meniscus.purcell(
        acid, mode="max", r_toroid=5e-6
    )
    meniscus_touch = op.models.physics.meniscus.purcell(
        acid, mode="touch", r_toroid=5e-6
    )
    toroidal = op.models.physics.meniscus.general_toroidal(acid, mode="max")
    np.testing.assert_allclose(meniscus_max, toroidal, rtol=2e-6, atol=1e-8)
    acid["throat.entry_pressure"] = capillary
    invasion = op.algorithms.InvasionPercolation(network=network, phase=acid)
    invasion.set_inlet_BC(pores=network.pores("left"))
    invasion.set_outlet_BC(pores=network.pores("right"))
    invasion.run()
    curve = invasion.pc_curve()
    invaded_at_breakthrough = int(
        np.count_nonzero(np.asarray(invasion["pore.invasion_sequence"]) >= 0)
    )
    acid["pore.pressure"] = np.linspace(float(capillary.min()), float(capillary.max()), network.Np)
    acid["pore.pc_star"] = float(np.median(capillary))
    late_fraction = op.models.physics.multiphase.late_filling(
        acid, pressure="pore.pressure", Pc_star="pore.pc_star"
    )
    assert np.all((late_fraction >= 0) & (late_fraction <= 1))
    # Independently reproduce the paper's capillary-number anchor.
    viscosity = 1.5  # Pa s, corresponding to 1500 mPa s in the LKM highlight
    surface_tension = 0.070
    flow_rate = 1.9e-7 * 1e-9  # mm^3/s -> m^3/s
    mean_diameter = 10e-6
    velocity = 4 * flow_rate / (np.pi * mean_diameter**2)
    capillary_number = velocity * viscosity / surface_tension
    return {
        "capillary_pressure_pa": describe(capillary),
        "meniscus_max_pa": describe(meniscus_max),
        "meniscus_touch_pa": describe(meniscus_touch),
        "invasion_pc_pa": describe(curve.pc),
        "invasion_saturation": describe(curve.snwp),
        "invaded_pores_local_fixture": invaded_at_breakthrough,
        "late_filling_fraction": describe(late_fraction),
        "paper_parameter_capillary_number": float(capillary_number),
    }


def taylor_aris_dispersion():
    # paper:812710520472731648 validates dispersion models against DNS.
    network = op.network.Cubic(shape=[12, 2, 1], spacing=1e-4)
    network["pore.diameter"] = 4e-5
    network["throat.diameter"] = 2e-5
    network["pore.area"] = np.pi * network["pore.diameter"] ** 2 / 4
    network["throat.cross_sectional_area"] = np.pi * network["throat.diameter"] ** 2 / 4
    network["throat.diffusive_size_factors"] = (
        op.models.geometry.diffusive_size_factors.spheres_and_cylinders(network)
    )
    network["throat.hydraulic_size_factors"] = (
        op.models.geometry.hydraulic_size_factors.spheres_and_cylinders(network)
    )
    phase = op.phase.Phase(network=network)
    phase["pore.viscosity"] = 1e-3
    phase["throat.viscosity"] = 1e-3
    phase["pore.diffusivity"] = 1e-9
    phase["throat.diffusivity"] = 1e-9
    phase["throat.hydraulic_conductance"] = (
        op.models.physics.hydraulic_conductance.hagen_poiseuille(phase)
    )
    flow = op.algorithms.StokesFlow(network=network, phase=phase)
    flow.set_value_BC(pores=network.pores("left"), values=2e5)
    flow.set_value_BC(pores=network.pores("right"), values=1e5)
    flow.run(solver=op.solvers.ScipySpsolve())
    phase.update(flow.soln)
    ordinary = op.models.physics.diffusive_conductance.ordinary_diffusion(phase)
    taylor = op.models.physics.diffusive_conductance.taylor_aris_diffusion(phase)
    assert np.all(taylor >= ordinary)
    phase["throat.diffusive_conductance"] = taylor
    dispersion = op.algorithms.FickianDiffusion(network=network, phase=phase)
    dispersion.set_value_BC(pores=network.pores("left"), values=1.0)
    dispersion.set_value_BC(pores=network.pores("right"), values=0.0)
    dispersion.run(solver=op.solvers.ScipySpsolve())
    return {
        "ordinary_conductance": describe(ordinary),
        "taylor_aris_conductance": describe(taylor),
        "enhancement_ratio": describe(taylor / ordinary),
        "concentration": describe(dispersion.soln["pore.concentration"]),
    }


def methane_water_phase_properties():
    # paper:812808405046525953 uses pressure/temperature-dependent methane and
    # water phases over 21.9--51.9 MPa and 15.6--61.8 C.
    network = op.network.Cubic(shape=[6, 1, 1], spacing=1e-4)
    network["pore.diameter"] = 4e-5
    network["throat.diameter"] = 2e-5
    network["throat.diffusive_size_factors"] = (
        op.models.geometry.diffusive_size_factors.spheres_and_cylinders(network)
    )
    network["throat.hydraulic_size_factors"] = (
        op.models.geometry.hydraulic_size_factors.spheres_and_cylinders(network)
    )
    temperature = np.linspace(273.15 + 15.6, 273.15 + 61.8, network.Np)
    pressure = np.linspace(21.9e6, 51.9e6, network.Np)
    methane = op.phase.StandardGas(network=network, species="methane", name="paper_methane")
    methane["pore.temperature"] = temperature
    methane["pore.pressure"] = pressure
    methane.regenerate_models()
    water = op.phase.StandardLiquid(network=network, species="water", name="paper_water")
    water["pore.temperature"] = temperature
    water["pore.pressure"] = pressure
    water.regenerate_models()

    # Evaluate alternative public correlations relevant to the same P-T phase
    # construction. These are original OpenPNM models, not copied paper values.
    water_surface_tension = op.models.phase.surface_tension.liquid_pure_bb(
        water, T=temperature
    )
    water_thermal_sr = op.models.phase.thermal_conductivity.liquid_pure_sr(
        water, T=temperature
    )
    water_vapor_lk = op.models.phase.vapor_pressure.liquid_pure_lk(
        water, T=temperature
    )
    methane_viscosity_st = op.models.phase.viscosity.gas_pure_st(
        methane, T=temperature
    )

    # Feed the paper-condition phase values into transport calculations.
    conduits = network.conns
    methane["throat.viscosity"] = np.mean(
        methane["pore.viscosity"][conduits], axis=1
    )
    methane["throat.hydraulic_conductance"] = (
        op.models.physics.hydraulic_conductance.hagen_poiseuille(methane)
    )
    gas_flow = op.algorithms.StokesFlow(network=network, phase=methane)
    gas_flow.set_value_BC(pores=network.pores("left"), values=51.9e6)
    gas_flow.set_value_BC(pores=network.pores("right"), values=21.9e6)
    gas_flow.run(solver=op.solvers.ScipySpsolve())

    water["throat.thermal_conductivity"] = np.mean(
        water["pore.thermal_conductivity"][conduits], axis=1
    )
    water["throat.thermal_conductance"] = (
        op.models.physics.thermal_conductance.generic_thermal(water)
    )
    heat = op.algorithms.FourierConduction(network=network, phase=water)
    heat.set_value_BC(pores=network.pores("left"), values=temperature[-1])
    heat.set_value_BC(pores=network.pores("right"), values=temperature[0])
    heat.run(solver=op.solvers.ScipySpsolve())
    assert np.all(np.isfinite(gas_flow.soln["pore.pressure"]))
    return {
        "temperature_K": temperature.tolist(), "pressure_Pa": pressure.tolist(),
        "methane_density": describe(methane["pore.density"]),
        "methane_viscosity": describe(methane["pore.viscosity"]),
        "methane_thermal_conductivity": describe(methane["pore.thermal_conductivity"]),
        "methane_heat_capacity": describe(methane["pore.heat_capacity"]),
        "water_density": describe(water["pore.density"]),
        "water_viscosity": describe(water["pore.viscosity"]),
        "water_vapor_pressure": describe(water["pore.vapor_pressure"]),
        "water_surface_tension_bb": describe(water_surface_tension),
        "water_thermal_conductivity_sr": describe(water_thermal_sr),
        "water_vapor_pressure_lk": describe(water_vapor_lk),
        "methane_viscosity_st": describe(methane_viscosity_st),
        "gas_flow_rate_m3_s": float(gas_flow.rate(pores=network.pores("left"))[0]),
        "water_temperature_profile_K": np.asarray(heat.soln["pore.temperature"]).tolist(),
        "known_boundary": "methane Henry-law lookup is not used because OpenPNM 3.6.4 contains a malformed Unicode exponent for CH4",
    }


def reactive_pore_merging_topology_audit():
    # paper:811961078371057664 uses a 3-D Gabriel-tessellated network and
    # dynamic pore merging. The current public model surface provides the
    # topology/health audit that must precede such merge operations.
    rng = np.random.default_rng(202108)
    points = rng.random((100, 3))
    network = op.network.Delaunay(shape=[1.0, 1.0, 1.0], points=points)
    cluster_number = op.models.network.cluster_number(network)
    cluster_size = op.models.network.cluster_size(network)
    nearest_neighbor = op.models.network.distance_to_nearest_neighbor(network)
    furthest_neighbor = op.models.network.distance_to_furthest_neighbor(network)
    nearest_pore = op.models.network.distance_to_nearest_pore(network)
    gabriel = op.models.network.gabriel_edges(network)
    assert np.all(cluster_size > 0) and np.any(gabriel)

    # Deliberately retain the health defects that a dissolution/merge workflow
    # has to detect before updating mass and conductance bookkeeping.
    coords = np.array(
        [[0, 0, 0], [1, 0, 0], [2, 0, 0], [3, 0, 0],
         [0, 1, 0], [1, 1, 0], [5, 5, 5], [1, 0, 0]], dtype=float
    )
    conns = np.array(
        [[0, 1], [1, 0], [0, 1], [1, 1], [2, 3], [4, 5], [5, 4], [6, 99]],
        dtype=int,
    )
    unhealthy = op.network.Network(conns=conns, coords=coords, name="merge_health_fixture")
    health = {
        "bidirectional": op.models.network.bidirectional_throats(unhealthy),
        "duplicate": op.models.network.duplicate_throats(unhealthy),
        "headless": op.models.network.headless_throats(unhealthy),
        "isolated": op.models.network.isolated_pores(unhealthy),
        "looped": op.models.network.looped_throats(unhealthy),
        "reversed": op.models.network.reversed_throats(unhealthy),
        "coincident_count": op.models.network.count_coincident_pores(unhealthy),
        "coincident_indices": op.models.network.find_coincident_pores(unhealthy),
    }
    assert np.count_nonzero(health["duplicate"]) == 3
    assert np.count_nonzero(health["headless"]) == 1
    assert np.count_nonzero(health["looped"]) == 1
    assert np.count_nonzero(health["coincident_count"]) == 2
    return {
        "delaunay_pores": network.Np, "delaunay_throats": network.Nt,
        "cluster_number": describe(cluster_number), "cluster_size": describe(cluster_size),
        "nearest_neighbor": describe(nearest_neighbor), "furthest_neighbor": describe(furthest_neighbor),
        "nearest_pore": describe(nearest_pore), "gabriel_edge_count": int(np.count_nonzero(gabriel)),
        "health_boolean_counts": {
            key: int(np.count_nonzero(value)) for key, value in health.items()
            if key != "coincident_indices"
        },
        "coincident_indices": [list(map(int, values)) for values in health["coincident_indices"]],
    }


def angular_vs_round_grain_geometry():
    # paper:812451699359744001 compares angular quartz sand and round glass
    # beads before/after salt crystallization. Cube/cuboid and sphere/cylinder
    # conduit models give a controlled original-API geometry comparison.
    network = op.network.Cubic(shape=[8, 3, 1], spacing=1e-4)
    network["pore.diameter"] = 4e-5
    network["throat.diameter"] = 2e-5
    cube_lengths = op.models.geometry.conduit_lengths.cubes_and_cuboids(network)
    cube_throat_length = op.models.geometry.throat_length.cubes_and_cuboids(network)
    network["throat.length"] = cube_throat_length
    cube_pore_area = op.models.geometry.pore_cross_sectional_area.cube(network)
    cube_throat_area = op.models.geometry.throat_cross_sectional_area.cuboid(network)
    network["throat.cross_sectional_area"] = cube_throat_area
    cube_pore_volume = op.models.geometry.pore_volume.cube(network)
    cube_pore_surface = op.models.geometry.pore_surface_area.cube(network)
    cube_throat_perimeter = op.models.geometry.throat_perimeter.cuboid(network)
    cube_throat_surface = op.models.geometry.throat_surface_area.cuboid(network)
    cube_throat_volume = op.models.geometry.throat_volume.cuboid(network)
    cube_diffusive = op.models.geometry.diffusive_size_factors.cubes_and_cuboids(network)
    cube_hydraulic = op.models.geometry.hydraulic_size_factors.cubes_and_cuboids(network)

    round_lengths = op.models.geometry.conduit_lengths.spheres_and_cylinders(network)
    round_diffusive = op.models.geometry.diffusive_size_factors.spheres_and_cylinders(network)
    round_hydraulic = op.models.geometry.hydraulic_size_factors.spheres_and_cylinders(network)
    assert np.all(np.isfinite(cube_diffusive)) and np.all(np.isfinite(cube_hydraulic))

    angular_sensitivity = {}
    for family in ("cones_and_cylinders", "pyramids_and_cuboids"):
        family_lengths = getattr(op.models.geometry.conduit_lengths, family)(network)
        family_throat_length = getattr(op.models.geometry.throat_length, family)(network)
        family_diffusive = getattr(op.models.geometry.diffusive_size_factors, family)(network)
        family_hydraulic = getattr(op.models.geometry.hydraulic_size_factors, family)(network)
        network["throat.hydraulic_size_factors"] = family_hydraulic
        sensitivity_phase = op.phase.Phase(network=network, name=f"angular_{family}")
        sensitivity_phase["pore.viscosity"] = 1e-3
        sensitivity_phase["throat.viscosity"] = 1e-3
        sensitivity_phase["throat.hydraulic_conductance"] = (
            op.models.physics.hydraulic_conductance.hagen_poiseuille(sensitivity_phase)
        )
        sensitivity_flow = op.algorithms.StokesFlow(network=network, phase=sensitivity_phase)
        sensitivity_flow.set_value_BC(pores=network.pores("left"), values=1e5)
        sensitivity_flow.set_value_BC(pores=network.pores("right"), values=0.0)
        sensitivity_flow.run(solver=op.solvers.ScipySpsolve())
        angular_sensitivity[family] = {
            "conduit_lengths": describe(family_lengths),
            "throat_length": describe(family_throat_length),
            "diffusive_size_factors": describe(family_diffusive),
            "hydraulic_size_factors": describe(family_hydraulic),
            "flow_rate": float(sensitivity_flow.rate(pores=network.pores("left"))[0]),
        }

    phase = op.phase.Phase(network=network)
    phase["pore.viscosity"] = 1e-3
    phase["throat.viscosity"] = 1e-3
    phase["pore.diffusivity"] = 1e-9
    phase["throat.diffusivity"] = 1e-9
    network["throat.hydraulic_size_factors"] = cube_hydraulic
    network["throat.diffusive_size_factors"] = cube_diffusive
    phase["throat.hydraulic_conductance"] = (
        op.models.physics.hydraulic_conductance.hagen_poiseuille(phase)
    )
    phase["throat.diffusive_conductance"] = (
        op.models.physics.diffusive_conductance.ordinary_diffusion(phase)
    )
    flow = op.algorithms.StokesFlow(network=network, phase=phase)
    flow.set_value_BC(pores=network.pores("left"), values=1e5)
    flow.set_value_BC(pores=network.pores("right"), values=0.0)
    flow.run(solver=op.solvers.ScipySpsolve())
    diffusion = op.algorithms.FickianDiffusion(network=network, phase=phase)
    diffusion.set_value_BC(pores=network.pores("left"), values=1.0)
    diffusion.set_value_BC(pores=network.pores("right"), values=0.0)
    diffusion.run(solver=op.solvers.ScipySpsolve())

    # Mixed circular/square/triangular shape factors provide the angular-pore
    # conductance sensitivity used by the Valvatne-Blunt formulation.
    network["pore.area"] = cube_pore_area
    network["pore.shape_factor"] = np.resize(
        np.array([1 / (4 * np.pi), 1 / 16, np.sqrt(3) / 36]), network.Np
    )
    network["throat.shape_factor"] = np.resize(
        np.array([1 / (4 * np.pi), 1 / 16, np.sqrt(3) / 36]), network.Nt
    )
    network["throat.conduit_lengths"] = cube_lengths
    valvatne = op.models.physics.hydraulic_conductance.valvatne_blunt(phase)
    phase["throat.valvatne_conductance"] = valvatne
    valvatne_flow = op.algorithms.StokesFlow(network=network, phase=phase)
    valvatne_flow.settings.conductance = "throat.valvatne_conductance"
    valvatne_flow.set_value_BC(pores=network.pores("left"), values=1e5)
    valvatne_flow.set_value_BC(pores=network.pores("right"), values=0.0)
    valvatne_flow.run(solver=op.solvers.ScipySpsolve())
    return {
        "cube_conduit_lengths": describe(cube_lengths),
        "cube_throat_length": describe(cube_throat_length),
        "cube_pore_area": describe(cube_pore_area),
        "cube_throat_area": describe(cube_throat_area),
        "cube_pore_volume": describe(cube_pore_volume),
        "cube_pore_surface": describe(cube_pore_surface),
        "cube_throat_perimeter": describe(cube_throat_perimeter),
        "cube_throat_surface": describe(cube_throat_surface),
        "cube_throat_volume": describe(cube_throat_volume),
        "cube_diffusive_size_factors": describe(cube_diffusive),
        "cube_hydraulic_size_factors": describe(cube_hydraulic),
        "round_conduit_lengths": describe(round_lengths),
        "round_diffusive_size_factors": describe(round_diffusive),
        "round_hydraulic_size_factors": describe(round_hydraulic),
        "angular_shape_sensitivity": angular_sensitivity,
        "flow_rate": float(flow.rate(pores=network.pores("left"))[0]),
        "diffusive_rate": float(diffusion.rate(pores=network.pores("left"))[0]),
        "valvatne_blunt_conductance": describe(valvatne),
        "valvatne_blunt_flow_rate": float(valvatne_flow.rate(pores=network.pores("left"))[0]),
    }


def patterned_wettability_relative_diffusivity():
    # paper:812596822282338305 introduces the sinusoidal meniscus model and
    # computes relative gas diffusivity under patterned wettability.
    network = op.network.Cubic(shape=[12, 5, 1], spacing=20e-6)
    network["pore.diameter"] = 14e-6
    network["throat.diameter"] = 8e-6
    network["throat.touch_length"] = 2e-6
    network["throat.diffusive_size_factors"] = (
        op.models.geometry.diffusive_size_factors.spheres_and_cylinders(network)
    )
    gas = op.phase.Phase(network=network)
    gas["pore.diffusivity"] = 2e-5
    gas["throat.diffusivity"] = 2e-5
    gas["throat.surface_tension"] = 0.072
    # Alternating hydrophilic/hydrophobic bands are the paper's design variable.
    throat_midpoints = network.coords[network.conns].mean(axis=1)
    gas["throat.contact_angle"] = np.where(
        (np.floor(throat_midpoints[:, 0] / (3 * 20e-6)).astype(int) % 2) == 0,
        80.0,
        120.0,
    )
    sinusoidal_max = op.models.physics.meniscus.sinusoidal(
        gas, mode="max", r_toroid=5e-6
    )
    sinusoidal_touch = op.models.physics.meniscus.sinusoidal(
        gas, mode="touch", r_toroid=5e-6
    )
    base_conductance = op.models.physics.diffusive_conductance.generic_diffusive(gas)
    gas["throat.diffusive_conductance"] = base_conductance
    gas["pore.occupancy"] = 1.0
    # A deterministic liquid-filled central band blocks part of the gas phase.
    central_pores = np.abs(network.coords[:, 0] - np.mean(network.coords[:, 0])) < 1.1 * 20e-6
    gas["pore.occupancy"][central_pores & (network.coords[:, 1] > np.mean(network.coords[:, 1]))] = 0.0
    gas["throat.occupancy"] = np.min(gas["pore.occupancy"][network.conns], axis=1)
    strict = op.models.physics.multiphase.conduit_conductance(
        gas, throat_conductance="throat.diffusive_conductance", mode="strict"
    )
    medium = op.models.physics.multiphase.conduit_conductance(
        gas, throat_conductance="throat.diffusive_conductance", mode="medium"
    )
    loose = op.models.physics.multiphase.conduit_conductance(
        gas, throat_conductance="throat.diffusive_conductance", mode="loose"
    )

    def rate(conductance):
        gas["throat.test_conductance"] = conductance
        alg = op.algorithms.FickianDiffusion(network=network, phase=gas)
        alg.settings.conductance = "throat.test_conductance"
        alg.set_value_BC(pores=network.pores("left"), values=1.0)
        alg.set_value_BC(pores=network.pores("right"), values=0.0)
        alg.run(solver=op.solvers.ScipySpsolve())
        return float(alg.rate(pores=network.pores("left"))[0])

    dry_rate = rate(base_conductance)
    strict_rate = rate(strict)
    medium_rate = rate(medium)
    loose_rate = rate(loose)
    assert 0 < strict_rate <= medium_rate <= loose_rate <= dry_rate
    gas["pore.strict_rate"] = strict_rate
    gas["pore.dry_rate"] = dry_rate
    strict_relative = op.models.misc.fraction(
        gas, numerator="pore.strict_rate", denominator="pore.dry_rate"
    )
    return {
        "sinusoidal_max_pa": describe(sinusoidal_max),
        "sinusoidal_touch_pa": describe(sinusoidal_touch),
        "base_diffusive_conductance": describe(base_conductance),
        "strict_conductance": describe(strict),
        "medium_conductance": describe(medium),
        "loose_conductance": describe(loose),
        "relative_diffusivity": {
            "strict": strict_rate / dry_rate,
            "medium": medium_rate / dry_rate,
            "loose": loose_rate / dry_rate,
        },
        "strict_relative_via_model": describe(strict_relative),
    }


def co2_methane_binary_gas():
    # paper:1277121221477007366 studies CO2 storage and methane recovery in
    # deep shale. A binary gas mixture at reservoir P-T conditions exercises
    # the current OpenPNM mixture-property route before pore-network transport.
    network = op.network.Cubic(shape=[8, 1, 1], spacing=1e-7)
    network["pore.diameter"] = 5e-8
    network["throat.diameter"] = 2e-8
    network["throat.diffusive_size_factors"] = (
        op.models.geometry.diffusive_size_factors.spheres_and_cylinders(network)
    )
    co2 = op.phase.StandardGas(
        network=network, species="carbon dioxide", name="paper_co2"
    )
    methane = op.phase.StandardGas(
        network=network, species="methane", name="paper_ch4"
    )
    mixture = op.phase.BinaryGas(
        network=network, components=[co2, methane], name="paper_co2_ch4"
    )
    temperature = np.linspace(330.0, 370.0, network.Np)
    pressure = np.linspace(25e6, 40e6, network.Np)
    for phase in (co2, methane, mixture):
        phase["pore.temperature"] = temperature
        phase["pore.pressure"] = pressure
    for phase in (co2, methane):
        phase.regenerate_models()
    mixture["pore.mole_fraction.paper_co2"] = np.linspace(0.2, 0.8, network.Np)
    mixture["pore.mole_fraction.paper_ch4"] = 1.0 - mixture["pore.mole_fraction.paper_co2"]
    mixture.regenerate_models()
    assert mixture.check_mixture_health()
    mixture["throat.diffusivity"] = np.mean(
        mixture["pore.diffusivity"][network.conns], axis=1
    )
    mixture["throat.diffusive_conductance"] = (
        op.models.physics.diffusive_conductance.ordinary_diffusion(mixture)
    )
    transport = op.algorithms.FickianDiffusion(network=network, phase=mixture)
    transport.set_value_BC(pores=network.pores("left"), values=0.8)
    transport.set_value_BC(pores=network.pores("right"), values=0.2)
    transport.run(solver=op.solvers.ScipySpsolve())
    return {
        "co2_mole_fraction": mixture["pore.mole_fraction.paper_co2"].tolist(),
        "mixture_density": describe(mixture["pore.density"]),
        "mixture_viscosity": describe(mixture["pore.viscosity"]),
        "mixture_thermal_conductivity": describe(mixture["pore.thermal_conductivity"]),
        "mixture_heat_capacity": describe(mixture["pore.heat_capacity"]),
        "binary_diffusivity": describe(mixture["pore.diffusivity"]),
        "transport_profile": np.asarray(transport.soln["pore.concentration"]).tolist(),
    }


def random_network_size_ensemble():
    # paper:812808405046525953 repeats each stochastic pore/throat-size case
    # 20 times. This local ensemble exercises the public distribution APIs and
    # records the induced permeability spread on a smaller network.
    from scipy import stats

    network = op.network.Cubic(shape=[10, 10, 1], spacing=1e-4)
    network["pore.seed"] = op.models.geometry.pore_seed.random(
        network, seed=21, num_range=[0.05, 0.95]
    )
    correlated_seed = op.models.geometry.pore_seed.spatially_correlated(
        network, weights=[1, 1, 0]
    )
    pore_sizes = {
        "normal": op.models.geometry.pore_size.normal(
            network, scale=8e-6, loc=3e-5
        ),
        "weibull": op.models.geometry.pore_size.weibull(
            network, shape=2.0, scale=1e-5, loc=2e-5
        ),
        "lognormal": op.models.geometry.pore_size.generic_distribution(
            network, func=stats.lognorm(s=0.25, scale=3e-5)
        ),
        "uniform": op.models.geometry.pore_size.random(
            network, seed=22, num_range=[2e-5, 5e-5]
        ),
    }
    largest = op.models.geometry.pore_size.largest_sphere(network, iters=3)
    network["pore.diameter"] = pore_sizes["normal"]
    network["throat.seed"] = op.models.geometry.throat_seed.from_neighbor_pores(network)
    random_throat_seed = op.models.geometry.throat_seed.random(network, seed=23)
    throat_sizes = {
        "normal": op.models.geometry.throat_size.normal(
            network, scale=4e-6, loc=1e-5
        ),
        "weibull": op.models.geometry.throat_size.weibull(
            network, shape=2.0, scale=5e-6, loc=8e-6
        ),
        "lognormal": op.models.geometry.throat_size.generic_distribution(
            network, func=stats.lognorm(s=0.2, scale=1.5e-5)
        ),
        "uniform": op.models.geometry.throat_size.random(
            network, seed=24, num_range=[5e-6, 2e-5]
        ),
        "neighbor": 0.5 * op.models.geometry.throat_size.from_neighbor_pores(network),
    }

    flow_rates = {}
    for name in ("normal", "weibull", "lognormal", "uniform"):
        network["pore.diameter"] = pore_sizes[name]
        network["throat.diameter"] = throat_sizes[name]
        network["pore.volume"] = op.models.geometry.pore_volume.sphere(network)
        network["throat.cross_sectional_area"] = (
            np.pi * network["throat.diameter"] ** 2 / 4
        )
        network["throat.hydraulic_size_factors"] = (
            op.models.geometry.hydraulic_size_factors.spheres_and_cylinders(network)
        )
        phase = op.phase.Phase(network=network, name=f"ensemble_{name}")
        phase["pore.viscosity"] = 1e-3
        phase["throat.viscosity"] = 1e-3
        phase["throat.hydraulic_conductance"] = (
            op.models.physics.hydraulic_conductance.hagen_poiseuille(phase)
        )
        flow = op.algorithms.StokesFlow(network=network, phase=phase)
        flow.set_value_BC(pores=network.pores("left"), values=1e5)
        flow.set_value_BC(pores=network.pores("right"), values=0.0)
        flow.run(solver=op.solvers.ScipySpsolve())
        flow_rates[name] = float(flow.rate(pores=network.pores("left"))[0])

    # Round-trip equivalent diameters and neighbor-throat mapping are part of
    # the same geometry preparation workflow.
    equivalent_pore = op.models.geometry.pore_size.equivalent_diameter(network)
    equivalent_throat = op.models.geometry.throat_size.equivalent_diameter(network)
    from_throats = op.models.geometry.pore_size.from_neighbor_throats(
        network, prop="throat.diameter", mode="max"
    )
    rates = np.asarray(list(flow_rates.values()))
    return {
        "pore_sizes": {key: describe(value) for key, value in pore_sizes.items()},
        "throat_sizes": {key: describe(value) for key, value in throat_sizes.items()},
        "correlated_seed": describe(correlated_seed),
        "random_throat_seed": describe(random_throat_seed),
        "largest_sphere": describe(largest),
        "equivalent_pore_diameter": describe(equivalent_pore),
        "equivalent_throat_diameter": describe(equivalent_throat),
        "pore_size_from_neighbor_throats": describe(from_throats),
        "flow_rates_m3_s": flow_rates,
        "flow_rate_mean": float(rates.mean()),
        "flow_rate_coefficient_of_variation": float(rates.std() / rates.mean()),
    }


def direct_ad_geometry_case_matrix():
    # Existing paper mappings: 2-D Nernst-Planck/dispersion networks,
    # angular-vs-round grains, non-circular shear-thinning conduits, reactive
    # dissolution surface/volume bookkeeping, and thin-layer diffusivity.
    network = op.network.Cubic(shape=[8, 4, 1], spacing=1e-4)
    network["pore.diameter"] = 4e-5
    network["throat.diameter"] = 1e-5
    family_results = {}
    for family in (
        "circles_and_rectangles",
        "squares_and_rectangles",
        "trapezoids_and_rectangles",
    ):
        lengths = getattr(op.models.geometry.conduit_lengths, family)(network)
        throat_length = getattr(op.models.geometry.throat_length, family)(network)
        diffusive = getattr(op.models.geometry.diffusive_size_factors, family)(network)
        hydraulic = getattr(op.models.geometry.hydraulic_size_factors, family)(network)
        network["throat.diffusive_size_factors"] = diffusive
        network["throat.hydraulic_size_factors"] = hydraulic
        phase = op.phase.Phase(network=network, name=f"direct_ad_{family}")
        phase["pore.diffusivity"] = 1e-9
        phase["throat.diffusivity"] = 1e-9
        phase["pore.viscosity"] = 1e-3
        phase["throat.viscosity"] = 1e-3
        phase["throat.diffusive_conductance"] = (
            op.models.physics.diffusive_conductance.ordinary_diffusion(phase)
        )
        phase["throat.hydraulic_conductance"] = (
            op.models.physics.hydraulic_conductance.hagen_poiseuille(phase)
        )
        flow = op.algorithms.StokesFlow(network=network, phase=phase)
        flow.set_value_BC(pores=network.pores("left"), values=1e5)
        flow.set_value_BC(pores=network.pores("right"), values=0.0)
        flow.run(solver=op.solvers.ScipySpsolve())
        diffusion = op.algorithms.FickianDiffusion(network=network, phase=phase)
        diffusion.set_value_BC(pores=network.pores("left"), values=1.0)
        diffusion.set_value_BC(pores=network.pores("right"), values=0.0)
        diffusion.run(solver=op.solvers.ScipySpsolve())
        family_results[family] = {
            "conduit_lengths": describe(lengths),
            "throat_length": describe(throat_length),
            "diffusive_size_factors": describe(diffusive),
            "hydraulic_size_factors": describe(hydraulic),
            "flow_rate": float(flow.rate(pores=network.pores("left"))[0]),
            "diffusive_rate": float(diffusion.rate(pores=network.pores("left"))[0]),
        }

    ncyl_diffusive = op.models.geometry.diffusive_size_factors.ncylinders_in_series(
        network, n=7
    )
    ncyl_hydraulic = op.models.geometry.hydraulic_size_factors.ncylinders_in_series(
        network, n=7
    )
    pore_cross_sections = {
        name: describe(getattr(op.models.geometry.pore_cross_sectional_area, name)(network))
        for name in ("circle", "cone", "sphere", "square")
    }
    network["throat.length"] = np.full(network.Nt, 6e-5)
    network["throat.cross_sectional_area"] = (
        op.models.geometry.throat_cross_sectional_area.rectangle(network)
    )
    pore_surface_areas = {
        name: describe(getattr(op.models.geometry.pore_surface_area, name)(network))
        for name in ("circle", "sphere", "square")
    }
    pore_volumes = {
        name: describe(getattr(op.models.geometry.pore_volume, name)(network))
        for name in ("circle", "square")
    }
    network["pore.volume"] = np.pi * network["pore.diameter"] ** 3 / 6
    network["throat.volume"] = (
        network["throat.cross_sectional_area"] * network["throat.length"]
    )
    effective_volume = op.models.geometry.pore_volume.effective(network)
    network["throat.perimeter"] = op.models.geometry.throat_perimeter.rectangle(network)
    network["throat.indiameter"] = network["throat.diameter"]
    capillary_shape = {
        "jenkins_rao": describe(
            op.models.geometry.throat_capillary_shape_factor.jenkins_rao(network)
        ),
        "mason_morrow": describe(
            op.models.geometry.throat_capillary_shape_factor.mason_morrow(network)
        ),
    }
    throat_centroid = op.models.geometry.throat_centroid.pore_coords(network)
    throat_perimeters = {
        "cylinder": describe(op.models.geometry.throat_perimeter.cylinder(network)),
        "rectangle": describe(network["throat.perimeter"]),
    }
    throat_surface_areas = {
        "cylinder": describe(op.models.geometry.throat_surface_area.cylinder(network)),
        "extrusion": describe(op.models.geometry.throat_surface_area.extrusion(network)),
        "rectangle": describe(op.models.geometry.throat_surface_area.rectangle(network)),
    }
    throat_vector = op.models.geometry.throat_vector.pore_to_pore(network)
    throat_volumes = {
        "extrusion": describe(op.models.geometry.throat_volume.extrusion(network)),
        "rectangle": describe(op.models.geometry.throat_volume.rectangle(network)),
    }
    return {
        "shape_family_transport": family_results,
        "ncylinders_diffusive_size_factors": describe(ncyl_diffusive),
        "ncylinders_hydraulic_size_factors": describe(ncyl_hydraulic),
        "pore_cross_sections": pore_cross_sections,
        "pore_surface_areas": pore_surface_areas,
        "pore_volumes": pore_volumes,
        "effective_pore_volume": describe(effective_volume),
        "capillary_shape_factors": capillary_shape,
        "throat_centroid": describe(throat_centroid),
        "throat_perimeters": throat_perimeters,
        "throat_surface_areas": throat_surface_areas,
        "throat_vector": describe(throat_vector),
        "throat_volumes": throat_volumes,
    }


def sparse_solver_consistency():
    # paper:812643038491836417 solves coupled sparse systems on ~10^4-pore
    # networks and controls solver choice in the PNM/FEM comparison. A smaller
    # local network compares the concrete solver APIs available in this env.
    network = op.network.Cubic(shape=[20, 20, 5], spacing=1.0)
    phase = op.phase.Phase(network=network)
    phase["throat.diffusive_conductance"] = 1.0

    def solve_with(solver):
        algorithm = op.algorithms.FickianDiffusion(network=network, phase=phase)
        algorithm.set_value_BC(pores=network.pores("left"), values=1.0)
        algorithm.set_value_BC(pores=network.pores("right"), values=0.0)
        algorithm.run(solver=solver)
        solution = np.asarray(algorithm.soln["pore.concentration"])
        residual = float(np.linalg.norm(algorithm.A @ solution - algorithm.b, ord=np.inf))
        return solution, residual

    reference, reference_residual = solve_with(op.solvers.ScipySpsolve())
    results = {}
    for name, solver, tolerance in (
        ("pardiso", op.solvers.PardisoSpsolve(), 2e-10),
        ("pyamg", op.solvers.PyamgRugeStubenSolver(tol=1e-10, maxiter=5000), 2e-8),
        ("scipy_cg", op.solvers.ScipyCG(tol=1e-10, maxiter=5000), 2e-8),
    ):
        solution, residual = solve_with(solver)
        error = float(np.max(np.abs(solution - reference)))
        assert error < tolerance
        results[name] = {
            "solution": describe(solution),
            "max_abs_error_vs_spsolve": error,
            "residual_inf": residual,
        }
    return {
        "network_pores": network.Np,
        "network_throats": network.Nt,
        "reference": describe(reference),
        "reference_residual_inf": reference_residual,
        "solvers": results,
        "petsc_status": "not_run: petsc4py is absent; PETSc solve is not counted as covered",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()
    payload = {
        "schema_version": "openpnm-paper-derived-original-v1",
        "software": {"name": "openpnm", "version": op.__version__},
        "paper_sources": [
            {"paper_id": "paper:812643038491836417", "doi": "10.1016/j.cageo.2020.104505"},
            {"paper_id": "paper:812710520472731648", "doi": "10.1016/j.jconhyd.2019.103578"},
            {"paper_id": "paper:811169541919866880", "doi": "10.1002/fuce.201500168"},
            {"paper_id": "paper:812755568333684736", "doi": "10.1016/j.petrol.2019.106253"},
            {"paper_id": "paper:841100936381202432", "doi": "10.1016/j.ces.2023.118577"},
            {"paper_id": "paper:814591640948703234", "doi": "10.1149/06917.0121ecst"},
            {"paper_id": "paper:813115876298457088", "doi": "10.1016/j.cej.2017.07.139"},
            {"paper_id": "paper:812541461558984708", "doi": "10.1149/1945-7111/ac5e46"},
            {"paper_id": "paper:814508946856345601", "doi": "10.1016/j.electacta.2016.06.121"},
            {"paper_id": "paper:812808405046525953", "doi": "10.1016/j.petrol.2019.01.081"},
            {"paper_id": "paper:811961078371057664", "doi": "10.1016/j.advwatres.2021.104014"},
            {"paper_id": "paper:812451699359744001", "doi": "10.1016/j.jhydrol.2021.126427"},
            {"paper_id": "paper:812596822282338305", "doi": "10.1149/1945-7111/ab9d61"},
            {"paper_id": "paper:1277121221477007366", "doi": "10.1016/j.ijggc.2026.104716"},
        ],
        "charged_and_salinity_transport": charged_and_salinity_transport(),
        "fuel_cell_drainage_and_invasion": fuel_cell_drainage_and_invasion(),
        "reaction_diffusion": reaction_diffusion(),
        "thermal_and_knudsen_transport": thermal_and_knudsen_transport(),
        "redox_flow_battery_electrochemistry": redox_flow_battery_electrochemistry(),
        "purcell_toroid_invasion": purcell_toroid_invasion(),
        "taylor_aris_dispersion": taylor_aris_dispersion(),
        "methane_water_phase_properties": methane_water_phase_properties(),
        "reactive_pore_merging_topology_audit": reactive_pore_merging_topology_audit(),
        "angular_vs_round_grain_geometry": angular_vs_round_grain_geometry(),
        "patterned_wettability_relative_diffusivity": patterned_wettability_relative_diffusivity(),
        "co2_methane_binary_gas": co2_methane_binary_gas(),
        "random_network_size_ensemble": random_network_size_ensemble(),
        "direct_ad_geometry_case_matrix": direct_ad_geometry_case_matrix(),
        "sparse_solver_consistency": sparse_solver_consistency(),
        "candidate": {"imports": 0, "calls": 0},
        "status": "PASS",
    }
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print("OpenPNM paper-derived integrations: PASS")


if __name__ == "__main__":
    main()
