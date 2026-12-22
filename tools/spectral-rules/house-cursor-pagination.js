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
    for (const [p, m, op] of ops(doc)) {
      if (m !== 'get') continue;
      const s = op.responses && op.responses['200'] && op.responses['200'].content && op.responses['200'].content['application/json'] && op.responses['200'].content['application/json'].schema;
      if (!s || !s.properties || !s.properties.items) continue;
      const names = (op.parameters || []).map((x) => x && x.name);
      const req = s.required || [];
      if (!names.includes('cursor') || !names.includes('limit') || !s.properties.nextCursor || !req.includes('items') || !req.includes('nextCursor'))
        errs.push({ message: `${op.operationId}: a list GET needs cursor + limit and returns required {items, nextCursor}`, path: ['paths', p, m] });
    }
    return errs;
  };
