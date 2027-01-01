#!/usr/bin/env node
// Clean-room internal implementation B of the CANGZENG kernel v0 validator.
// Built from kernel/v0/SPEC.md and the frozen vectors only. Uses Node's
// built-in OpenSSL-backed Ed25519 through node:crypto; no code is shared with
// the Python implementation or the reference verifier.
//
// Usage:
//   node kernel/v0/cleanroom/js_impl/validate.mjs --selftest
//   node kernel/v0/cleanroom/js_impl/validate.mjs --vectors kernel/v0/vectors.json

import { readFileSync } from 'node:fs';
import crypto from 'node:crypto';
import process from 'node:process';

class VErr extends Error {
  constructor(code) {
    super(code);
    this.code = code;
  }
}

const HEX64 = /^[0-9a-f]{64}$/;
const HEX128 = /^[0-9a-f]{128}$/;
const LEDGER_ID = /^[a-z0-9][a-z0-9._-]{2,63}$/;
const KEY_ID = /^key:[a-z0-9][a-z0-9._-]{1,63}$/;
const TASK_OR_SUB_ID = /^[A-Za-z0-9][A-Za-z0-9._:@-]{0,127}$/;
const EVT_ID = /^evt:[0-9a-f]{64}$/;
const TIMESTAMP = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/;
const SCHEMA_ID = /^cangzeng\.kernel\.event\/v[0-9]+$/;
const ENV_DIGEST = /^sha256:[0-9a-f]{64}$/;
const ZERO_HASH = '0'.repeat(64);
const ED25519_SPKI_PREFIX = Buffer.from('302a300506032b6570032100', 'hex');

const TOP_REQUIRED = [
  'schema', 'ledger_id', 'seq', 'prev_hash', 'namespace', 'kind',
  'actor_key_id', 'timestamp', 'payload', 'signature', 'event_hash',
];
const TOP_ALLOWED = new Set([...TOP_REQUIRED, 'depends_on']);

const NS_BY_KIND = new Map([
  ['key_rotated', 'evidence'],
  ['revoked', 'evidence'],
  ['migration_declared', 'evidence'],
  ['task_defined', 'verdict'],
  ['submission_registered', 'verdict'],
  ['receipt_recorded', 'verdict'],
  ['verdict_issued', 'verdict'],
]);

const PAYLOAD_SPEC = new Map([
  ['task_defined', {
    required: ['task_id', 'statement', 'inputs', 'predicate', 'evaluator_id',
      'evaluator_version', 'resource_bounds'],
    optional: [],
  }],
  ['submission_registered', {
    required: ['submission_id', 'task_ref', 'artifacts'],
    optional: [],
  }],
  ['receipt_recorded', {
    required: ['receipt_id', 'task_ref', 'submission_ref', 'artifacts',
      'exit_code', 'raw_output', 'environment_digest', 'evaluator_id',
      'evaluator_version'],
    optional: [],
  }],
  ['verdict_issued', {
    required: ['verdict_id', 'task_ref', 'submission_ref', 'receipt_ref',
      'result', 'evidence_refs', 'reason_code'],
    optional: ['supersedes'],
  }],
  ['revoked', { required: ['target_ref', 'reason_code'], optional: [] }],
  ['key_rotated', {
    required: ['new_key', 'previous_key_id', 'reason_code', 'new_key_proof'],
    optional: [],
  }],
  ['migration_declared', {
    required: ['from_schema', 'to_schema'],
    optional: ['migration_artifact', 'note'],
  }],
]);

