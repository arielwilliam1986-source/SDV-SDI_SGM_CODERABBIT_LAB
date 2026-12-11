"""Piloto aislado Inv4 §3.3 Método 1B y §6. Solo mask_stft.

render_consensus(manifest_path, out_dir) usa la geometría, listas de votos y
procedencia WAV de Inv2. Cada branch_sdv/branch_sdi declara los campos de
_config, con prior_weights indexado por ID, en dos mapas L y R. band_edges son
límites de bins (exclusivo superior); window_frames es longitud y paso de la
ventana macro. Este perfil usa bloques contiguos sin suavizado ni interpolación.

support_ref, opcional, apunta a un registro local de criterio de suficiencia:
status=APPROVED, role, profile=_support_profile(config), min_observations
(entero positivo) y evidence_ref local. Se cotejan perfil y hashes; el registro
acredita una decisión documental, no valida independencia de celdas. Sin
respaldo se usa el prior, sin inferir suficiencia del mero conteo de bins.

No hay valores calibrados por defecto. Epsilon de projected_real está en
potencia espectral; el de magnitude_ratio, en amplitud espectral. min_variance_floor,
deg_variance_tol y tau_unc están en unidades de máscara al cuadrado;
mix_energy_floor, en potencia de la STFT del Mix. Los presupuestos, tolerancias
y demás escalas explícitas son de perfil experimental, pendientes de evaluar.
"""

from __future__ import annotations

from collections import Counter
from contextlib import ExitStack
import hashlib
import math
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
import soundfile as sf

import consenso_inv1 as io
from consenso_inv2 import GRID, _admit, _mask
from motor_base import OLA, stft

VERSION = "0.1.0-pilot"
MODE = {
    "stat_mode": "cov_gls_simplex",
    "calibration_source": "blind_per_window",
    "fusion_domain": "mask_stft",
    "shrinkage_mode": "fixed_delta",
}
ROLES = (("sdv", "instrumental", "inst_estimates"), ("sdi", "vocal", "voc_estimates"))
CHANNELS = ("L", "R")


def _number(value, field, *, minimum=0.0, strict=True):
    if type(value) not in (int, float):
        raise ValueError(f"{field}: número requerido.")
    try:
        value = float(value)
    except OverflowError as exc:
        raise ValueError(f"{field}: valor no representable.") from exc
    if not math.isfinite(value) or value < minimum or (strict and value == minimum):
        raise ValueError(f"{field}: valor no finito o fuera de rango.")
    return value


def _integer(value, field):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{field}: entero estrictamente positivo requerido.")
    return value


def _support_profile(config, ids):
    return {
        "grid": GRID, "band_edges": config["band_edges"],
        "window_frames": config["window_frames"], "mix_energy_floor": config["mix_energy_floor"],
        "mask_extraction_mode": config["mask_extraction_mode"], "epsilon": config["epsilon"],
        "counting_rule": "all_cells_in_active_window_band", "vote_order": ids,
    }


