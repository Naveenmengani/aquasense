"use strict";
// The same RBF decision function runs in the API and the static dashboard.
function scoreSample(model, features, values) {
  const input = features.map(({key}, i) => {
    const z = (Number(values[key]) - model.mean[i]) / model.scale[i];
    return Math.max(-model.clip, Math.min(model.clip, z)) * model.weights[i];
  });
  let margin = model.intercept;
  for (let i = 0; i < model.vectors.length; i++) {
    const vector = model.vectors[i];
    let distance = 0;
    for (let j = 0; j < input.length; j++) distance += (input[j] - vector[j]) ** 2;
    margin += model.coef[i] * Math.exp(-model.gamma * distance);
  }
  return 1 / (1 + Math.exp(-Math.max(-700, Math.min(700, margin))));
}
if (typeof module !== "undefined") module.exports = scoreSample;