function isObject(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function hasExactKeys(obj, required, optional = []) {
  if (!isObject(obj)) return false;
  const keys = Object.keys(obj);
  const allowed = new Set([...required, ...optional]);
  for (const k of keys) {
    if (!allowed.has(k)) return false;
  }
  for (const k of required) {
    if (!Object.prototype.hasOwnProperty.call(obj, k)) return false;
  }
  return true;
}

function isNonEmptyString(value) {
  return typeof value === 'string' && value.length > 0;
}

function isInteger(value) {
  return typeof value === 'number' && Number.isInteger(value);
}

function rejectFloats(value) {
  if (typeof value === 'number') {
    if (!Number.isInteger(value)) throw new VErr('E_CANONICAL');
    return;
  }
  if (Array.isArray(value)) {
    for (const item of value) rejectFloats(item);
    return;
  }
  if (isObject(value)) {
    for (const key of Object.keys(value)) {
      rejectFloats(value[key]);
    }
  }
}

function cmpCodePoints(a, b) {
  const aa = Array.from(a);
  const bb = Array.from(b);
  const n = Math.min(aa.length, bb.length);
  for (let i = 0; i < n; i += 1) {
    const ca = aa[i].codePointAt(0);
    const cb = bb[i].codePointAt(0);
    if (ca !== cb) return ca - cb;
  }
  return aa.length - bb.length;
}

function canonical(value) {
  if (value === null) return 'null';
  if (typeof value === 'boolean') return value ? 'true' : 'false';
  if (typeof value === 'number') {
    if (!Number.isInteger(value)) throw new VErr('E_CANONICAL');
    return String(value);
  }
  if (typeof value === 'string') return JSON.stringify(value);
  if (Array.isArray(value)) {
    return '[' + value.map((item) => canonical(item)).join(',') + ']';
  }
  if (isObject(value)) {
    const keys = Object.keys(value).sort(cmpCodePoints);
    const pieces = keys.map((k) => JSON.stringify(k) + ':' + canonical(value[k]));
    return '{' + pieces.join(',') + '}';
  }
  throw new VErr('E_CANONICAL');
}

function sha256Hex(data) {
  return crypto.createHash('sha256').update(data).digest('hex');
}

function verifyEd25519(publicKeyHex, message, signatureHex) {
  if (typeof publicKeyHex !== 'string' || !HEX64.test(publicKeyHex)) return false;
  if (typeof signatureHex !== 'string' || !HEX128.test(signatureHex)) return false;
  try {
    const der = Buffer.concat([ED25519_SPKI_PREFIX, Buffer.from(publicKeyHex, 'hex')]);
    const keyObj = crypto.createPublicKey({ key: der, format: 'der', type: 'spki' });
    return crypto.verify(null, message, keyObj, Buffer.from(signatureHex, 'hex'));
  } catch {
    return false;
  }
}

function checkArtifact(value) {
  if (!hasExactKeys(value, ['sha256', 'media_type'], ['locator'])) {
    throw new VErr('E_PAYLOAD');
  }
  if (typeof value.sha256 !== 'string' || !HEX64.test(value.sha256)) {
    throw new VErr('E_PAYLOAD');
  }
  if (!isNonEmptyString(value.media_type)) throw new VErr('E_PAYLOAD');
  if (Object.prototype.hasOwnProperty.call(value, 'locator') && !isNonEmptyString(value.locator)) {
    throw new VErr('E_PAYLOAD');
  }
}

function checkArtifactList(value, allowEmpty = false) {
  if (!Array.isArray(value)) throw new VErr('E_PAYLOAD');
  if (!allowEmpty && value.length === 0) throw new VErr('E_PAYLOAD');
  for (const item of value) checkArtifact(item);
}

function checkKeyObject(value) {
  if (!hasExactKeys(value, ['key_id', 'alg', 'public_key', 'fingerprint'])) {
    throw new VErr('E_KEY');
  }
  if (typeof value.key_id !== 'string' || !KEY_ID.test(value.key_id)) throw new VErr('E_KEY');
  if (value.alg !== 'ed25519') throw new VErr('E_KEY');
  if (typeof value.public_key !== 'string' || !HEX64.test(value.public_key)) throw new VErr('E_KEY');
  if (typeof value.fingerprint !== 'string' || !HEX64.test(value.fingerprint)) throw new VErr('E_KEY');
  const raw = Buffer.concat([
    Buffer.from('ed25519', 'utf8'),
    Buffer.from([0]),
    Buffer.from(value.public_key, 'hex'),
  ]);
  if (value.fingerprint !== sha256Hex(raw)) throw new VErr('E_KEY');
}

function parseEventRef(value) {
  if (!hasExactKeys(value, ['event_id', 'event_hash'])) throw new VErr('E_REF');
  if (typeof value.event_id !== 'string' || !EVT_ID.test(value.event_id)) throw new VErr('E_REF');
  if (typeof value.event_hash !== 'string' || !HEX64.test(value.event_hash)) throw new VErr('E_REF');
  if (value.event_id !== 'evt:' + value.event_hash) throw new VErr('E_REF');
  return value.event_hash;
}

function validatePayloadShape(kind, payload) {
  if (!isObject(payload)) throw new VErr('E_PAYLOAD');
  const spec = PAYLOAD_SPEC.get(kind);
  if (!hasExactKeys(payload, spec.required, spec.optional)) throw new VErr('E_PAYLOAD');

  switch (kind) {
    case 'task_defined': {
      if (typeof payload.task_id !== 'string' || !TASK_OR_SUB_ID.test(payload.task_id)) {
        throw new VErr('E_PAYLOAD');
      }
      checkArtifact(payload.statement);
      checkArtifact(payload.predicate);
      checkArtifactList(payload.inputs, true);
      if (!isNonEmptyString(payload.evaluator_id)) throw new VErr('E_PAYLOAD');
      if (!isNonEmptyString(payload.evaluator_version)) throw new VErr('E_PAYLOAD');
      if (!isObject(payload.resource_bounds) || Object.keys(payload.resource_bounds).length === 0) {
        throw new VErr('E_PAYLOAD');
      }
      break;
    }
    case 'submission_registered': {
      if (typeof payload.submission_id !== 'string' || !TASK_OR_SUB_ID.test(payload.submission_id)) {
        throw new VErr('E_PAYLOAD');
      }
      parseEventRef(payload.task_ref);
      checkArtifactList(payload.artifacts);
      break;
    }
    case 'receipt_recorded': {
      if (typeof payload.receipt_id !== 'string' || !TASK_OR_SUB_ID.test(payload.receipt_id)) {
        throw new VErr('E_PAYLOAD');
      }
      parseEventRef(payload.task_ref);
      parseEventRef(payload.submission_ref);
      checkArtifactList(payload.artifacts);
      if (!isInteger(payload.exit_code)) throw new VErr('E_PAYLOAD');
      checkArtifact(payload.raw_output);
      if (typeof payload.environment_digest !== 'string' || !ENV_DIGEST.test(payload.environment_digest)) {
        throw new VErr('E_PAYLOAD');
      }
      if (!isNonEmptyString(payload.evaluator_id)) throw new VErr('E_PAYLOAD');
      if (!isNonEmptyString(payload.evaluator_version)) throw new VErr('E_PAYLOAD');
      break;
    }
    case 'verdict_issued': {
      if (typeof payload.verdict_id !== 'string' || !TASK_OR_SUB_ID.test(payload.verdict_id)) {
        throw new VErr('E_PAYLOAD');
      }
      parseEventRef(payload.task_ref);
      parseEventRef(payload.submission_ref);
      parseEventRef(payload.receipt_ref);
      if (!['PASS', 'FAIL', 'UNDECIDED'].includes(payload.result)) throw new VErr('E_PAYLOAD');
      if (!Array.isArray(payload.evidence_refs)) throw new VErr('E_PAYLOAD');
      for (const item of payload.evidence_refs) checkArtifact(item);
      if (!isNonEmptyString(payload.reason_code)) throw new VErr('E_PAYLOAD');
      if (Object.prototype.hasOwnProperty.call(payload, 'supersedes')) {
        parseEventRef(payload.supersedes);
      }
      break;
    }
    case 'revoked': {
      parseEventRef(payload.target_ref);
      if (!isNonEmptyString(payload.reason_code)) throw new VErr('E_PAYLOAD');
      break;
    }
    case 'key_rotated': {
      checkKeyObject(payload.new_key);
      if (payload.previous_key_id !== null && typeof payload.previous_key_id !== 'string') {
        throw new VErr('E_PAYLOAD');
      }
      if (!isNonEmptyString(payload.reason_code)) throw new VErr('E_PAYLOAD');
      if (typeof payload.new_key_proof !== 'string' || !HEX128.test(payload.new_key_proof)) {
        throw new VErr('E_PAYLOAD');
      }
      break;
    }
    case 'migration_declared': {
      if (typeof payload.from_schema !== 'string' || !SCHEMA_ID.test(payload.from_schema)) {
        throw new VErr('E_PAYLOAD');
      }
      if (typeof payload.to_schema !== 'string' || !SCHEMA_ID.test(payload.to_schema)) {
        throw new VErr('E_PAYLOAD');
      }
      if (Object.prototype.hasOwnProperty.call(payload, 'migration_artifact')) {
        checkArtifact(payload.migration_artifact);
      }
      if (Object.prototype.hasOwnProperty.call(payload, 'note') && !isNonEmptyString(payload.note)) {
        throw new VErr('E_PAYLOAD');
      }
      break;
    }
    default:
      throw new VErr('E_SCHEMA');
  }
}

class LedgerState {
  constructor() {
    this.ledgerId = null;
    this.events = [];
    this.byHash = new Map();
    this.revokedHashes = [];
    this.keys = new Map();
    this.activeKeyId = null;
    this.activeKeyObj = null;
    this.taskIds = [];
    this.submissionIds = [];
    this.receiptIds = [];
    this.verdictIds = [];
    this.migrations = [];
    this.submissionTaskHash = new Map();
    this.receiptSubmissionHash = new Map();
    this.receiptTaskHash = new Map();
    this.verdictsBySubmission = new Map();
  }

  resolveRefRecord(ref, expectedKind = null) {
    const targetHash = parseEventRef(ref);
    const target = this.byHash.get(targetHash);
    if (target === undefined || target.revoked) throw new VErr('E_REF');
    if (expectedKind !== null && target.kind !== expectedKind) throw new VErr('E_REF');
    return target;
  }

  checkDependsOn(dependsOn) {
    if (!Array.isArray(dependsOn)) throw new VErr('E_SCHEMA');
    for (const ref of dependsOn) {
      if (!hasExactKeys(ref, ['ledger_id', 'event_id', 'event_hash'])) throw new VErr('E_SCHEMA');
      if (typeof ref.ledger_id !== 'string' || !LEDGER_ID.test(ref.ledger_id)) throw new VErr('E_SCHEMA');
      if (typeof ref.event_id !== 'string' || !EVT_ID.test(ref.event_id)) throw new VErr('E_SCHEMA');
      if (typeof ref.event_hash !== 'string' || !HEX64.test(ref.event_hash)) throw new VErr('E_SCHEMA');
      if (ref.event_id !== 'evt:' + ref.event_hash) throw new VErr('E_REF');
      if (ref.ledger_id === this.ledgerId && !this.byHash.has(ref.event_hash)) {
        throw new VErr('E_REF');
      }
    }
  }

  applyEvent(event) {
    if (!isObject(event)) throw new VErr('E_SCHEMA');
    rejectFloats(event);

    for (const key of Object.keys(event)) {
      if (!TOP_ALLOWED.has(key)) throw new VErr('E_SCHEMA');
    }
    for (const key of TOP_REQUIRED) {
      if (!Object.prototype.hasOwnProperty.call(event, key)) throw new VErr('E_SCHEMA');
    }
    if (event.schema !== 'cangzeng.kernel.event/v0') throw new VErr('E_SCHEMA');
    if (typeof event.ledger_id !== 'string' || !LEDGER_ID.test(event.ledger_id)) {
      throw new VErr('E_SCHEMA');
    }
    if (this.ledgerId === null) this.ledgerId = event.ledger_id;
    else if (event.ledger_id !== this.ledgerId) throw new VErr('E_SCHEMA');

    if (!isInteger(event.seq) || event.seq < 1) throw new VErr('E_SEQUENCE');
    if (event.seq !== this.events.length + 1) throw new VErr('E_SEQUENCE');

    if (typeof event.kind !== 'string' || !NS_BY_KIND.has(event.kind)) throw new VErr('E_SCHEMA');
    if (event.namespace !== NS_BY_KIND.get(event.kind)) throw new VErr('E_SCHEMA');
    if (typeof event.timestamp !== 'string' || !TIMESTAMP.test(event.timestamp)) {
      throw new VErr('E_SCHEMA');
    }
    if (typeof event.actor_key_id !== 'string' || !KEY_ID.test(event.actor_key_id)) {
      throw new VErr('E_SCHEMA');
    }
    if (typeof event.prev_hash !== 'string' || !HEX64.test(event.prev_hash)) throw new VErr('E_CHAIN');
    const expectedPrev = event.seq === 1 ? ZERO_HASH : this.events[this.events.length - 1].hash;
    if (event.prev_hash !== expectedPrev) throw new VErr('E_CHAIN');

    const payload = event.payload;
    validatePayloadShape(event.kind, payload);
    if (Object.prototype.hasOwnProperty.call(event, 'depends_on')) {
      this.checkDependsOn(event.depends_on);
    }

    if (typeof event.event_hash !== 'string' || !HEX64.test(event.event_hash)) {
      throw new VErr('E_HASH');
    }
    const unsigned = {};
    for (const [k, v] of Object.entries(event)) {
      if (k !== 'signature' && k !== 'event_hash') unsigned[k] = v;
    }
    const computedHash = sha256Hex(Buffer.from(canonical(unsigned), 'utf8'));
    if (computedHash !== event.event_hash) throw new VErr('E_HASH');

    if (typeof event.signature !== 'string' || !HEX128.test(event.signature)) {
      throw new VErr('E_SIGNATURE');
    }
    const eventHashBytes = Buffer.from(event.event_hash, 'hex');
    const kind = event.kind;

    if (event.seq === 1) {
      if (kind !== 'key_rotated') throw new VErr('E_KEY');
      const newKey = payload.new_key;
      if (payload.previous_key_id !== null) throw new VErr('E_KEY');
      if (event.actor_key_id !== newKey.key_id) throw new VErr('E_KEY');
      if (!verifyEd25519(newKey.public_key, eventHashBytes, event.signature)) {
        throw new VErr('E_SIGNATURE');
      }
      const proofObj = {
        ledger_id: event.ledger_id,
        previous_key_id: null,
        new_key: newKey,
      };
      if (!verifyEd25519(newKey.public_key, Buffer.from(canonical(proofObj), 'utf8'), payload.new_key_proof)) {
        throw new VErr('E_SIGNATURE');
      }
      if (this.keys.has(newKey.key_id)) throw new VErr('E_KEY');
      this.keys.set(newKey.key_id, newKey);
      this.activeKeyId = newKey.key_id;
      this.activeKeyObj = newKey;
      const rec = { hash: event.event_hash, kind, payload, seq: event.seq, revoked: false };
      this.events.push(rec);
      this.byHash.set(rec.hash, rec);
      return;
    }

    if (this.activeKeyObj === null) throw new VErr('E_KEY');
    if (event.actor_key_id !== this.activeKeyId) throw new VErr('E_KEY');
    if (!verifyEd25519(this.activeKeyObj.public_key, eventHashBytes, event.signature)) {
      throw new VErr('E_SIGNATURE');
    }

    if (kind === 'key_rotated') {
      const newKey = payload.new_key;
      if (payload.previous_key_id !== this.activeKeyId) throw new VErr('E_KEY');
      if (this.keys.has(newKey.key_id)) throw new VErr('E_KEY');
      const proofObj = {
        ledger_id: event.ledger_id,
        previous_key_id: payload.previous_key_id,
        new_key: newKey,
      };
      if (!verifyEd25519(newKey.public_key, Buffer.from(canonical(proofObj), 'utf8'), payload.new_key_proof)) {
        throw new VErr('E_SIGNATURE');
      }
      this.keys.set(newKey.key_id, newKey);
      this.activeKeyId = newKey.key_id;
      this.activeKeyObj = newKey;
    } else if (kind === 'task_defined') {
      if (this.taskIds.includes(payload.task_id)) throw new VErr('E_DUPLICATE');
      this.taskIds.push(payload.task_id);
    } else if (kind === 'submission_registered') {
      if (this.submissionIds.includes(payload.submission_id)) throw new VErr('E_DUPLICATE');
      const task = this.resolveRefRecord(payload.task_ref, 'task_defined');
      this.submissionIds.push(payload.submission_id);
      this.submissionTaskHash.set(payload.submission_id, task.hash);
    } else if (kind === 'receipt_recorded') {
      if (this.receiptIds.includes(payload.receipt_id)) throw new VErr('E_DUPLICATE');
      const task = this.resolveRefRecord(payload.task_ref, 'task_defined');
      const submission = this.resolveRefRecord(payload.submission_ref, 'submission_registered');
      const sid = submission.payload.submission_id;
      if (this.submissionTaskHash.get(sid) !== task.hash) throw new VErr('E_VERDICT');
      if (
        payload.evaluator_id !== task.payload.evaluator_id ||
        payload.evaluator_version !== task.payload.evaluator_version
      ) throw new VErr('E_PAYLOAD');
      this.receiptIds.push(payload.receipt_id);
      this.receiptSubmissionHash.set(payload.receipt_id, submission.hash);
      this.receiptTaskHash.set(payload.receipt_id, task.hash);
    } else if (kind === 'verdict_issued') {
      if (this.verdictIds.includes(payload.verdict_id)) throw new VErr('E_DUPLICATE');
      const task = this.resolveRefRecord(payload.task_ref, 'task_defined');
      const submission = this.resolveRefRecord(payload.submission_ref, 'submission_registered');
      const receipt = this.resolveRefRecord(payload.receipt_ref, 'receipt_recorded');
      const sid = submission.payload.submission_id;
      const rid = receipt.payload.receipt_id;
      if (
        this.submissionTaskHash.get(sid) !== task.hash ||
        this.receiptTaskHash.get(rid) !== task.hash ||
        this.receiptSubmissionHash.get(rid) !== submission.hash
      ) throw new VErr('E_VERDICT');
      if (['PASS', 'FAIL'].includes(payload.result) && payload.evidence_refs.length === 0) {
        throw new VErr('E_PAYLOAD');
      }
      const prior = this.verdictsBySubmission.get(sid) || [];
      if (prior.length === 0) {
        if (Object.prototype.hasOwnProperty.call(payload, 'supersedes')) throw new VErr('E_VERDICT');
      } else {
        if (!Object.prototype.hasOwnProperty.call(payload, 'supersedes')) throw new VErr('E_VERDICT');
        const supHash = parseEventRef(payload.supersedes);
        if (supHash !== prior[prior.length - 1] || !this.byHash.has(supHash)) {
          throw new VErr('E_VERDICT');
        }
        if (this.byHash.get(supHash).kind !== 'verdict_issued') throw new VErr('E_VERDICT');
      }
      this.verdictIds.push(payload.verdict_id);
      if (!this.verdictsBySubmission.has(sid)) this.verdictsBySubmission.set(sid, []);
      this.verdictsBySubmission.get(sid).push(event.event_hash);
    } else if (kind === 'revoked') {
      const targetHash = parseEventRef(payload.target_ref);
      const target = this.byHash.get(targetHash);
      if (target === undefined) throw new VErr('E_REF');
      if (!['task_defined', 'submission_registered', 'receipt_recorded', 'verdict_issued'].includes(target.kind)) {
        throw new VErr('E_REVOKE');
      }
      if (target.revoked) throw new VErr('E_REVOKE');
      target.revoked = true;
      this.revokedHashes.push(targetHash);
    } else if (kind === 'migration_declared') {
      if (payload.from_schema === payload.to_schema) throw new VErr('E_PAYLOAD');
      this.migrations.push({
        from_schema: payload.from_schema,
        to_schema: payload.to_schema,
      });
    }

    const rec = { hash: event.event_hash, kind, payload, seq: event.seq, revoked: false };
    this.events.push(rec);
    this.byHash.set(rec.hash, rec);
  }

  summary() {
    const activeVerdicts = {};
    for (const sid of this.submissionIds) {
      let subRec = null;
      for (const rec of this.events) {
        if (rec.kind === 'submission_registered' && rec.payload.submission_id === sid) {
          subRec = rec;
          break;
        }
      }
      if (subRec === null || subRec.revoked) continue;
      const taskRec = this.byHash.get(this.submissionTaskHash.get(sid));
      if (taskRec === undefined || taskRec.revoked) continue;
      const chain = this.verdictsBySubmission.get(sid) || [];
      let chosen = null;
      for (let i = chain.length - 1; i >= 0; i -= 1) {
        const vrec = this.byHash.get(chain[i]);
        if (vrec === undefined || vrec.revoked) continue;
        const receiptHash = vrec.payload.receipt_ref.event_hash;
        const rrec = this.byHash.get(receiptHash);
        if (rrec === undefined || rrec.revoked) continue;
        chosen = vrec;
        break;
      }
      if (chosen !== null) {
        activeVerdicts[sid] = {
          verdict_id: chosen.payload.verdict_id,
          result: chosen.payload.result,
        };
      }
    }
    return {
      ledger_id: this.ledgerId,
      events: this.events.length,
      active_key_id: this.activeKeyId,
      task_ids: [...this.taskIds],
      submission_ids: [...this.submissionIds],
      receipt_ids: [...this.receiptIds],
      verdict_ids: [...this.verdictIds],
      active_verdicts: activeVerdicts,
      revoked_event_hashes: [...this.revokedHashes],
      migrations: [...this.migrations],
    };
  }
}

function validateEvents(events) {
  try {
    if (!Array.isArray(events) || events.length === 0) throw new VErr('E_SCHEMA');
    const state = new LedgerState();
    for (const event of events) state.applyEvent(event);
    return { valid: true, summary: state.summary() };
  } catch (err) {
    if (err instanceof VErr) return { valid: false, error_code: err.code };
    throw err;
  }
}

function runVectors(path) {
  const doc = JSON.parse(readFileSync(path, 'utf8'));
  const results = [];
  for (const vec of doc.vectors || []) {
    const out = validateEvents(vec.events);
    if (out.valid) {
      results.push({ id: vec.id, valid: true, summary: out.summary });
    } else {
      results.push({ id: vec.id, valid: false, error_code: out.error_code });
    }
  }
  return { implementation: 'node-cleanroom-v0', results };
}

function selftest() {
  const pub = 'd75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a';
  const sig = 'e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b';
  const ok = verifyEd25519(pub, Buffer.alloc(0), sig) && !verifyEd25519(pub, Buffer.from('x'), sig);
  console.log('ED25519_RFC8032_VECTOR_1 ' + (ok ? 'PASS' : 'FAIL'));
  return ok ? 0 : 1;
}

const args = process.argv.slice(2);
if (args.includes('--selftest')) {
  process.exit(selftest());
} else {
  const vi = args.indexOf('--vectors');
  if (vi < 0 || !args[vi + 1]) {
    console.error('usage: validate.mjs --selftest | --vectors <path>');
    process.exit(2);
  }
  const out = runVectors(args[vi + 1]);
  process.stdout.write(JSON.stringify(out) + '\n');
}