def _config(raw, ids, role, root, fingerprints, cache):
    raw = io._object(raw, "configuración de Inv4")
    positive = {
        "epsilon", "mix_energy_floor", "tau_unc", "shrinkage_delta",
        "min_variance_floor", "deg_variance_tol", "min_model_weight",
        "max_cov_cond", "sum_tol", "kkt_tol",
    }
    required = set(MODE) | positive | {
        "mask_extraction_mode", "window_frames", "band_edges", "prior_weights",
        "prior_shrinkage_gamma", "max_iters",
    }
    if not required <= set(raw) <= required | {"support_ref"}:
        raise ValueError("Configuración incompleta o ajena al piloto 1B.")
    if any(raw[key] != val for key, val in MODE.items()):
        raise ValueError("Solo Método 1B, mask_stft, fixed_delta y modo ciego.")
    if raw["mask_extraction_mode"] not in ("projected_real", "magnitude_ratio"):
        raise ValueError("Extracción de máscara no admitida.")
    config = {**raw, **{key: _number(raw[key], key) for key in sorted(positive)}}
    k = len(ids)
    if (config["shrinkage_delta"] > 1 or config["min_model_weight"] > 1 / k or
            config["max_cov_cond"] < 1 or config["sum_tol"] >= config["min_model_weight"]):
        raise ValueError("Restricciones de regularización, condición o simplex incompatibles.")
    config["prior_shrinkage_gamma"] = _number(raw["prior_shrinkage_gamma"],
                                             "prior_shrinkage_gamma", strict=False)
    for field in ("max_iters", "window_frames"):
        config[field] = _integer(raw[field], field)
    edges = raw["band_edges"]
    if (not isinstance(edges, list) or len(edges) < 2 or
            any(type(edge) is not int for edge in edges) or edges[0] != 0 or
            edges[-1] != io.FFT // 2 + 1 or any(a >= b for a, b in zip(edges, edges[1:]))):
        raise ValueError("band_edges debe particionar exactamente los bins de la STFT.")
    priors = io._object(raw["prior_weights"], "prior_weights L/R")
    if set(priors) != set(CHANNELS):
        raise ValueError("Declarar un prior por canal.")
    config["prior_weights"] = {}
    for ch in CHANNELS:
        prior = io._object(priors[ch], f"prior {ch}")
        if set(prior) != set(ids):
            raise ValueError(f"{ch}: declarar peso explícito para cada voto y ningún otro.")
        vector = {key: _number(prior[key], key, minimum=config["min_model_weight"], strict=False)
                  for key in ids}
        if (any(w > 1 for w in vector.values()) or
                abs(math.fsum(vector.values()) - 1.0) > config["sum_tol"]):
            raise ValueError(f"{ch}: prior fuera del simplex con piso.")
        config["prior_weights"][ch] = vector

    config["support_status"] = "MISSING"
    config["min_observations"] = None
    if "support_ref" in raw:
        support = io._record(root, raw["support_ref"], fingerprints, cache, "support_ref")
        if (support.get("status") != "APPROVED" or support.get("role") != role or
                support.get("profile") != _support_profile(config, ids)):
            raise ValueError("El registro de suficiencia no corresponde al perfil aprobado.")
        ref = io._local_file(root, support.get("evidence_ref"), "support evidence_ref")
        digest = io.digest(ref)
        if fingerprints.setdefault(ref, digest) != digest:
            raise ValueError("Cambió el respaldo de suficiencia.")
        config["min_observations"] = _integer(support.get("min_observations"), "min_observations")
        config["support_status"] = "DOCUMENTED"
    return config


def _prepare(manifest, root, fingerprints):
    if set(manifest) != {"mix_original", "inst_estimates", "voc_estimates", "branch_sdv", "branch_sdi"}:
        raise ValueError("Claves de manifiesto incompatibles.")
    mix = io._inspect_input(root, io._object(manifest["mix_original"], "Mix"), fingerprints)
    cache, ids, hashes, roots, branches = {}, set(), {mix.descriptor["sha256"]}, set(), {}
    for name, role, key in ROLES:
        rows = manifest[key]
        indexed = io._index(rows)
        if len(indexed) < 3:
            raise ValueError(f"{name}: 1B ciego requiere K≥3; rama suspendida.")
        config = _config(manifest[f"branch_{name}"], list(indexed), role, root, fingerprints, cache)
        # Inv2 valida alcance, geometría, identidad, hashes, linaje y el vínculo al Mix.
        inputs = _admit(rows, role, mix, config, root, fingerprints, cache, ids, hashes, roots)
        for spec in indexed.values():
            alignment = io._object(spec.get("alignment"), "alignment")
            evidence = io._record(root, alignment.get("evidence_ref"), fingerprints, cache, "evidence_ref")
            # Cotejar también declaraciones explícitas exigidas por el perfil de Inv4.
            for field, neutral in (("declared_offset_samples", 0), ("declared_trim_samples", 0),
                                   ("known_residual_lag_samples", 0), ("declared_polarity_inverted", False)):
                values = [r[field] for r in (alignment, evidence) if field in r]
                if not values or any(type(v) is not type(neutral) or v != neutral for v in values):
                    raise ValueError(f"{name}/{spec['id']}: falta acreditación coherente de {field}.")
        branches[name] = (inputs, config)
    return mix, branches


def _certificate(h, b, weights, active, lagrange, floor):
    # Lagrangiano del objetivo dividido por dos: g + lambda - mu = 0.
    gradient = h @ weights - b
    multipliers = np.where(active, gradient + lagrange, 0.0)
    return {
        "sum_error": abs(math.fsum(weights) - 1.0),
        "floor_violation": max(0.0, float(floor - weights.min())),
        "upper_violation": max(0.0, float(weights.max() - 1.0)),
        "stationarity": float(np.max(np.abs(gradient + lagrange - multipliers))),
        "dual_violation": max(0.0, float(-multipliers.min())),
        "complementarity": float(np.max(np.abs(multipliers * (weights - floor)))),
    }


def _check_qp_matrix(matrix):
    """Guarda Float64: K*eps*kappa_2 < 1; no sustituye el certificado KKT."""
    if not np.isfinite(matrix).all():
        return None, "nonfinite"
    if not np.array_equal(matrix, matrix.T):
        return None, "not_symmetric"
    try:
        eigenvalues = np.linalg.eigvalsh(matrix)
    except np.linalg.LinAlgError:
        return None, "eigenvalue_failure"
    if not np.isfinite(eigenvalues).all():
        return None, "eigenvalues_nonfinite"
    lo, hi = float(eigenvalues[0]), float(eigenvalues[-1])
    if lo <= 0.0:
        return None, "not_positive_definite"
    limit = 1.0 / (len(matrix) * float(np.finfo(matrix.dtype).eps))
    # Evaluar el límite sin depender de un cociente potencialmente desbordado.
    outside_limit = lo <= hi / limit
    condition = hi / lo
    if not math.isfinite(condition):
        return None, "condition_nonfinite"
    if outside_limit:
        return condition, "numerically_ill_conditioned"
    try:
        np.linalg.cholesky(matrix)
    except np.linalg.LinAlgError:
        return condition, "cholesky_failed"
    return condition, None


def _simplex_qp(h, prior, config):
    """Conjunto activo primal para w'Rw + gamma ||w-pi||², w≥piso y sum(w)=1.

    Resolver el mínimo exacto de la cara por un sistema lineal (igualdad de suma).
    Si la cara propone cruzar el piso, avanzar hasta la primera restricción
    bloqueante; si el punto de la cara es factible, liberar una restricción
    con multiplicador negativo. Desempates por orden del manifiesto. Un
    candidato solo se utiliza con certificado KKT y factibilidad; presupuesto
    finito o pérdida de precisión no dan derecho a un recorte ni renormalización.
    """
    k = len(prior)
    floor = config["min_model_weight"]
    gamma = config["prior_shrinkage_gamma"]
    b = gamma * prior
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        w = np.full(k, 1.0 / k)
        active = np.zeros(k, dtype=bool)
        for step in range(1, config["max_iters"] + 1):
            if floor == 1.0 / k:
                active[:] = True
                lagrange = -float(np.min(h @ w - b))
            else:
                free = ~active
                remaining = 1.0 - floor * int(active.sum())
                h_free = h[np.ix_(free, free)]
                rhs = b[free] - h[np.ix_(free, active)].sum(axis=1) * floor
                u, v = np.linalg.solve(h_free, np.column_stack((rhs, np.ones(len(rhs))))).T
                den = math.fsum(v)
                if den <= 0.0 or not math.isfinite(den):
                    raise FloatingPointError("Denominador de la cara no admisible.")
                lagrange = (math.fsum(u) - remaining) / den
                trial = np.full(k, floor)
                trial[free] = u - lagrange * v
                blockers = np.flatnonzero(free & (trial < floor))
                if blockers.size:
                    if int(free.sum()) == 1:
                        return None, {"qp_status": "infeasible_face", "iterations": step}
                    ratios = (w[blockers] - floor) / (w[blockers] - trial[blockers])
                    offset = int(np.argmin(ratios))
                    blocker, distance = blockers[offset], ratios[offset]
                    if not 0.0 <= distance <= 1.0:
                        return None, {"qp_status": "infeasible_step", "iterations": step}
                    w = w + distance * (trial - w)
                    active[blocker] = True
                    w[active] = floor  # igualdad de la cara activa, no clipping final
                    if (not np.isfinite(w).all() or np.any(w < floor) or
                            abs(math.fsum(w) - 1.0) > config["sum_tol"]):
                        return None, {"qp_status": "infeasible_step", "iterations": step}
                    continue
                w = trial
                reduced = h @ w - b + lagrange
                releasable = np.flatnonzero(active & (reduced < -config["kkt_tol"]))
                if releasable.size:
                    active[releasable[int(np.argmin(reduced[releasable]))]] = False
                    continue
            if not (np.isfinite(w).all() and math.isfinite(lagrange)):
                raise FloatingPointError("Candidato QP no finito.")
            cert = _certificate(h, b, w, active, lagrange, floor)
            ok = (all(math.isfinite(v) for v in cert.values()) and
                  cert["sum_error"] <= config["sum_tol"] and
                  cert["floor_violation"] == cert["upper_violation"] == 0.0 and
                  all(cert[key] <= config["kkt_tol"]
                      for key in ("stationarity", "dual_violation", "complementarity")))
            details = {"qp_status": "certified" if ok else "uncertified", "iterations": step,
                       "kkt": {key: val if math.isfinite(val) else None for key, val in cert.items()},
                       "active_lower_bounds": np.flatnonzero(active).tolist()}
            return (w if ok else None), details
    return None, {"qp_status": "iteration_budget", "iterations": config["max_iters"]}


def _weights(x, votes, prior, config):
    """Una ventana y banda de un solo canal: votes tiene ejes K, bin, trama."""
    if (x.ndim != 2 or votes.shape != (len(prior), *x.shape) or
            x.size == 0 or votes.dtype.kind != "f" or x.dtype.kind != "c"):
        raise ValueError("Dimensiones o tipos incompatibles para la estadística 1B.")
    report = {"state": "statistics_not_evaluable", "geometric_points": x.size,
              "observations": 0, "ess_diff": None, "mean_disagreement": None,
              "cond_omega_reg": None, "cond_r_reg": None, "cond_h_qp": None,
              "qp_cond_limit_exclusive": 1.0 / (len(prior) * float(np.finfo(np.float64).eps)),
              "qp_status": "not_run", "weights": prior.tolist(),
              "weight_source": "prior"}

    def fallback(state, reason):
        report.update(state=state, fallback_reason=reason)
        return prior, report

    if not (np.isfinite(x).all() and np.isfinite(votes).all() and
            np.all((votes >= 0.0) & (votes <= 1.0))):
        # Si los propios votos no son válidos, ni siquiera el prior puede combinarlos.
        raise ValueError("Mix o máscaras no finitos o fuera de rango.")
    try:
        with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
            energy = float(np.mean(np.abs(x)**2))
            report["mix_energy"] = energy
            if energy <= config["mix_energy_floor"]:
                return fallback("inactive_window", "mix_energy_floor")
            report["observations"] = x.size
            minimum = config["min_observations"]
            if minimum is None:
                return fallback("statistics_not_evaluable", "support_criterion_missing")
            if x.size < minimum:
                return fallback("statistics_not_evaluable", "insufficient_observations")
            # Centrado equivalente, sin residuo de redondeo para votos idénticos.
            delta_votes = votes - votes[0]
            centered = delta_votes - delta_votes.mean(axis=0)
            d = centered.reshape(len(prior), -1)
            omega = (d @ d.T) / x.size
            v = np.diag(omega)
            # H4-M1: media de modelos por (f,t), normalización por celda y
            # solo después media de la región. No es el cociente por banda de §3.2.
            disagreement_ft = np.mean(centered**2, axis=0)
            normalized_ft = disagreement_ft / (disagreement_ft + config["tau_unc"])
            report["mean_disagreement"] = float(normalized_ft.mean())
            if not np.any(omega):
                report["ess_diff"] = 0.0
                return fallback("zero_discrepancy_consensus", "exact_zero_omega")
            if np.min(v) <= config["deg_variance_tol"]:
                return fallback("degenerate_marginal_variance", "unregularized_diagonal")

            def correlation(matrix):
                scale = np.sqrt(np.diag(matrix))
                return (matrix / scale[:, None]) / scale[None, :]

            r_diff = correlation(omega)
            # Para una matriz simétrica, sum(lambda²) = ||R_diff||²_F.
            trace = float(np.trace(r_diff))
            report["ess_diff"] = float(trace**2 / np.sum(r_diff**2))
            delta, floor = config["shrinkage_delta"], config["min_variance_floor"]
            reg = (1.0 - delta) * omega + (delta * max(float(v.mean()), floor) + floor) * np.eye(len(v))
            # max_cov_cond controla Omega_reg; el QP usa R_reg.
            eigenvalues = np.linalg.eigvalsh(reg)
            if not np.isfinite(eigenvalues).all() or eigenvalues[0] <= 0.0:
                return fallback("statistical_failure", "omega_reg_not_positive_definite")
            condition = float(eigenvalues[-1] / eigenvalues[0])
            if not math.isfinite(condition):
                return fallback("statistical_failure", "omega_reg_condition_nonfinite")
            report["cond_omega_reg"] = condition
            if condition > config["max_cov_cond"]:
                return fallback("statistical_failure", "max_cov_cond_exceeded")
    except (FloatingPointError, OverflowError, np.linalg.LinAlgError):
        return fallback("statistical_failure", "invalid_statistical_matrix")
    # La semántica de max_cov_cond no cambia. Estas guardas son de precisión
    # aritmética y operan sobre las matrices efectivas del QP.
    qp_matrix = "r_reg"
    try:
        with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
            r = correlation(reg)
            # Restituir simetría de la normalización diagonal en Float64.
            r = (r + r.T) / 2
            report["cond_r_reg"], reason = _check_qp_matrix(r)
            if reason:
                return fallback("statistical_failure", f"r_reg_{reason}")
            qp_matrix = "h_qp"
            h = r + config["prior_shrinkage_gamma"] * np.eye(len(prior))
            report["cond_h_qp"], reason = _check_qp_matrix(h)
            if reason:
                return fallback("statistical_failure", f"h_qp_{reason}")
    except (FloatingPointError, OverflowError):
        return fallback("statistical_failure", f"{qp_matrix}_arithmetic_invalid")
    try:
        w, details = _simplex_qp(h, prior, config)
    except (FloatingPointError, OverflowError, np.linalg.LinAlgError, ValueError):
        w, details = None, {"qp_status": "numerical_failure"}
    report.update(details)
    if w is None:
        return fallback("optimization_failure", report["qp_status"])
    report.update(state="estimated", weights=w.tolist(), weight_source="qp")
    return w, report


def _render_branch(directory, name, mix, inputs, config):
    n = mix.descriptor["num_samples"]
    half = io.FFT // 2
    total_frames = (n - 1 + half) // io.HOP + 1
    window = 0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(io.FFT) / io.FFT)
    priors = [np.array([config["prior_weights"][ch][item.descriptor["id"]] for item in inputs])
              for ch in CHANNELS]
    logs = {ch: [] for ch in CHANNELS}
    counts = {ch: Counter(stat_fallback_to_prior=0, iter_non_converged=0) for ch in CHANNELS}
    with ExitStack() as stack:
        files = [stack.enter_context(sf.SoundFile(str(item.path))) for item in (mix, *inputs)]
        reference = stack.enter_context(sf.SoundFile(str(mix.path)))
        file = stack.enter_context(sf.SoundFile(str(directory / f"{name.upper()}.wav"), "x",
                                                io.RATE, 2, "FLOAT", format="WAV"))
        writer = io._FloatWriter(file)
        identity_sink = io._IdentitySink(reference)
        identity = io._CoverageOLA(identity_sink, n, window)
        ola = OLA(writer, n, io.FFT, io.HOP, window)
        for first in range(0, total_frames, config["window_frames"]):
            last = min(total_frames, first + config["window_frames"])
            start, end = first * io.HOP - half, (last - 1) * io.HOP + half

            def spectrum(reader):
                return stft(io._read_span(reader, start, end, n), last - first, window, io.HOP)

            x = spectrum(files[0])
            identity.push(x)
            votes = np.stack([_mask(x, spectrum(reader), config) for reader in files[1:]])
            removal = np.empty(x.shape, dtype=np.float64)
            edges = config["band_edges"]
            for ci, ch in enumerate(CHANNELS):
                for lo, hi in zip(edges, edges[1:]):
                    area = slice(lo, hi)
                    local = votes[:, ci, area, :]
                    weights, diagnostic = _weights(x[ci, area], local, priors[ci], config)
                    removal[ci, area] = np.einsum("k,kft->ft", weights, local)
                    item = {"first_frame": first, "end_frame_exclusive": last,
                            "first_bin": lo, "end_bin_exclusive": hi, **diagnostic}
                    logs[ch].append(item)
                    counts[ch][item["state"]] += 1
                    if item["weight_source"] == "prior":
                        counts[ch]["stat_fallback_to_prior"] += 1
                    if item["qp_status"] == "iteration_budget":
                        counts[ch]["iter_non_converged"] += 1
            ola.push(x * (1.0 - removal))
        identity.flush()
        ola.flush()
        if reference.read(1).size:
            raise ValueError("El Mix excede el soporte del roundtrip.")
        limit = 1e-12 * np.maximum(1.0, identity_sink.max_mix)  # contrato del piloto de E/S
        if np.any(identity_sink.max_error > limit):
            raise ValueError(f"{name}: roundtrip STFT/OLA fuera de tolerancia.")
    diag = {}
    for ch, items in logs.items():
        valid_ess = [item["ess_diff"] for item in items
                     if item["ess_diff"] is not None and item["state"] != "zero_discrepancy_consensus"]
        diag[ch] = {"windows_and_bands": items, "decision_count": len(items), "counts": dict(counts[ch]),
                    "ess_diff_mean_evaluable_nonzero": float(np.mean(valid_ess)) if valid_ess else None,
                    "ess_diff_min_evaluable_nonzero": min(valid_ess, default=None)}
    roundtrip = {
        "max_error_lr": identity_sink.max_error.tolist(),
        "rms_error_lr": np.sqrt(identity_sink.sum_error_sq / n).tolist(),
        "tolerance_lr": limit.tolist(), "min_ola_denominator_lr": [identity.min_weight] * 2,
        "sample_count": identity.written,
    }
    return writer.hash.hexdigest(), roundtrip, diag


