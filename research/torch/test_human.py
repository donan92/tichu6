import copy

import numpy as np
import pytest
import torch

from human import DISABLED, disconnect, fit, load_examples
from models import FEATURES, model


def test_missing_history_and_pile_can_never_influence_candidate():
    torch.manual_seed(2)
    net = model(False)
    disconnect(net)
    a = torch.randn(4, FEATURES)
    b = a.clone()
    b[:, DISABLED] = 100
    torch.testing.assert_close(net(a), net(b), rtol=0, atol=0)
    before = copy.deepcopy(net.state_dict())
    prior, updates = fit(net, [(a, 1)], torch.randn(64, FEATURES))
    assert updates == 3
    assert torch.count_nonzero(net[0].weight[:, DISABLED]) == 0
    torch.testing.assert_close(net(a), net(b), rtol=0, atol=0)
    assert any(
        not torch.equal(net.state_dict()[key], value) for key, value in before.items()
    )
    for key, value in before.items():
        torch.testing.assert_close(prior.state_dict()[key], value, rtol=0, atol=0)


def test_human_loader_rejects_empty_nonfinite_and_unmasked_inputs():
    rows = np.zeros((2, FEATURES)).tolist()
    data = {
        "schema": 1,
        "disabledColumns": DISABLED,
        "examples": [{"rows": rows, "choice": 1}],
    }
    assert len(load_examples(data)) == 1
    for mutation in [
        lambda d: d.update(examples=[]),
        lambda d: d.update(stats={"invalid": 1}),
        lambda d: d["examples"][0].update(choice=2),
        lambda d: d["examples"][0]["rows"][0].__setitem__(195, 1),
        lambda d: d["examples"][0]["rows"][0].__setitem__(0, float("nan")),
    ]:
        bad = copy.deepcopy(data)
        mutation(bad)
        with pytest.raises(ValueError):
            load_examples(bad)
