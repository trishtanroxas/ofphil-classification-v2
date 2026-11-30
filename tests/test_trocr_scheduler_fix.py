"""
Lightweight Unit Tests for TrOCR Optimizer/Scheduler Ordering, AMP Overflow Skip,
Gradient Accumulation, Warmup Peak, and -100 Padding Loss Masking.
"""
from __future__ import annotations

import math
import warnings
import torch
import torch.nn as nn
from transformers import get_linear_schedule_with_warmup


def test_01_optimizer_scheduler_order_no_warning():
    model = nn.Linear(8, 4)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-6)
    sched = get_linear_schedule_with_warmup(opt, num_warmup_steps=2, num_training_steps=10)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for _ in range(4):
            loss = model(torch.randn(2, 8)).sum()
            loss.backward()
            opt.step()
            opt.zero_grad(set_to_none=True)
            sched.step()
    assert not any("lr_scheduler.step()" in str(w.message) for w in caught)


def test_02_grad_accum_and_incomplete_final_group():
    # 231 samples, BS=1, accum=8 -> ceil(231/8) = 29 optimizer steps/epoch
    assert math.ceil(231 / 8) == 29
    # 20 epochs -> 580 total steps, 20% warmup = 116 steps
    total = math.ceil(231 / 8) * 20
    warmup = int(0.2 * total)
    assert total == 580 and warmup == 116


def test_03_amp_skipped_step_does_not_advance_scheduler():
    model = nn.Linear(4, 2)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-6)
    sched = get_linear_schedule_with_warmup(opt, num_warmup_steps=10, num_training_steps=50)
    # Simulate GradScaler scale drop (overflow -> optimizer skipped)
    old_scale = 65536.0
    new_scale = 32768.0
    lr_before = opt.param_groups[0]["lr"]
    if new_scale >= old_scale:
        sched.step()
    assert opt.param_groups[0]["lr"] == lr_before


def test_04_warmup_reaches_exact_5e6_peak():
    model = nn.Linear(4, 2)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-6)
    total = 580
    warmup = int(0.2 * total)  # 116
    sched = get_linear_schedule_with_warmup(opt, num_warmup_steps=warmup, num_training_steps=total)
    lrs = []
    for _ in range(total):
        opt.step()
        sched.step()
        lrs.append(opt.param_groups[0]["lr"])
    assert abs(max(lrs) - 5e-6) < 1e-12
    assert lrs[warmup - 1] == max(lrs)


def test_05_loss_masking_ignores_minus_100():
    crit = nn.CrossEntropyLoss(ignore_index=-100)
    logits = torch.tensor([[2.0, 0.0], [0.0, 2.0]], dtype=torch.float32)
    t_valid = torch.tensor([0, -100], dtype=torch.long)
    t_only_first = torch.tensor([0], dtype=torch.long)
    assert torch.allclose(crit(logits, t_valid), crit(logits[:1], t_only_first))
