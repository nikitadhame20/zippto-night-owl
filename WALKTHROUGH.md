# AI walkthrough: understand before presenting
Use this as practice, not as a script of personal experience.

1. **Why deduplicate by ID after normalization?** UTC and IST representations, aliases and trailing whitespace make some duplicate records look different. Compare economic fields after normalization; 3,702 extra rows, 1,133 identical raw rows. Refund IDs use -R and stay apart until aggregation.
2. **Why use IST?** A UTC timestamp at 19:00 is 00:30 IST next day. Night classification can flip; 102,224 raw UTC rows and 17,710 classification flips.
3. **How compute margin?** Revenue = 22% × (GMV - discount) + delivery fee, minus hour-level rider costs, packaging, and allocated nightly fixed store overhead. 16×56×2300=2,060,800. Full store-date spine accounts for idle nights; actual idle count zero.
4. **Why not deduct refund in contribution answer?** Explicit cost sheet specifies formula without refund. Refund reduces net GMV. Show sensitivity reducing revenue by 22% of refund; night margin worsens to -24.36.
5. **Why divide experiment by all users?** Randomisation is at user level; include zero-order customers. Conditioning on purchasers destroys comparable groups.
6. **What does significance mean?** Night orders/user difference 0.0966, CI [0.0670, 0.1262]; conversion CI crosses zero. AOV CI also crosses zero. Margin per assigned user decreased.
7. **Could experiment be wrong?** Shared stores may violate independent treatment assumptions; margin allocation depends on others' orders. Short trial, multiple comparisons, potential operational changes. Night rollout itself not randomised. Balance tests cannot prove perfect randomisation.
8. **Why novelty?** Week 9 lift 36.57%, week 16 -0.03%; paired user change in treatment effect -0.0291 CI [-0.0371,-0.0210].
9. **What did AI get wrong?** Initial alias normalization missed trailing spaces; duplicate conflict assertion failed. Inspect pairs, strip whitespace, rerun, verify all economic fields and row reconciliation. This describes the actual AI-assisted build, not your own manual experience.
10. **CFO recommendation?** End blanket free delivery, keep paid pilot near break-even in Bengaluru/Mumbai, review worst markets, test paid/threshold options before expansion.
11. **What is forecast method?** Last four week moving average 3,570/week, rolling-origin MAE 89.1 orders. Scenario bounds are not prediction intervals.
