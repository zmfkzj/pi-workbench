"""Run Workbench research regressions; only explicit isolated runs invoke uv."""

import argparse
import ast
import os
from pathlib import Path
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / 'tests'


def environments():
    config = tomllib.loads((TESTS / 'research-environments.toml').read_text(encoding='utf-8'))
    # Collect names without importing test modules or any optional packages.
    cases = set()
    for path in TESTS.glob('research_*.py'):
        for node in ast.parse(path.read_bytes(), filename=str(path)).body:
            if isinstance(node, ast.ClassDef) and any(
                isinstance(fn, ast.FunctionDef) and fn.name.startswith('test_') for fn in node.body
            ):
                cases.add(f'{path.stem}.{node.name}')
    for skill, spec in config['skills'].items():
        if not (ROOT / 'vendor/research-agent-skills/skills' / skill / 'SKILL.md').is_file():
            raise ValueError(f'not a bundled skill: {skill}')
        if not spec['tests']:
            raise ValueError(f'empty test selection: {skill}')
        for name in spec['tests']:
            if name not in cases:
                raise ValueError(f'unknown or repeated test case: {name}')
            cases.remove(name)
    if cases:
        raise ValueError(f'missing test environments for {sorted(cases)}')
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('skills', nargs='*', help='run these skill IDs only (default: all registered)')
    parser.add_argument('--list', action='store_true', help='show test dependencies without running uv')
    parser.add_argument('--offline', action='store_true', help='use cached interpreters and packages only')
    parser.add_argument('--stdlib', action='store_true', help='run only dependency-free suites with this Python, no uv')
    args = parser.parse_args()
    config = environments()
    skills = config['skills']
    selected = args.skills or list(skills)
    for name in selected:
        if name not in skills:
            parser.error(f'no registered tests for {name}; use --list')
        if args.stdlib and args.skills and skills[name].get('packages'):
            parser.error(f'{name} requires third-party packages')

    failed = []
    for name in selected:
        spec = skills[name]
        packages = spec.get('packages', [])
        if args.stdlib and packages:
            continue
        python = spec.get('python', config['python'])
        print(f'{name}: Python {sys.version.split()[0] if args.stdlib else python}, '
              f'{", ".join(packages) or "stdlib"}', flush=True)
        if args.list:
            continue
        command = [sys.executable]
        if not args.stdlib:
            command = ['uv', 'run', '--no-config', '--no-project', '--isolated', '--python', python]
            if args.offline:
                command.append('--offline')
            for package in packages:
                command.extend(['--with', package])
            command.append('python')
        command.extend(['-E', '-s', '-B', '-m', 'unittest', *spec['tests']])
        env = dict(os.environ, MPLBACKEND='Agg', PYTHONNOUSERSITE='1')
        env.pop('PYTHONPATH', None)
        env.pop('PYTHONHOME', None)
        try:
            result = subprocess.run(command, cwd=TESTS, env=env, timeout=180)
        except FileNotFoundError as exc:
            parser.error(str(exc))
        except subprocess.TimeoutExpired:
            print(f'{name}: timed out', file=sys.stderr)
            failed.append(name)
            continue
        if result.returncode:
            failed.append(name)
    if failed:
        print('Failed research suites: ' + ', '.join(failed), file=sys.stderr)
    return int(bool(failed))


if __name__ == '__main__':
    sys.exit(main())