def render_consensus(manifest_path, out_dir):
    """Escribe SDV/SDI/report en un destino nuevo, solo después de ambas ramas."""
    path = Path(manifest_path).resolve(strict=True)
    output = Path(out_dir).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Se requiere un destino nuevo: {output}")
    manifest, manifest_sha = io.load_manifest(path)
    fingerprints = {path: manifest_sha}
    mix, branches = _prepare(manifest, path.parent, fingerprints)
    io._assert_unchanged(fingerprints)
    with tempfile.TemporaryDirectory(prefix=".consenso_inv4-", dir=output.parent) as temp:
        directory = Path(temp)
        expected, validation, summaries = {}, {}, {}
        for name, (inputs, config) in branches.items():
            expected[name], rt, diag = _render_branch(directory, name, mix, inputs, config)
            validation[name] = {"roundtrip": rt}
            summaries[f"branch_{name}"] = {
                "config": config, "vote_order": [item.descriptor["id"] for item in inputs],
                "admitted": [item.descriptor for item in inputs], "diagnostics_lr": diag,
            }
        outputs, metrics = io.verify_export(directory, mix, expected)
        configs = {name: config for name, (_, config) in branches.items()}
        report = {
            "version": VERSION, "investigation": 4, "solver": "primal_active_set_floor_simplex",
            "grid": GRID, "mix_original": mix.descriptor, "manifest_sha256": manifest_sha,
            "config_sha256": hashlib.sha256(io._json_bytes(configs)).hexdigest(),
            "code_sha256": {name: io.digest(Path(__file__).with_name(name)) for name in
                            ("consenso_inv4.py", "consenso_inv2.py", "consenso_inv1.py",
                             "motor_base.py", "motor_dual.py")},
            "input_and_evidence_sha256": {str(p): sha for p, sha in fingerprints.items()},
            "alignment_limitation": io.ALIGNMENT_LIMITATION,
            "dependencies": {"python": sys.version.split()[0], "numpy": np.__version__,
                             "soundfile": sf.__version__, "libsndfile": sf.__libsndfile_version__},
            "interpretation": "Discrepancia centrada y residual; no son medidas de error acústico.",
            "mean_disagreement_definition": "H4-M1: mean_ft(D_ft/(D_ft+tau_unc)); D_ft=mean_k(d_kft^2)",
            "conditioning_policy": {
                "omega_reg": "max_cov_cond",
                "r_reg_and_h_qp": "symmetric SPD; kappa_2 < 1/(K*eps_Float64)",
                "h_qp": "R_reg + prior_shrinkage_gamma*I",
            },
            "branches": summaries, "outputs": outputs, "metrics": metrics,
            "validation": {"per_branch": validation},
            "processing_status": "EXECUTED", "status": "OUTPUTS_WRITTEN",
            "experimental_validation": "NOT_EXECUTED", "auditory_evaluation": "NOT_EXECUTED",
            "C7": "NOT_EXECUTED",
        }
        io.write_report(directory / "report.json", report)
        io._assert_unchanged(fingerprints)
        output.mkdir(exist_ok=False)
        created = []
        try:
            for name in ("SDV.wav", "SDI.wav", "report.json"):
                target = output / name
                with (directory / name).open("rb") as src, target.open("xb") as dst:
                    created.append(target)
                    shutil.copyfileobj(src, dst, io.BLOCK)
        except BaseException:
            for target in created:
                target.unlink()
            output.rmdir()
            raise
    return report
