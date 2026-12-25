"""Validate an engine upgrade against the protocol actually installed before it."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


def protocol_version(root):
    text = (root / 'proto/common.proto').read_text(encoding='utf-8')
    match = re.search(r'option\s*\(current_version_number\)\s*=\s*(\d+)', text)
    if not match:
        raise ValueError('Missing protocol version')
    return int(match[1])


def deployment_version(root):
    text = (root / '.deployedprotoversion').read_text(encoding='utf-8')
    match = re.fullmatch(r'\s*saved_version_number:\s*(\d+)\s*', text)
    if not match:
        raise ValueError('Invalid prior deployment version')
    return int(match[1])


def schema_digest(root):
    digest = hashlib.sha256()
    for path in sorted((root / 'proto').glob('*.proto')):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prepare(prior, candidate, baseline_ref, output):
    prior, candidate, output = prior.resolve(), candidate.resolve(), output.resolve()
    if prior == candidate:
        raise ValueError('The upgrade must compare different source snapshots')
    if output.is_relative_to(prior) or output.is_relative_to(candidate):
        raise ValueError('Validation output must be outside both source snapshots')
    if not re.fullmatch(r'[0-9a-f]{40}', baseline_ref):
        raise ValueError('An immutable prior source commit is required')
    old, new = protocol_version(prior), protocol_version(candidate)
    if deployment_version(prior) != old:
        raise ValueError('Prior deployed version does not match its schema')
    if new < old:
        raise ValueError('Protocol downgrade refused')
    if schema_digest(prior) == schema_digest(candidate) and new != old:
        raise ValueError('Protocol version changed without a schema change')
    output.mkdir(parents=True, exist_ok=True)
    isolated = output / 'candidate'
    shutil.copytree(candidate, isolated, ignore=shutil.ignore_patterns(
        'node_modules', '.git', '*.results.tmp'))
    dependencies = candidate / 'node_modules'
    if dependencies.is_dir():
        if os.name == 'nt':
            subprocess.run(['cmd', '/c', 'mklink', '/J', str(isolated / 'node_modules'),
                            str(dependencies)], check=True, capture_output=True)
        else:
            (isolated / 'node_modules').symlink_to(dependencies, target_is_directory=True)
    # The official test reads the version deployed before the upgrade under test.
    (isolated / '.deployedprotoversion').write_bytes((prior / '.deployedprotoversion').read_bytes())
    return dict(priorVersion=old, candidateVersion=new, baselineRef=baseline_ref,
                priorSchemaSha256=schema_digest(prior), candidateSchemaSha256=schema_digest(candidate),
                isolatedRoot=str(isolated), upstreamTestModified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prior-root', type=Path, required=True)
    parser.add_argument('--candidate-root', type=Path, required=True)
    parser.add_argument('--baseline-ref', required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--go', default='go')
    args = parser.parse_args()
    report = prepare(args.prior_root, args.candidate_root, args.baseline_ref, args.output_dir)
    env = {key: value for key, value in os.environ.items()
           if not key.startswith('GIT_CONFIG_')}
    env['PROTO_BASELINE_REF'] = args.baseline_ref
    env['PATH'] = str(args.candidate_root.resolve() / 'node_modules/.bin') + os.pathsep + env['PATH']
    command = [args.go, 'test', '-tags=with_db',
               './sim/core', '-run', '^TestProtoVersioning$', '-count=1', '-v']
    with (args.output_dir / 'protocol-test.log').open('w', encoding='utf-8') as log:
        result = subprocess.run(command, cwd=report['isolatedRoot'], env=env,
                                stdout=log, stderr=subprocess.STDOUT)
    report.update(command=command, passed=result.returncode == 0)
    (args.output_dir / 'protocol-validation.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
