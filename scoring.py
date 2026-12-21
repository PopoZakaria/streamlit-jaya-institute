import math


def score(model, values):
    logit = model["intercept"]
    for name, weight in model["weights"].items():
        logit += weight * values[name]
    return 1 / (1 + math.exp(-logit))
