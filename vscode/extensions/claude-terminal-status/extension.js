const vscode = require('vscode');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFile } = require('child_process');

// Claude Code keeps a file per running session here, and keeps its `status` field current:
// `busy` while it works, `waiting` while a prompt or dialog needs an answer, and `idle`
// otherwise. That covers interrupts and failed tools, which no hook reports. The format is
// internal to Claude Code, though, so a release could change it.
const SESSIONS_DIR = path.join(os.homedir(), '.claude', 'sessions');

const POLL_INTERVAL_MS = 1000;
const PROCESS_ID_TIMEOUT_MS = 2000;

const SESSION_ID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

const STATUS_COLORS = {
  busy: 'charts.orange',
  waiting: 'charts.red',
  idle: 'charts.green',
};

// Far left of the status bar, so the dots don't push the other items around as sessions come
// and go.
const BASE_PRIORITY = 10000;

// VS Code keeps the first priority it sees for an item's ID until the window reloads, even after
// the item is disposed. So every ID needs a fixed priority. The dots get fractions between the
// two arrows, so any number of them fits without leaving room for another extension's items.
const LEFT_BUTTON_PRIORITY = BASE_PRIORITY;
const RIGHT_BUTTON_PRIORITY = BASE_PRIORITY - 1;

function dotPriority(index) {
  return BASE_PRIORITY - (index + 1) / (index + 2);
}

// The order is a list of session IDs, saved per workspace so it survives a reload. Sessions
// that haven't been seen in a while are forgotten, so the list doesn't grow forever.
const ORDER_KEY = 'claudeTerminalStatus.order';
const DAY_MS = 24 * 60 * 60 * 1000;
const FORGET_AFTER_MS = 30 * DAY_MS;

let dots = [];
let items = [];
let order = { sessionIds: [], lastSeen: {} };
let workspaceState;
let refreshing = false;
let refreshAgain = false;
let disposed = false;

// `/clear` starts a new session in the same terminal, and its dot should keep its place.
const sessionIdByTerminal = new WeakMap();

function listProcesses() {
  return new Promise((resolve) => {
    execFile('ps', ['-axo', 'pid=,ppid=,comm='], (error, stdout) => {
      const processes = new Map();
      if (error) {
        resolve(processes);
        return;
      }
      for (const line of stdout.split('\n')) {
        const match = line.trim().match(/^(\d+)\s+(\d+)\s+(.+)$/);
        if (match) {
          processes.set(Number(match[1]), { ppid: Number(match[2]), command: match[3] });
        }
      }
      resolve(processes);
    });
  });
}

// A terminal that's still starting, or reconnecting after a reload, can take a while to report
// its process, and one that never does mustn't stall every refresh after it.
function processIdOf(terminal) {
  let timer;
  const timeout = new Promise((resolve) => {
    timer = setTimeout(() => resolve(undefined), PROCESS_ID_TIMEOUT_MS);
  });
  return Promise.race([terminal.processId, timeout]).finally(() => clearTimeout(timer));
}

function isClaudeProcess(pid, processes) {
  const processInfo = processes.get(pid);
  return Boolean(processInfo) && path.basename(processInfo.command) === 'claude';
}

// Files from sessions that crashed are left behind and never cleaned up, so only files named
// after a live `claude` process are read.
function readLiveSessions(processes) {
  let files = [];
  try {
    files = fs.readdirSync(SESSIONS_DIR).filter((file) => /^\d+\.json$/.test(file));
  } catch (error) {
    return [];
  }

  const sessions = [];
  for (const file of files) {
    if (!isClaudeProcess(Number(file.slice(0, -'.json'.length)), processes)) {
      continue;
    }
    try {
      const session = JSON.parse(fs.readFileSync(path.join(SESSIONS_DIR, file), 'utf8'));
      const isValid = Number.isInteger(session.pid)
        && SESSION_ID_PATTERN.test(session.sessionId)
        && session.kind === 'interactive';

      if (isValid && isClaudeProcess(session.pid, processes)) {
        sessions.push(session);
      }
    } catch (error) {
      // Half-written or unreadable; the next poll will pick it up.
    }
  }
  return sessions;
}

// `claude` is normally a direct child of the terminal's shell, but this allows for a wrapper,
// or for `exec claude` replacing the shell outright.
function findShellPid(pid, processes, shellPids) {
  if (shellPids.has(pid)) {
    return pid;
  }
  let current = processes.get(pid);
  for (let depth = 0; current && depth < 5; depth++) {
    if (shellPids.has(current.ppid)) {
      return current.ppid;
    }
    current = processes.get(current.ppid);
  }
  return null;
}

