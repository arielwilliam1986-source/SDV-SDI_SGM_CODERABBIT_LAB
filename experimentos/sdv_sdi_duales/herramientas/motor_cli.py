#!/usr/bin/env python3
# Interfaz para los motores experimentales, generada por CodeRabbit.
import argparse
import json
import sys
from motor_dual import run


def main(engine):
    parser = argparse.ArgumentParser(description='Motor dual experimental; use un directorio de salida nuevo.')
    parser.add_argument('--manifiesto', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--peso-principal', type=float, default=.75)
    args = parser.parse_args()
    try:
        result = run(engine, args.manifiesto, args.out, principal_weight=args.peso_principal)
        print(json.dumps(result['metrics'], ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print('ERROR:', exc, file=sys.stderr)
        return 1
