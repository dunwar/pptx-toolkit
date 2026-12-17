#!/usr/bin/env node
'use strict';

/**
 * pptx-toolkit (npm wrapper)
 *
 * The real tool is the Python package of the same name. This wrapper
 * forwards every argument, stdio stream and the exit code to it,
 * trying in order:
 *
 *   1. a `pptx-toolkit` executable already on PATH,
 *   2. `python3 -m pptx_toolkit` (if the package is importable),
 *   3. `pip install --user pptx-toolkit==0.2.1`, then retry 1 and 2.
 *
 * If pip refuses (PEP 668 "externally managed" Pythons, as shipped by
 * Debian/Ubuntu and Homebrew), step 3 falls back to a private venv
 * under ~/.cache/pptx-toolkit/venv and runs the tool from there.
 *
 * Requires Python 3.10 or newer on PATH (as `python3`, or `python`
 * on Windows).
 */

const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const PACKAGE_SPEC = 'pptx-toolkit==0.2.1';
const args = process.argv.slice(2);
const isWindows = process.platform === 'win32';

/** Run a command with inherited stdio; exit with its code/signal. */
function runAndExit(command, commandArgs) {
  const result = spawnSync(command, commandArgs, { stdio: 'inherit' });
  if (result.error) {
    console.error(`pptx-toolkit: failed to run ${command}: ${result.error.message}`);
    process.exit(1);
  }
  if (result.signal) {
    process.kill(process.pid, result.signal);
    process.exit(1);
  }
  process.exit(result.status === null ? 1 : result.status);
}

/**
 * Find an executable on PATH, ignoring this wrapper itself (when the
 * package is installed globally, `pptx-toolkit` on PATH *is* this file,
 * and spawning it would recurse forever).
 */
function findOnPath(name) {
  const extensions = isWindows
    ? (process.env.PATHEXT || '.EXE;.CMD;.BAT').split(';')
    : [''];
  let self = null;
  try {
    self = fs.realpathSync(__filename);
  } catch {
    /* ignore */
  }
  for (const dir of (process.env.PATH || '').split(path.delimiter)) {
    if (!dir) continue;
    for (const ext of extensions) {
      const candidate = path.join(dir, name + ext.toLowerCase());
      try {
        fs.accessSync(candidate, fs.constants.X_OK);
      } catch {
        continue;
      }
      try {
        if (self && fs.realpathSync(candidate) === self) continue;
      } catch {
        /* a dangling symlink etc. — treat as not usable */
        continue;
      }
      return candidate;
    }
  }
  return null;
}

/** First usable Python interpreter name, or null. */
function findPython() {
  for (const name of ['python3', 'python']) {
    const probe = spawnSync(name, ['--version'], { stdio: 'ignore' });
    if (!probe.error && probe.status === 0) return name;
  }
  return null;
}

/** True when the pptx_toolkit package is importable by this Python. */
function moduleInstalled(python) {
  const probe = spawnSync(python, ['-c', 'import pptx_toolkit'], {
    stdio: 'ignore',
  });
  return !probe.error && probe.status === 0;
}

/** Private venv used when pip will not install into the system Python. */
function managedVenvDir() {
  return path.join(os.homedir(), '.cache', 'pptx-toolkit', 'venv');
}

function managedVenvBin(name) {
  return path.join(
    managedVenvDir(),
    isWindows ? 'Scripts' : 'bin',
    isWindows ? `${name}.exe` : name
  );
}

/** Try steps 1 and 2 (plus the managed venv). Exits if one runs. */
function tryRun(python) {
  const onPath = findOnPath('pptx-toolkit');
  if (onPath) runAndExit(onPath, args);
  if (python && moduleInstalled(python)) {
    runAndExit(python, ['-m', 'pptx_toolkit', ...args]);
  }
  const managed = managedVenvBin('pptx-toolkit');
  try {
    fs.accessSync(managed, fs.constants.X_OK);
    runAndExit(managed, args);
  } catch {
    /* not installed there (yet) */
  }
  return false;
}

/** Create the managed venv and install the package into it. */
function installIntoManagedVenv(python) {
  const dir = managedVenvDir();
  fs.mkdirSync(path.dirname(dir), { recursive: true });
  const venv = spawnSync(python, ['-m', 'venv', dir], { stdio: 'inherit' });
  if (venv.error || venv.status !== 0) return false;
  const pip = spawnSync(
    managedVenvBin('python'),
    ['-m', 'pip', 'install', PACKAGE_SPEC],
    { stdio: 'inherit' }
  );
  return !pip.error && pip.status === 0;
}

function main() {
  const python = findPython();

  // 1) PATH executable, 2) python3 -m pptx_toolkit.
  tryRun(python);

  // 3) Not installed yet: install the pinned Python package, then retry.
  if (!python) {
    console.error(
      'pptx-toolkit: Python 3.10 or newer is required but no `python3` ' +
        'was found on PATH. Install Python, then run:\n' +
        `  pip install ${PACKAGE_SPEC}`
    );
    process.exit(1);
  }

  console.error(
    `pptx-toolkit: installing the Python package (${PACKAGE_SPEC}) ...`
  );
  let install = spawnSync(
    python,
    ['-m', 'pip', 'install', '--user', PACKAGE_SPEC],
    { stdio: 'inherit' }
  );
  if (install.error || install.status !== 0) {
    // `--user` is rejected inside virtualenvs; retry without it.
    install = spawnSync(python, ['-m', 'pip', 'install', PACKAGE_SPEC], {
      stdio: 'inherit',
    });
  }
  if (install.error || install.status !== 0) {
    // PEP 668 externally-managed Python: use a private venv instead.
    console.error(
      'pptx-toolkit: pip would not install into this Python; ' +
        `falling back to a private venv at ${managedVenvDir()} ...`
    );
    if (!installIntoManagedVenv(python)) {
      console.error(
        'pptx-toolkit: automatic install failed. Install it manually ' +
          'with one of:\n' +
          `  ${python} -m pip install --user ${PACKAGE_SPEC}\n` +
          `  pipx install ${PACKAGE_SPEC}`
      );
      process.exit(1);
    }
  }

  tryRun(python);

  console.error(
    'pptx-toolkit: installed, but still not runnable. Check that your ' +
      'Python user-scripts directory is on PATH, or run it directly:\n' +
      `  ${python} -m pptx_toolkit ${args.join(' ')}`
  );
  process.exit(1);
}

main();
