// Types a password into the real collector and checks that only timing comes out.
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const source = fs.readFileSync(path.join(__dirname, '../collector/collector.js'), 'utf8');
const NeuroCollector = new Function(`${source}; return NeuroCollector;`)();

const sent = [];
globalThis.WebSocket = { OPEN: 1 };
const collector = new NeuroCollector('ws://test');
collector._ws = { readyState: 1, send: (data) => sent.push(data) };

for (const letter of 'hunter') {
  const event = { key: letter, code: `Key${letter.toUpperCase()}`, repeat: false };
  collector._onKeyDown(event);
  collector._onKeyUp(event);
}
collector._flushBatch();

const { events } = JSON.parse(sent[0]);
assert.strictEqual(events.length, 6);
for (const event of events) {
  assert.deepStrictEqual(Object.keys(event).sort(), ['flight_time_ms', 'timestamp_ms', 'type']);
}
console.log('PASS');
