"use strict";
const assert = require("node:assert/strict");
const score = require("../web/score.js");
const {model, features, samples} = require("../web/model.json");
const labels = new Set();
for (const sample of samples) {
  const values = {...sample.values};
  features.forEach(({key}, i) => {values[key] ??= model.median[i]});
  const actual = score(model, features, values);
  assert.ok(Math.abs(actual - sample.probability) < 1e-9, sample.id);
  labels.add(actual >= model.threshold);
}
assert.equal(labels.size, 2);
console.log("Browser scores match all", samples.length, "exported samples.");
const typical = Object.fromEntries(features.map((f,i)=>[f.key,model.mean[i]]));
assert.equal(score.clippedInputs(model,features,typical).length,0);
assert.deepEqual(score.clippedInputs(model,features,{...typical,Sulfate:10}).map(f=>f.key), ['Sulfate']);
