// SPDX-License-Identifier: Apache-2.0
//
// Candidate-independent public fixture probe for AutoDock Vina 1.2.7.
// This program is compiled against the exact original Host source.  It uses
// the Host PDBQT parser, XS typing, topology exclusions, conformation setter,
// non-cache interaction rule, table evaluator, and Cartesian derivatives.

#include <bits/stdc++.h>

#define private public
#include "vina.h"
#undef private

// The value probe is single-threaded.  Providing this definition avoids a
// libboost_thread dependency while preserving Vina's constructor contract.
namespace boost {
unsigned thread::hardware_concurrency() noexcept { return 1u; }
}  // namespace boost

namespace {

struct fixture_atom {
    std::string bank;
    sz host_index;
    vec xyz;
    sz xs;
};

struct fixture_pair {
    sz a;
    sz b;
    std::string kind;
    sz host_a;
    sz host_b;
};

struct fixture_graph {
    std::vector<fixture_atom> atoms;
    std::vector<fixture_pair> pairs;
    std::vector<sz> movable_fixture_indices;
};

void fail(const std::string& message) {
    std::cerr << message << '\n';
    std::exit(2);
}

bool skipped_by_non_cache(sz xs) {
    return xs == XS_TYPE_G0 || xs == XS_TYPE_G1 || xs == XS_TYPE_G2 ||
           xs == XS_TYPE_G3;
}

fixture_graph make_graph(const Vina& v) {
    const model& m = v.m_model;
    const fl cutoff_sqr = v.m_precalculated_byatom.cutoff_sqr();
    const fl max_cutoff_sqr = v.m_precalculated_byatom.max_cutoff_sqr();
    if (!v.m_non_cache.within(m))
        fail("fixture conformation is outside the explicit non-cache box");

    fixture_graph out;
    std::vector<sz> movable_map(m.num_movable_atoms(), std::numeric_limits<sz>::max());
    std::vector<sz> grid_map(m.grid_atoms.size(), std::numeric_limits<sz>::max());

    for (sz i = 0; i < m.num_movable_atoms(); ++i) {
        const sz xs = m.atoms[i].get(atom_type::XS);
        if (xs >= XS_TYPE_SIZE) continue;
        movable_map[i] = out.atoms.size();
        out.movable_fixture_indices.push_back(out.atoms.size());
        out.atoms.push_back({"movable", i, m.coords[i], xs});
    }
    for (sz i = 0; i < m.grid_atoms.size(); ++i) {
        const sz xs = m.grid_atoms[i].get(atom_type::XS);
        if (xs >= XS_TYPE_SIZE) continue;
        grid_map[i] = out.atoms.size();
        out.atoms.push_back({"grid", i, m.grid_atoms[i].coords, xs});
    }

    auto add_model_pairs = [&](const interacting_pairs& pairs,
                               const std::string& kind,
                               fl active_cutoff_sqr) {
        for (const interacting_pair& pair : pairs) {
            if (pair.a >= movable_map.size() || pair.b >= movable_map.size())
                fail("non-grid Host pair references a non-movable atom");
            const sz a = movable_map[pair.a];
            const sz b = movable_map[pair.b];
            if (a == std::numeric_limits<sz>::max() ||
                b == std::numeric_limits<sz>::max())
                continue;
            if (vec_distance_sqr(m.coords[pair.a], m.coords[pair.b]) <
                active_cutoff_sqr)
                out.pairs.push_back({a, b, kind, pair.a, pair.b});
        }
    };

    for (const ligand& lig : m.ligands)
        add_model_pairs(lig.pairs, "ligand_internal", cutoff_sqr);
    add_model_pairs(m.inter_pairs, "inter_movable", cutoff_sqr);
    add_model_pairs(m.other_pairs, "other_movable", cutoff_sqr);
    add_model_pairs(m.glue_pairs, "glue", max_cutoff_sqr);

    for (sz i = 0; i < m.num_movable_atoms(); ++i) {
        const sz type_i = m.atoms[i].get(atom_type::XS);
        if (type_i >= XS_TYPE_SIZE || skipped_by_non_cache(type_i)) continue;
        const sz a = movable_map[i];
        if (a == std::numeric_limits<sz>::max()) continue;
        for (sz j = 0; j < m.grid_atoms.size(); ++j) {
            const sz type_j = m.grid_atoms[j].get(atom_type::XS);
            if (type_j >= XS_TYPE_SIZE) continue;
            if (vec_distance_sqr(m.coords[i], m.grid_atoms[j].coords) < cutoff_sqr)
                out.pairs.push_back(
                    {a, grid_map[j], "movable_grid", i, j});
        }
    }

    return out;
}

void print_vec(const vec& value) {
    std::cout << '[' << value[0] << ',' << value[1] << ',' << value[2] << ']';
}

void print_graph(const fixture_graph& graph) {
    std::cout << "{\"atoms\":[";
    for (sz i = 0; i < graph.atoms.size(); ++i) {
        const fixture_atom& atom = graph.atoms[i];
        if (i) std::cout << ',';
        std::cout << "{\"bank\":\"" << atom.bank
                  << "\",\"host_index\":" << atom.host_index
                  << ",\"xs\":" << atom.xs << ",\"xyz\":";
        print_vec(atom.xyz);
        std::cout << '}';
    }
    std::cout << "],\"pairs\":[";
    for (sz i = 0; i < graph.pairs.size(); ++i) {
        const fixture_pair& pair = graph.pairs[i];
        if (i) std::cout << ',';
        std::cout << "{\"a\":" << pair.a << ",\"b\":" << pair.b
                  << ",\"host_a\":" << pair.host_a
                  << ",\"host_b\":" << pair.host_b
                  << ",\"kind\":\"" << pair.kind << "\"}";
    }
    std::cout << "]}";
}

fl exact_pair_value(const Vina& v, const fixture_graph& graph) {
    fl value = 0.0;
    for (const fixture_pair& pair : graph.pairs) {
        const fixture_atom& a = graph.atoms[pair.a];
        const fixture_atom& b = graph.atoms[pair.b];
        value += v.m_scoring_function->eval(
            a.xs, b.xs, std::sqrt(vec_distance_sqr(a.xyz, b.xyz)));
    }
    return value;
}

}  // namespace

