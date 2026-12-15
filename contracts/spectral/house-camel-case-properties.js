// House rules for contracts/openapi.yaml (backend design Stage 2, api-detail 8.2).
// Gets the whole resolved document (given: $) and reports every violation it finds.
const METHODS = ['get', 'post', 'put', 'patch', 'delete'];
const ops = (doc) => {
  const out = [];
  for (const [p, item] of Object.entries(doc.paths || {}))
    for (const m of METHODS) if (item && item[m]) out.push([p, m, item[m]]);
  return out;
};
const walk = (node, path, fn) => {
  if (Array.isArray(node)) node.forEach((v, i) => walk(v, path.concat(i), fn));
  else if (node && typeof node === 'object') {
    fn(node, path);
    for (const [k, v] of Object.entries(node)) if (k !== 'example' && k !== 'examples') walk(v, path.concat(k), fn);
  }
};
module.exports = function (doc) {
    const errs = [];
    walk(doc, [], (n, path) => {
      if (n.properties && typeof n.properties === 'object' && !Array.isArray(n.properties))
        for (const k of Object.keys(n.properties))
          if (!/^[a-z][a-zA-Z0-9]*$/.test(k)) errs.push({ message: `property "${k}" is not camelCase`, path: path.concat('properties', k) });
    });
    return errs;
  };
