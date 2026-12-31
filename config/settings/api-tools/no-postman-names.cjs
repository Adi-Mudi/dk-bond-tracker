// Prism brings a reader of Postman files that asks faker for names which its safe version (10.5 or newer) no longer has.
// We give Prism only our contract, never a Postman file: that reader gets empty names, and the unsafe version stays out.
const Module = require('node:module');

const load = Module._load;
const empty = new Proxy(function () {}, { get: (_, name) => (typeof name === 'symbol' ? undefined : empty), apply: () => '' });
const isPostman = (parent) => /[\\/]postman-collection[\\/]/.test(parent?.filename ?? '');

Module._load = (name, parent, ...rest) =>
  name.startsWith('@faker-js/faker') && isPostman(parent) ? empty : load(name, parent, ...rest);
