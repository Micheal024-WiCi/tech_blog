# SPDX-License-Identifier: Apache-2.0
"""A model-free exercise for InferSSD's real cache estimator."""

from inferssd.strategy.inputs import Experts, Role
from inferssd.strategy.routing import cache_slot_bytes


def test_mixed_layers_round_each_mean_up():
    """Two small layers and one larger down projection leave a fractional mean."""
    small, large = 36864, 45056
    common = (("Q4_K", 3, small),)
    mixed = (("Q4_K", 2, small), ("Q5_K", 1, large))
    experts = Experts(
        layers=3,
        count=256,
        used=8,
        gate=Role("gate", common, 256, 256),
        up=Role("up", common, 256, 256),
        down=Role("down", mixed, 256, 256),
        expert_bytes=2 * small + large,
        expert_read_bytes=2 * 40960 + 49152,
        format_bytes=(("Q4_K", 8 * 256 * small), ("Q5_K", 256 * large)),
    )
    # Check coverage and minimality independently of the estimator's formula.
    host, gpu = cache_slot_bytes(experts)
    for name, mean, total in (
        ("host", host, 8 * 40960 + 49152),
        ("gpu", gpu, 8 * small + large),
    ):
        assert (mean - 1) * 3 < total <= mean * 3, (name, mean, total)
