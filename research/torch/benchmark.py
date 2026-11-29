"""Local kernel measurements; not a claim about complete game throughput."""

import itertools
import json
import time

import torch


def network(large=False):
    sizes = [221, 2048, 2048, 1024, 1] if large else [221, 128, 128, 64, 1]
    layers = []
    for index, (left, right) in enumerate(itertools.pairwise(sizes)):
        layers.append(torch.nn.Linear(left, right))
        if index < len(sizes) - 2:
            layers.append(torch.nn.Tanh())
    return torch.nn.Sequential(*layers)


def measure(device, large, batch, training):
    model = network(large).to(device)
    x = torch.randn(batch, 221, device=device)
    y = torch.zeros(batch, 1, device=device)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.0001)

    def step():
        if training:
            optimizer.zero_grad(set_to_none=True)
            loss = (model(x) - y).square().mean()
            loss.backward()
            optimizer.step()
        else:
            with torch.no_grad():
                model(x).cpu()  # gameplay needs the scores on CPU
        if device == "mps":
            torch.mps.synchronize()

    for _ in range(10):
        step()
    started = time.perf_counter()
    for _ in range(30):
        step()
    return {
        "device": device,
        "large": large,
        "parameters": sum(p.numel() for p in model.parameters()),
        "batch": batch,
        "training": training,
        "ms": (time.perf_counter() - started) * 1000 / 30,
    }


if __name__ == "__main__":
    torch.set_num_threads(2)
    results = []
    for device in ["cpu"] + (["mps"] if torch.backends.mps.is_available() else []):
        for large, batch, training in [
            (False, 64, False),
            (False, 32, True),
            (True, 512, False),
            (True, 2048, True),
        ]:
            result = measure(device, large, batch, training)
            results.append(result)
            print(json.dumps(result), flush=True)
