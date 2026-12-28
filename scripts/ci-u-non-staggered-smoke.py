#!/usr/bin/env python3
"""Tiny 2D OpenMP smoke test: fail if u_non_staggered is missing or all zeros."""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import h5py
import numpy as np


def write_attr(obj, name, value):
    obj.attrs[name] = np.bytes_(value)


def write_dataset(group, name, data, data_type):
    dset = group.create_dataset(name, data=data)
    write_attr(dset, "data_type", data_type)
    write_attr(dset, "domain_type", "real")


def write_input(path, nx=32, ny=32, nt=24):
    dx = 1.0e-4
    dt = 1.8e-8
    p0 = np.zeros((1, ny, nx), dtype=np.float32)
    p0[0, ny // 2, nx // 2] = 1.0e5
    # MATLAB column-major 1-based linear index of the centre sample.
    sensor = np.array([[[nx // 2 + 1 + (ny // 2) * nx]]], dtype=np.uint64)

    with h5py.File(path, "w") as f:
        write_attr(f, "created_by", "ci-u-non-staggered-smoke")
        write_attr(f, "creation_date", "2026-12-28")
        write_attr(f, "file_description", "tiny 2D u_non_staggered smoke test")
        write_attr(f, "file_type", "input")
        write_attr(f, "major_version", "1")
        write_attr(f, "minor_version", "2")

        longs = {
            "ux_source_flag": 0,
            "uy_source_flag": 0,
            "p_source_flag": 0,
            "p0_source_flag": 1,
            "transducer_source_flag": 0,
            "nonuniform_grid_flag": 0,
            "nonlinear_flag": 0,
            "absorbing_flag": 0,
            "axisymmetric_flag": 0,
            "Nx": nx,
            "Ny": ny,
            "Nz": 1,
            "Nt": nt,
            "pml_x_size": 4,
            "pml_y_size": 4,
            "sensor_mask_type": 0,
        }
        floats = {
            "dt": dt,
            "dx": dx,
            "dy": dx,
            "c0": 1500.0,
            "c_ref": 1500.0,
            "rho0": 1000.0,
            "rho0_sgx": 1000.0,
            "rho0_sgy": 1000.0,
            "pml_x_alpha": 2.0,
            "pml_y_alpha": 2.0,
        }
        for name, value in longs.items():
            write_dataset(f, name, np.array([[[value]]], dtype=np.uint64), "long")
        for name, value in floats.items():
            write_dataset(f, name, np.array([[[value]]], dtype=np.float32), "float")
        write_dataset(f, "sensor_mask_index", sensor, "long")
        write_dataset(f, "p0_source_input", p0, "float")


def max_abs_velocity(path):
    with h5py.File(path, "r") as f:
        if "ux_non_staggered" not in f:
            raise SystemExit("ux_non_staggered missing from output")
        ux = np.array(f["ux_non_staggered"])
        uy = np.array(f["uy_non_staggered"]) if "uy_non_staggered" in f else np.zeros(1)
    return float(max(np.max(np.abs(ux)), np.max(np.abs(uy))))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", required=True)
    args = parser.parse_args()
    binary = Path(args.binary).resolve()
    if not binary.exists():
        raise SystemExit(f"binary not found: {binary}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        inp = tmp / "input.h5"
        out = tmp / "output.h5"
        write_input(inp)
        cmd = [
            str(binary),
            "-i", str(inp),
            "-o", str(out),
            "-t", "2",
            "--u_non_staggered_raw",
        ]
        print("running:", " ".join(cmd), flush=True)
        subprocess.run(cmd, check=True)
        peak = max_abs_velocity(out)
        print(f"max |u_non_staggered| = {peak}")
        if peak == 0.0:
            raise SystemExit("u_non_staggered is all zeros")


if __name__ == "__main__":
    sys.exit(main())