int main(int argc, char** argv) {
    if (argc != 20) {
        std::cerr
            << "usage: probe FAMILY RECEPTOR LIGAND CX CY CZ SX SY SZ SPACING "
               "PX PY PZ RX RY RZ TORSION EXPECTED_MOVABLE EXPECTED_GRID\n";
        return 2;
    }
    const std::string family = argv[1];
    if (family != "vina" && family != "vinardo")
        fail("family must be vina or vinardo");

    const std::string receptor = argv[2];
    const std::string ligand = argv[3];
    const double cx = std::atof(argv[4]);
    const double cy = std::atof(argv[5]);
    const double cz = std::atof(argv[6]);
    const double sx = std::atof(argv[7]);
    const double sy = std::atof(argv[8]);
    const double sz_box = std::atof(argv[9]);
    const double spacing = std::atof(argv[10]);
    const double px = std::atof(argv[11]);
    const double py = std::atof(argv[12]);
    const double pz = std::atof(argv[13]);
    const double rx = std::atof(argv[14]);
    const double ry = std::atof(argv[15]);
    const double rz = std::atof(argv[16]);
    const double torsion = std::atof(argv[17]);
    const sz expected_movable = std::strtoull(argv[18], nullptr, 10);
    const sz expected_grid = std::strtoull(argv[19], nullptr, 10);

    Vina v(family, 1, 17, 0, false);
    v.set_receptor(receptor, std::string());
    v.set_ligand_from_file(ligand);
    v.compute_vina_maps(cx, cy, cz, sx, sy, sz_box, spacing, false);
    conf c = v.m_model.get_initial_conf();
    if (c.ligands.size() != 1 || c.ligands[0].torsions.size() != 1)
        fail("fixture requires exactly one ligand and one Host torsion");
    c.ligands[0].rigid.position = vec(px, py, pz);
    c.ligands[0].rigid.orientation = angle_to_quaternion(vec(rx, ry, rz));
    c.ligands[0].torsions[0] = torsion;
    v.m_model.set(c);

    if (v.m_model.num_movable_atoms() != expected_movable ||
        v.m_model.grid_atoms.size() != expected_grid)
        fail("Host parser atom count differs from the pinned fixture contract");

    const fixture_graph graph = make_graph(v);
    const fl direct_value = exact_pair_value(v, graph);
    const vec authentic_v(1000.0, 1000.0, 1000.0);
    change gradient(v.m_model.get_size());
    const fl value = v.m_model.eval_deriv(
        v.m_precalculated_byatom, v.m_non_cache, authentic_v, gradient);

    std::cout << std::setprecision(17);
    std::cout << "{\"family\":\"" << family << "\",\"graph\":";
    print_graph(graph);
    std::cout << ",\"host_exact_direct_pair_value\":" << direct_value
              << ",\"host_movable_gradient\":[";
    bool first = true;
    for (sz fixture_index : graph.movable_fixture_indices) {
        const fixture_atom& atom = graph.atoms[fixture_index];
        if (!first) std::cout << ',';
        std::cout << "{\"fixture_index\":" << fixture_index
                  << ",\"gradient\":";
        print_vec(v.m_model.minus_forces[atom.host_index]);
        std::cout << '}';
        first = false;
    }
    std::cout << "],\"host_value\":" << value << "}\n";
    return 0;
}