async function buildDots() {
  const terminals = vscode.window.terminals;
  if (!terminals.length) {
    return [];
  }
  const shellPids = await Promise.all(terminals.map(processIdOf));
  const processes = await listProcesses();
  const shellPidSet = new Set(shellPids.filter(Boolean));

  const sessionsByShell = new Map();
  for (const session of readLiveSessions(processes)) {
    const shellPid = findShellPid(session.pid, processes, shellPidSet);
    // A shell can hold more than one session, like one suspended with Ctrl-Z, and the newest
    // is the one in the foreground.
    const existing = sessionsByShell.get(shellPid);
    if (shellPid && (!existing || session.startedAt > existing.startedAt)) {
      sessionsByShell.set(shellPid, session);
    }
  }

  const result = [];
  terminals.forEach((terminal, index) => {
    const session = shellPids[index] && sessionsByShell.get(shellPids[index]);
    if (session) {
      result.push({
        terminal,
        sessionId: session.sessionId,
        name: session.name || terminal.name,
        status: Object.hasOwn(STATUS_COLORS, session.status) ? session.status : 'unknown',
        waitingFor: session.waitingFor,
        active: terminal === vscode.window.activeTerminal,
      });
    }
  });
  return result;
}

function describe(dot) {
  if (dot.status === 'waiting') {
    return `${dot.name} (waiting: ${dot.waitingFor || 'input'})`;
  }
  return dot.status === 'unknown' ? dot.name : `${dot.name} (${dot.status})`;
}

function saveOrder(sessionIds, lastSeen) {
  order = { sessionIds, lastSeen };
  workspaceState.update(ORDER_KEY, order);
}

function loadOrder() {
  const saved = workspaceState.get(ORDER_KEY);
  const isValid = saved
    && Array.isArray(saved.sessionIds)
    && saved.sessionIds.every((sessionId) => typeof sessionId === 'string')
    && saved.lastSeen
    && typeof saved.lastSeen === 'object';

  order = isValid ? saved : { sessionIds: [], lastSeen: {} };
}

// Adds new sessions to the end of the order, and forgets old ones. Returns whether the order
// changed. `lastSeen` is only refreshed once a day, so this doesn't write to storage every poll.
function reconcileOrder(nextDots) {
  const sessionIds = [...order.sessionIds];
  const lastSeen = { ...order.lastSeen };
  const now = Date.now();
  let changed = false;
  const liveIds = new Set(nextDots.map((dot) => dot.sessionId));

  for (const dot of nextDots) {
    // The previous session may have been resumed in another terminal, and then it keeps its slot.
    const previousId = sessionIdByTerminal.get(dot.terminal);
    const isReplaced = previousId
      && !liveIds.has(previousId)
      && !sessionIds.includes(dot.sessionId);

    if (isReplaced) {
      const index = sessionIds.indexOf(previousId);
      if (index !== -1) {
        sessionIds[index] = dot.sessionId;
        delete lastSeen[previousId];
        changed = true;
      }
    }
    sessionIdByTerminal.set(dot.terminal, dot.sessionId);

    if (!sessionIds.includes(dot.sessionId)) {
      sessionIds.push(dot.sessionId);
      changed = true;
    }
    if (now - (lastSeen[dot.sessionId] || 0) > DAY_MS) {
      lastSeen[dot.sessionId] = now;
      changed = true;
    }
  }

  const kept = sessionIds.filter((sessionId) => (
    now - (lastSeen[sessionId] || 0) < FORGET_AFTER_MS
  ));
  if (kept.length !== sessionIds.length) {
    for (const sessionId of sessionIds) {
      if (!kept.includes(sessionId)) {
        delete lastSeen[sessionId];
      }
    }
    changed = true;
  }

  if (changed) {
    saveOrder(kept, lastSeen);
  }
  return changed;
}

// The saved order, narrowed to the sessions that are running now.
function arrange() {
  const live = new Set(dots.map((dot) => dot.sessionId));
  return order.sessionIds.filter((sessionId) => live.has(sessionId));
}

// The live active terminal, rather than the `active` flag from the last poll, because a click
// right after switching terminals can land before that poll finishes.
function moveActive(direction) {
  const active = dots.find((dot) => dot.terminal === vscode.window.activeTerminal);
  if (!active) {
    return;
  }
  const arranged = arrange();
  const from = arranged.indexOf(active.sessionId);
  const to = from + direction;
  if (from === -1 || to < 0 || to >= arranged.length) {
    return;
  }

  // Swap the two, then write the running sessions back into the slots they came from, so the
  // sessions that aren't running keep their places.
  const slots = arranged.map((sessionId) => order.sessionIds.indexOf(sessionId));
  [arranged[from], arranged[to]] = [arranged[to], arranged[from]];
  const sessionIds = [...order.sessionIds];
  slots.forEach((slot, index) => {
    sessionIds[slot] = arranged[index];
  });

  saveOrder(sessionIds, order.lastSeen);
  render();
}

function createItem(id, name, priority) {
  const item = vscode.window.createStatusBarItem(id, vscode.StatusBarAlignment.Left, priority);
  item.name = name;
  return item;
}

function createDotItem(dot, index, priority) {
  const item = createItem(`claudeTerminalStatus.${index}`, 'Claude Session', priority);

  // The active terminal gets a ringed dot, whatever its state.
  if (dot.active) {
    item.text = '$(record)';
  } else {
    item.text = dot.status === 'unknown' ? '$(circle-outline)' : '$(circle-filled)';
  }
  if (Object.hasOwn(STATUS_COLORS, dot.status)) {
    item.color = new vscode.ThemeColor(STATUS_COLORS[dot.status]);
  }
  item.tooltip = describe(dot);
  item.command = {
    command: 'claudeTerminalStatus.show',
    title: 'Show Terminal',
    arguments: [dot.terminal],
  };
  return item;
}

function createButton(id, text, tooltip, priority) {
  const item = createItem(`claudeTerminalStatus.${id}`, 'Claude Session Order', priority);
  item.text = text;
  item.tooltip = tooltip;
  item.command = `claudeTerminalStatus.${id}`;
  return item;
}

// Status bar items can't be reordered after they're created, so they're rebuilt whenever
// anything changes, which is rare enough that the churn doesn't matter.
function render() {
  items.forEach((item) => item.dispose());
  items = [];

  const dotsBySessionId = new Map();
  for (const dot of dots) {
    dotsBySessionId.set(dot.sessionId, [...(dotsBySessionId.get(dot.sessionId) || []), dot]);
  }

  // The buttons stay put even when the active terminal has no dot, so the dots don't shift
  // sideways as the focus changes. The space inside each label separates it from the dots,
  // which is narrower than a separate spacer item with its own margins and padding.
  const showButtons = dots.length > 0;
  if (showButtons) {
    items.push(createButton(
      'moveLeft',
      '$(arrow-left) ',
      'Move this session left',
      LEFT_BUTTON_PRIORITY
    ));
  }

  let dotIndex = 0;
  for (const sessionId of arrange()) {
    for (const dot of dotsBySessionId.get(sessionId) || []) {
      items.push(createDotItem(dot, dotIndex, dotPriority(dotIndex)));
      dotIndex++;
    }
  }

  if (showButtons) {
    items.push(createButton(
      'moveRight',
      ' $(arrow-right)',
      'Move this session right',
      RIGHT_BUTTON_PRIORITY
    ));
  }

  items.forEach((item) => item.show());
}

// A refresh requested while one is running is run once afterward, so the last change is never
// dropped.
async function refresh() {
  if (refreshing) {
    refreshAgain = true;
    return;
  }
  refreshing = true;
  try {
    do {
      refreshAgain = false;
      const next = await buildDots();
      const orderChanged = reconcileOrder(next);
      const changed = orderChanged || next.length !== dots.length || next.some((dot, index) => (
        dot.terminal !== dots[index].terminal
        || dot.sessionId !== dots[index].sessionId
        || dot.name !== dots[index].name
        || dot.status !== dots[index].status
        || dot.waitingFor !== dots[index].waitingFor
        || dot.active !== dots[index].active
      ));
      dots = next;
      if (changed && !disposed) {
        render();
      }
    } while (refreshAgain);
  } catch (error) {
    console.error('claude-terminal-status: refresh failed', error);
  } finally {
    refreshing = false;
  }
}

function activate(context) {
  workspaceState = context.workspaceState;
  loadOrder();
  const timer = setInterval(refresh, POLL_INTERVAL_MS);

  context.subscriptions.push(
    { dispose: () => clearInterval(timer) },
    {
      dispose: () => {
        disposed = true;
        items.forEach((item) => item.dispose());
      },
    },
    vscode.commands.registerCommand('claudeTerminalStatus.show', (terminal) => {
      // A dot can outlive its terminal by up to a poll.
      if (vscode.window.terminals.includes(terminal)) {
        terminal.show();
      }
    }),
    vscode.commands.registerCommand('claudeTerminalStatus.moveLeft', () => moveActive(-1)),
    vscode.commands.registerCommand('claudeTerminalStatus.moveRight', () => moveActive(1)),
    vscode.window.onDidOpenTerminal(() => refresh()),
    vscode.window.onDidCloseTerminal(() => refresh()),
    vscode.window.onDidChangeActiveTerminal(() => refresh())
  );

  refresh();
}

function deactivate() {}

module.exports = { activate, deactivate };
